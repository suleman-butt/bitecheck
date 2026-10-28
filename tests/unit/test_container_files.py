"""Static checks of the Dockerfile and .dockerignore (NFR-C1–C10).

The image itself is checked with the commands in the README (AC-C.1–C.5); these tests
catch regressions in the files without needing Docker (NFR-Q4).
"""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent
DOCKERFILE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
DOCKERIGNORE = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()


def _instructions(name: str) -> list[str]:
    return re.findall(rf"^{name}\s+(.+)$", DOCKERFILE, flags=re.MULTILINE)


def test_nfr_c1_multi_stage_on_python_312_slim() -> None:
    assert _instructions("FROM") == ["python:3.12-slim AS builder", "python:3.12-slim"]
    assert "COPY --from=builder /opt/venv /opt/venv" in DOCKERFILE
    assert "COPY app/ ./app/" in DOCKERFILE


def test_nfr_c2_runs_as_uid_10001() -> None:
    assert _instructions("USER") == ["10001:10001"]
    assert "--uid 10001" in DOCKERFILE
    assert "--gid 10001" in DOCKERFILE


def test_nfr_c3_build_args_become_env() -> None:
    for name in ("APP_VERSION", "GIT_COMMIT_SHA", "BUILD_TIME"):
        assert re.search(rf"^ARG {name}=", DOCKERFILE, flags=re.MULTILINE)
        assert f'{name}="${{{name}}}"' in DOCKERFILE


def test_nfr_c4_oci_labels() -> None:
    for key in ("title", "version", "revision", "created", "source", "licenses"):
        assert f"org.opencontainers.image.{key}=" in DOCKERFILE


def test_nfr_c5_exposes_8080_and_execs_uvicorn() -> None:
    assert _instructions("EXPOSE") == ["8080"]
    (cmd,) = _instructions("CMD")
    assert cmd.startswith('["sh", "-c", "exec uvicorn app.main:app ')
    for flag in (
        "--host 0.0.0.0",
        "--port ${PORT}",
        "--proxy-headers",
        "--forwarded-allow-ips",
        "--timeout-graceful-shutdown 10",
    ):
        assert flag in cmd
    assert "--workers" not in cmd
    assert not _instructions("ENTRYPOINT")  # `docker run IMAGE id -u` must work


def test_nfr_c6_python_env() -> None:
    assert "PYTHONDONTWRITEBYTECODE=1" in DOCKERFILE
    assert "PYTHONUNBUFFERED=1" in DOCKERFILE


def test_nfr_c7_dockerignore_excludes_required_paths() -> None:
    required = {
        ".git",
        "tests/",
        ".venv/",
        "__pycache__/",
        "reports/",
        "docs/",
        ".env*",
        ".vscode/",
        ".idea/",
    }
    assert required <= set(DOCKERIGNORE)


def test_nfr_c9_no_env_files_or_secrets_copied() -> None:
    copies = _instructions("COPY")
    assert all(".env" not in line for line in copies)
    assert not re.search(r"OFF_BASIC_AUTH", DOCKERFILE)


def test_nfr_c10_no_docker_healthcheck() -> None:
    assert not _instructions("HEALTHCHECK")
