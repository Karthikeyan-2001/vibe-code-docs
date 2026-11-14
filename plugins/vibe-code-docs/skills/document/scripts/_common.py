"""Shared helpers for vibe-code-docs scripts. Standard library only."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent

# ---------------------------------------------------------------- secrets ---
# (label, regex). Values are never printed in full: see redact().
SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Stripe live secret key", re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{16,}")),
    ("Stripe test secret key", re.compile(r"\b(?:sk|rk)_test_[0-9A-Za-z]{16,}")),
    ("Stripe webhook secret", re.compile(r"\bwhsec_[0-9A-Za-z]{16,}")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[0-9A-Za-z_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[0-9A-Za-z_\-]{32,}")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[0-9A-Za-z_]{20,}")),
    ("Slack token", re.compile(r"\bxox[abposr]-[0-9A-Za-z\-]{10,}")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("Database URL with password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|rediss)://[^\s:/@'\"]+:[^\s@'\"]{3,}@[^\s'\"]+")),
    ("Resend API key", re.compile(r"\bre_[0-9A-Za-z]{8,}_[0-9A-Za-z]{8,}")),
    ("SendGrid API key", re.compile(r"\bSG\.[0-9A-Za-z_\-]{16,}\.[0-9A-Za-z_\-]{16,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("JWT (possibly a Supabase key)", re.compile(r"\beyJ[0-9A-Za-z_\-]{10,}\.eyJ[0-9A-Za-z_\-]{10,}\.[0-9A-Za-z_\-]{10,}")),
]

# Patterns that are usually public by design (lower severity when found in client code).
USUALLY_PUBLIC = {"Google API key", "JWT (possibly a Supabase key)", "Stripe test secret key"}


def redact(value: str) -> str:
    value = value.strip()
    if value.startswith("-----BEGIN"):
        return "-----BEGIN … PRIVATE KEY----- (redacted)"
    m = re.match(r"^([a-z+]+://)", value)
    if m:
        return m.group(1) + "••••:••••@••••"
    keep = 7 if len(value) > 14 else 3
    return value[:keep] + "••••"


def find_secrets(text: str) -> list[tuple[str, str, int]]:
    """Return (label, redacted_value, line_number) for each secret-looking match."""
    hits = []
    seen = set()
    for label, pat in SECRET_PATTERNS:
        for m in pat.finditer(text):
            key = (m.start(), m.end())
            if any(s <= m.start() < e for s, e in seen):
                continue
            seen.add(key)
            line = text.count("\n", 0, m.start()) + 1
            hits.append((label, redact(m.group(0)), line))
    return hits


# ------------------------------------------------------------- binaries ---
CHROME_CANDIDATES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_chrome() -> str | None:
    env = os.environ.get("CHROME_PATH") or os.environ.get("PUPPETEER_EXECUTABLE_PATH")
    if env and Path(env).exists():
        return env
    for c in CHROME_CANDIDATES:
        p = shutil.which(c) if not os.path.isabs(c) else (c if Path(c).exists() else None)
        if p:
            return p
    # Playwright-managed Chromium
    for base in [Path.home() / ".cache/ms-playwright", Path.home() / "Library/Caches/ms-playwright"]:
        if base.exists():
            for p in sorted(base.glob("chromium-*/chrome-*/chrome")) + sorted(base.glob("chromium-*/chrome-mac/Chromium.app/Contents/MacOS/Chromium")):
                return str(p)
    return None


def find_mmdc() -> list[str] | None:
    """Command prefix for mermaid-cli, or None."""
    p = shutil.which("mmdc")
    if p:
        return [p]
    local = Path("node_modules/.bin/mmdc")
    if local.exists():
        return [str(local.resolve())]
    npx = shutil.which("npx")
    if npx:
        try:
            r = subprocess.run([npx, "--no-install", "mmdc", "--version"], capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                return [npx, "--no-install", "mmdc"]
        except Exception:
            pass
    return None


_PUPPETEER_CFG: str | None = None


def puppeteer_config() -> str:
    """Write (once) a puppeteer config that works in containers and with system Chrome."""
    global _PUPPETEER_CFG
    if _PUPPETEER_CFG and Path(_PUPPETEER_CFG).exists():
        return _PUPPETEER_CFG
    cfg = {"args": ["--no-sandbox", "--disable-setuid-sandbox", "--disable-gpu"]}
    chrome = find_chrome()
    if chrome and not os.environ.get("PUPPETEER_EXECUTABLE_PATH"):
        cfg["executablePath"] = chrome
    fd, path = tempfile.mkstemp(prefix="vcd-puppeteer-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(cfg, f)
    _PUPPETEER_CFG = path
    return path


MERMAID_THEME = {
    "theme": "base",
    "themeVariables": {
        "fontFamily": "Inter, Segoe UI, Helvetica, Arial, sans-serif",
        "fontSize": "15px",
        "primaryColor": "#f3f0ff",
        "primaryBorderColor": "#5b3fd1",
        "primaryTextColor": "#1f2328",
        "lineColor": "#5c6370",
        "secondaryColor": "#eef6ff",
        "tertiaryColor": "#fff6e5",
        "clusterBkg": "#fafbfc",
        "clusterBorder": "#c9ced6",
    },
    "flowchart": {"htmlLabels": True, "curve": "basis", "padding": 12},
    "sequence": {"mirrorActors": False, "showSequenceNumbers": False},
}

_MERMAID_CFG: str | None = None


def mermaid_config() -> str:
    global _MERMAID_CFG
    if _MERMAID_CFG and Path(_MERMAID_CFG).exists():
        return _MERMAID_CFG
    fd, path = tempfile.mkstemp(prefix="vcd-mermaid-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(MERMAID_THEME, f)
    _MERMAID_CFG = path
    return path


def render_mermaid(src: Path, out: Path, mmdc: list[str], scale: int = 2, timeout: int = 120) -> tuple[bool, str]:
    """Render one .mmd file. Returns (ok, error_message)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = mmdc + ["-i", str(src), "-o", str(out), "-b", "white",
                  "-c", mermaid_config(), "-p", puppeteer_config(), "-q"]
    if out.suffix == ".png":
        cmd += ["-s", str(scale), "-w", "1400"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timed out"
    if r.returncode != 0 or not out.exists() or out.stat().st_size == 0:
        msg = (r.stderr or r.stdout or "unknown error").strip()
        # keep the useful part of mermaid's parse errors
        lines = [ln for ln in msg.splitlines()
                 if ln.strip() and not ln.strip().startswith("at ") and ".mjs:" not in ln and ".js:" not in ln]
        return False, "\n".join(lines[:8])
    return True, ""
