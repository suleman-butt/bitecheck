# Optional: only created when billing_account_id is set. Otherwise the budget is
# set by hand in the console (DR-051).
resource "google_billing_budget" "bitecheck" {
  count = var.billing_account_id == "" ? 0 : 1

  billing_account = var.billing_account_id
  display_name    = "BiteCheck monthly budget"

  budget_filter {
    projects = ["projects/${data.google_project.this.number}"]
    # Measure usage before credits: with free-trial credits the net cost stays
    # at zero and the alerts would never fire (DR-051).
    credit_types_treatment = "EXCLUDE_ALL_CREDITS"
  }

  amount {
    specified_amount {
      # Must match the billing account's currency.
      currency_code = "EUR"
      units         = tostring(var.budget_amount_eur)
    }
  }

  # Alerts go to the billing account's administrators and users (default recipients).
  threshold_rules {
    threshold_percent = 0.5
  }
  threshold_rules {
    threshold_percent = 0.9
  }
  threshold_rules {
    threshold_percent = 1.0
  }

  depends_on = [google_project_service.this]
}
