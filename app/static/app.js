// BiteCheck web page (SPEC-01 §9). Plain JS, no build step.
// Privacy: the allergen selection lives only in this browser (localStorage) and is sent
// per request; the server never stores or logs it.
"use strict";

(function () {
  const STORAGE_KEY = "bitecheck.allergens";
  const COLLAPSED_KEY = "bitecheck.allergensCollapsed";

  const VERDICTS = {
    contains: { icon: "⛔", text: (names) => `Contains: ${names.join(", ")}` },
    may_contain: { icon: "⚠️", text: (names) => `May contain traces of: ${names.join(", ")}` },
    not_listed: { icon: "✓", text: () => "None of your selected allergens are listed" },
    unknown: { icon: "?", text: () => "Not enough data to check this product" },
  };

  const STATUS_TEXT = {
    contains: "⛔ Contains",
    may_contain: "⚠️ May contain",
    not_listed: "Not listed",
  };

  // Badges for the Open Food Facts ingredient analysis (vegan / vegetarian).
  const DIET_TEXT = {
    vegan: { yes: "🌱 Vegan", no: "Not vegan", maybe: "Maybe vegan" },
    vegetarian: { yes: "🥕 Vegetarian", no: "Not vegetarian", maybe: "Maybe vegetarian" },
  };

  const MESSAGES = {
    INVALID_BARCODE: "This doesn't look like a valid barcode. Please check the digits.",
    PRODUCT_NOT_FOUND: "Product not found in Open Food Facts.",
    UPSTREAM_UNAVAILABLE: "The product database is busy or unavailable. Please try again in a moment.",
    GENERIC: "Something went wrong. Please try again.",
    CAMERA_NEEDS_HTTPS: "Camera scanning needs HTTPS. You can type the barcode instead.",
    CAMERA_UNAVAILABLE: "The camera could not be started. You can type the barcode instead.",
  };

  const $ = (id) => document.getElementById(id);

  // --- allergen selection (localStorage with in-memory fallback) -----------------

  let labels = {}; // id -> label
  let selected = loadSelection();

  function loadSelection() {
    try {
      const parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
      return new Set(Array.isArray(parsed) ? parsed.filter((x) => typeof x === "string") : []);
    } catch (e) {
      return new Set();
    }
  }

  function saveSelection() {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify([...selected]));
    } catch (e) {
      // Storage unavailable (private mode, blocked): keep the selection in memory only.
    }
  }

  async function loadAllergens() {
    const container = $("allergen-chips");
    try {
      const response = await fetch("/api/v1/allergens");
      if (!response.ok) throw new Error(String(response.status));
      const body = await response.json();
      container.textContent = "";
      const known = new Set();
      const items = [...body.items].sort((a, b) => a.label.localeCompare(b.label, "en"));
      for (const item of items) {
        labels[item.id] = item.label;
        known.add(item.id);
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "chip";
        chip.textContent = item.label;
        chip.dataset.id = item.id;
        chip.setAttribute("aria-pressed", String(selected.has(item.id)));
        chip.addEventListener("click", () => toggleAllergen(chip));
        container.appendChild(chip);
      }
      // Drop IDs that no longer exist (e.g. saved by an older version).
      selected = new Set([...selected].filter((id) => known.has(id)));
      updateSummary();
    } catch (e) {
      $("allergens-loading").textContent = "Could not load the allergen list. Please reload the page.";
    }
  }

  function toggleAllergen(chip) {
    const id = chip.dataset.id;
    if (selected.has(id)) selected.delete(id);
    else selected.add(id);
    chip.setAttribute("aria-pressed", String(selected.has(id)));
    saveSelection();
    updateSummary();
    if (currentBarcode) checkProduct(currentBarcode); // refresh the verdict (served from cache)
  }

  // --- fold / unfold the allergen section (state remembered on this device) -------

  function selectedLabels() {
    return [...selected].map(labelFor).sort((a, b) => a.localeCompare(b, "en"));
  }

  function updateSummary() {
    const names = selectedLabels();
    $("allergens-summary").textContent =
      names.length > 0 ? `Selected: ${names.join(", ")}` : "No allergens selected.";
  }

  function setCollapsed(collapsed) {
    $("allergens-body").hidden = collapsed;
    $("allergens-summary").hidden = !collapsed;
    const toggle = $("allergens-toggle");
    toggle.textContent = collapsed ? "Show" : "Hide";
    toggle.setAttribute("aria-expanded", String(!collapsed));
    try {
      window.localStorage.setItem(COLLAPSED_KEY, collapsed ? "1" : "0");
    } catch (e) {
      // storage unavailable: the state lasts until the page is reloaded
    }
  }

  function initCollapse() {
    let collapsed = false;
    try {
      collapsed = window.localStorage.getItem(COLLAPSED_KEY) === "1";
    } catch (e) {
      collapsed = false;
    }
    updateSummary();
    setCollapsed(collapsed);
    $("allergens-toggle").addEventListener("click", () =>
      setCollapsed($("allergens-toggle").getAttribute("aria-expanded") === "true")
    );
  }

  // --- product lookup --------------------------------------------------------------

  let currentBarcode = null;

  function showMessage(text, isError, link) {
    const message = $("message");
    message.textContent = text;
    message.classList.toggle("message-error", Boolean(isError));
    if (link) {
      message.appendChild(document.createTextNode(" "));
      const a = document.createElement("a");
      a.href = link.href;
      a.textContent = link.text;
      a.rel = "noopener noreferrer";
      a.target = "_blank";
      message.appendChild(a);
    }
    message.hidden = false;
  }

  function clearMessage() {
    $("message").hidden = true;
    $("message").textContent = "";
  }

  async function checkProduct(rawBarcode) {
    const barcode = rawBarcode.trim();
    clearMessage();
    if (!/^[0-9]+$/.test(barcode)) {
      $("result").hidden = true;
      showMessage(MESSAGES.INVALID_BARCODE, true);
      return;
    }
    const params = new URLSearchParams();
    if (selected.size > 0) params.set("allergens", [...selected].join(","));
    const query = params.toString() ? `?${params}` : "";

    let response;
    let body;
    try {
      response = await fetch(`/api/v1/products/${encodeURIComponent(barcode)}${query}`);
      body = await response.json();
    } catch (e) {
      $("result").hidden = true;
      showMessage(MESSAGES.GENERIC, true);
      return;
    }

    if (response.ok) {
      currentBarcode = barcode;
      renderProduct(body);
      return;
    }
    currentBarcode = null;
    $("result").hidden = true;
    const code = body && body.error ? body.error.code : null;
    if (code === "PRODUCT_NOT_FOUND") {
      showMessage(MESSAGES.PRODUCT_NOT_FOUND, true, {
        href: body.error.details.add_product_url,
        text: "Add it to Open Food Facts",
      });
    } else {
      showMessage(MESSAGES[code] || MESSAGES.GENERIC, true);
    }
  }

  function labelFor(id) {
    return labels[id] || id;
  }

  // A vegan product is also vegetarian, so "Vegan" alone is enough then.
  function renderDiet(diet) {
    const container = $("diet");
    container.textContent = "";
    const status = diet || { vegan: "unknown", vegetarian: "unknown" };
    const shown = status.vegan === "yes" ? ["vegan"] : ["vegan", "vegetarian"];
    for (const kind of shown) {
      const text = DIET_TEXT[kind][status[kind]];
      if (!text) continue; // unknown
      const badge = document.createElement("span");
      badge.className = `diet-badge diet-${status[kind]}`;
      badge.textContent = text;
      container.appendChild(badge);
    }
    if (!container.childElementCount) {
      const badge = document.createElement("span");
      badge.className = "diet-badge diet-unknown";
      badge.textContent = "Vegan/vegetarian: unknown";
      container.appendChild(badge);
    }
  }

  function renderProduct(product) {
    // Verdict banner, or a hint when no allergens are selected.
    const verdict = $("verdict");
    const assessment = product.assessment;
    if (assessment) {
      const kind = VERDICTS[assessment.verdict];
      const names = assessment.results
        .filter((r) => r.status === assessment.verdict)
        .map((r) => labelFor(r.allergen));
      verdict.className = `verdict verdict-${assessment.verdict}`;
      $("verdict-icon").textContent = kind.icon;
      $("verdict-text").textContent = kind.text(names);
      verdict.hidden = false;
      $("select-hint").hidden = true;
    } else {
      verdict.hidden = true;
      $("select-hint").hidden = false;
    }

    const image = $("product-image");
    if (product.image_url) {
      image.src = product.image_url;
      image.alt = `Photo of ${product.name}`;
      image.hidden = false;
    } else {
      image.removeAttribute("src");
      image.hidden = true;
    }
    $("product-name").textContent = product.name;
    $("product-brand").textContent = product.brand || "";
    $("product-quantity").textContent = product.quantity || "";

    const nutriscore = $("nutriscore");
    nutriscore.className = "nutriscore";
    if (product.nutriscore) {
      nutriscore.textContent = `Nutri-Score ${product.nutriscore.toUpperCase()}`;
      nutriscore.classList.add(`nutriscore-${product.nutriscore}`);
    } else {
      nutriscore.textContent = "Nutri-Score not available";
    }

    renderDiet(product.diet);

    const list = $("allergen-results");
    list.textContent = "";
    const results = assessment
      ? [...assessment.results].sort((a, b) =>
          labelFor(a.allergen).localeCompare(labelFor(b.allergen), "en")
        )
      : [];
    for (const result of results) {
      const li = document.createElement("li");
      const name = document.createElement("span");
      name.textContent = labelFor(result.allergen);
      const status = document.createElement("span");
      status.className = `status-${result.status}`;
      status.textContent = STATUS_TEXT[result.status];
      li.append(name, status);
      list.appendChild(li);
    }
    $("results-heading").hidden = results.length === 0;

    $("ingredients-text").textContent = product.ingredients_text || "No ingredients listed.";
    $("source-link").href = product.source.product_url;

    $("result").hidden = false;
    $("result").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // --- camera scanner (html5-qrcode) ---------------------------------------------

  let scanner = null;
  let scanHandled = false; // the decoder can report the same code on several frames

  function disableCamera(message) {
    const button = $("scan-button");
    button.disabled = true;
    button.setAttribute("aria-describedby", "camera-message");
    $("camera-message").textContent = message;
    $("camera-message").hidden = false;
  }

  function cameraSupported() {
    return (
      window.isSecureContext &&
      navigator.mediaDevices &&
      typeof navigator.mediaDevices.getUserMedia === "function" &&
      typeof window.Html5Qrcode === "function"
    );
  }

  // Scan area: a wide, flat box that suits 1-D barcodes (85 % of the camera width).
  function scanBox(viewWidth, viewHeight) {
    const width = Math.max(50, Math.floor(viewWidth * 0.85));
    const height = Math.max(50, Math.floor(Math.min(viewHeight * 0.6, width * 0.5)));
    return { width, height };
  }

  async function startScan() {
    clearMessage();
    scanHandled = false;
    $("scanner").hidden = false;
    $("scan-button").hidden = true;
    $("scanner").scrollIntoView({ behavior: "smooth", block: "start" });
    const formats = window.Html5QrcodeSupportedFormats;
    scanner = new window.Html5Qrcode("reader", {
      formatsToSupport: [formats.EAN_13, formats.EAN_8, formats.UPC_A],
      // The browser's own BarcodeDetector (Chrome on Android) is much faster than the
      // JavaScript decoder; other browsers fall back to it automatically.
      experimentalFeatures: { useBarCodeDetectorIfSupported: true },
      verbose: false,
    });
    try {
      await scanner.start(
        { facingMode: "environment" }, // back camera preferred
        {
          fps: 15,
          qrbox: scanBox,
          // Back camera in HD: thin barcode lines stay sharp enough to decode.
          videoConstraints: {
            facingMode: "environment",
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
        },
        onScanSuccess,
        () => {} // called for every frame without a barcode
      );
    } catch (e) {
      await stopScan();
      disableCamera(MESSAGES.CAMERA_UNAVAILABLE);
      return;
    }
    try {
      // Continuous autofocus where the camera supports it; ignored elsewhere.
      await scanner.applyVideoConstraints({ advanced: [{ focusMode: "continuous" }] });
    } catch (e) {
      // not supported by this camera or browser
    }
  }

  async function stopScan() {
    if (scanner) {
      try {
        if (scanner.isScanning) await scanner.stop();
        scanner.clear();
      } catch (e) {
        // already stopped
      }
      scanner = null;
    }
    $("scanner").hidden = true;
    $("scan-button").hidden = false;
  }

  async function onScanSuccess(decodedText) {
    if (scanHandled) return;
    scanHandled = true;
    if (navigator.vibrate) navigator.vibrate(80); // short feedback on phones
    await stopScan();
    $("barcode-input").value = decodedText;
    checkProduct(decodedText);
  }

  // --- footer: deployed version ----------------------------------------------------

  async function loadVersion() {
    try {
      const response = await fetch("/version");
      const info = await response.json();
      const sha = info.commit_sha === "unknown" ? "unknown" : info.commit_sha.slice(0, 7);
      $("app-version").textContent = `BiteCheck ${info.version} (${sha})`;
    } catch (e) {
      // keep the plain name
    }
  }

  // --- wiring ----------------------------------------------------------------------

  document.addEventListener("DOMContentLoaded", () => {
    initCollapse();
    loadAllergens();
    loadVersion();

    if (cameraSupported()) {
      $("scan-button").addEventListener("click", startScan);
      $("scan-cancel").addEventListener("click", stopScan);
    } else {
      disableCamera(MESSAGES.CAMERA_NEEDS_HTTPS);
    }

    $("barcode-form").addEventListener("submit", (event) => {
      event.preventDefault();
      checkProduct($("barcode-input").value);
    });
  });
})();
