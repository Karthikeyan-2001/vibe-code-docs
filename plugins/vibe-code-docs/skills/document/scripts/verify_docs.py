#!/usr/bin/env python3
"""
verify_docs.py: quality gate for the generated guide. Fix every FAIL, re-run until clean.

Checks:
  • file paths in backticks actually exist in the project (catches invented files)
  • no secret-looking strings leaked into the docs
  • required sections are present (per depth)
  • every ```mermaid block renders (if mermaid-cli is available)
  • no unfilled template placeholders ({{…}})
  • plain-English callouts exist, ⚠️ Unverified items are collected in Appendix B
  • the PDF exists, has pages and contains images

Usage:
  python3 verify_docs.py docs/PROJECT_GUIDE.md --project . [--pdf docs/PROJECT_GUIDE.pdf]
                         [--depth quick|standard|deep] [--no-sections]
Exit code 1 if any FAIL.
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import find_mmdc, find_secrets, render_mermaid  # noqa: E402

MERMAID_BLOCK = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)
FENCE = re.compile(r"^```.*?^```[ \t]*$", re.S | re.M)
PATH_EXT = r"(?:tsx?|jsx?|mjs|cjs|vue|svelte|astro|py|rb|php|go|rs|java|kt|swift|dart|cs|sql|prisma|json|jsonc|ya?ml|toml|md|mdx|css|scss|html|env|lock|rules|sh|txt|ini|cfg|graphql|gql)"
PATH_RE = re.compile(rf"^(?:\./)?(?:[\w@.\-\[\]()+]+/)*[\w@.\-\[\]()+]+\.{PATH_EXT}(?::\d+(?:-\d+)?)?$")
# lines that mention a file that legitimately doesn't exist ("create X", "there is no X")
NEW_FILE_HINT = re.compile(r"\b(create|new|add|make|rename|copy|would|could|e\.g\.|example|such as|like|no|not|without|missing|absent|isn't|doesn't|none)\b", re.I)

REQUIRED = {
    "standard": [r"1\.\s*TL;?DR", r"2\.\s*The Big Picture", r"3\.\s*Tech Stack", r"4\.\s*Project Map",
                 r"5\.\s*High.Level Design", r"6\.\s*Low.Level Design", r"7\.\s*How It Works",
                 r"8\.\s*Configuration", r"9\.\s*Running", r"10\.\s*Change Cookbook", r"11\.\s*Health Report",
                 r"12\.\s*Glossary", r"Appendix A", r"Appendix B"],
    "quick": [r"TL;?DR", r"Big Picture", r"Tech Stack", r"High.Level Design", r"How It Works", r"Health Report", r"Appendix B"],
}
REQUIRED["deep"] = REQUIRED["standard"]


class Report:
    def __init__(self):
        self.fails, self.warns, self.oks = [], [], []

    def fail(self, m): self.fails.append(m)
    def warn(self, m): self.warns.append(m)
    def ok(self, m): self.oks.append(m)

    def print(self):
        for m in self.oks:
            print(f"OK   {m}")
        for m in self.warns:
            print(f"WARN {m}")
        for m in self.fails:
            print(f"FAIL {m}")
        print(f"\n{len(self.fails)} fail · {len(self.warns)} warn · {len(self.oks)} ok")


def check_paths(md: str, project: Path, rep: Report):
    prose = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), md)  # keep line numbers, skip code blocks
    all_files = None
    missing, wrong_folder, maybe_new, checked = [], [], [], 0
    for ln_no, line in enumerate(prose.splitlines(), 1):
        for span in re.findall(r"`([^`\n]+)`", line):
            for token in re.split(r"\s*(?:→|->|,|\s)\s*", span):
                token = token.strip().strip("()").rstrip(".:;")
                if not token or "://" in token or "*" in token or "{{" in token or token.startswith(("/", "~", "$", "@/", "#")):
                    continue
                if not PATH_RE.match(token):
                    continue
                path = re.sub(r":\d+(?:-\d+)?$", "", token).removeprefix("./")
                if "/" not in path and not (project / path).exists():
                    # bare filename: accept if it exists anywhere in the project
                    if all_files is None:
                        all_files = {p.name for p in project.rglob("*") if "node_modules" not in p.parts and ".git" not in p.parts}
                    checked += 1
                    if path not in all_files:
                        (maybe_new if NEW_FILE_HINT.search(line) else missing).append(f"line {ln_no}: `{path}`")
                    continue
                checked += 1
                if (project / path).exists():
                    continue
                if all_files is None:
                    all_files = {p.name for p in project.rglob("*") if "node_modules" not in p.parts and ".git" not in p.parts}
                if NEW_FILE_HINT.search(line):
                    maybe_new.append(f"line {ln_no}: `{path}`")
                elif Path(path).name in all_files:
                    wrong_folder.append(f"line {ln_no}: `{path}` (a file with this name exists elsewhere)")
                else:
                    missing.append(f"line {ln_no}: `{path}`")
    if missing:
        rep.fail(f"{len(missing)} referenced file(s) don't exist (invented or mistyped):\n       " + "\n       ".join(missing[:40]))
    if wrong_folder:
        rep.fail(f"{len(wrong_folder)} path(s) point to the wrong folder:\n       " + "\n       ".join(wrong_folder[:40]))
    if maybe_new:
        rep.warn(f"{len(maybe_new)} path(s) don't exist but the sentence suggests that's intended (new file / 'there is no X'); confirm:\n       " + "\n       ".join(maybe_new[:20]))
    if not (missing or wrong_folder):
        rep.ok(f"{checked} file path references exist")


def check_secrets(md: str, rep: Report):
    hits = find_secrets(md)
    env_values = [(i + 1, l) for i, l in enumerate(md.splitlines())
                  if re.match(r"^\s*[A-Z][A-Z0-9_]*(SECRET|KEY|TOKEN|PASSWORD)[A-Z0-9_]*\s*=\s*['\"]?[^\s'\"<>{}.]{12,}", l)]
    if hits or env_values:
        lines = [f"line {ln}: {label} ({red})" for label, red, ln in hits] + [f"line {ln}: env assignment with a real-looking value" for ln, _ in env_values]
        rep.fail("possible secrets in the docs (replace with the variable NAME or a redacted value like sk_live_••••):\n       " + "\n       ".join(lines[:30]))
    else:
        rep.ok("no secret-looking strings")


def check_sections(md: str, depth: str, rep: Report):
    heads = re.findall(r"^#{2,3}\s+(.+)$", md, re.M)
    missing = [pat.replace("\\s*", " ").replace("\\.", ".").replace(".?", "").replace(";?", ";") for pat in REQUIRED[depth]
               if not any(re.search(pat, h, re.I) for h in heads)]
    if missing:
        rep.fail(f"missing required section(s) for depth '{depth}': " + ", ".join(missing))
    else:
        rep.ok(f"all {len(REQUIRED[depth])} required sections present")


def check_mermaid(md: str, rep: Report):
    blocks = list(MERMAID_BLOCK.finditer(md))
    if not blocks:
        rep.warn("no Mermaid diagrams in the document")
        return
    mmdc = find_mmdc()
    if not mmdc:
        rep.warn(f"{len(blocks)} Mermaid block(s) not validated (mermaid-cli not installed)")
        return
    tmp = Path(tempfile.mkdtemp(prefix="vcd-verify-"))
    bad = []
    for n, m in enumerate(blocks, 1):
        src = tmp / f"b{n}.mmd"
        src.write_text(m.group(1), encoding="utf-8")
        ok, err = render_mermaid(src, tmp / f"b{n}.svg", mmdc)
        if not ok:
            line = md.count("\n", 0, m.start()) + 1
            bad.append(f"block {n} at line {line}: {err.splitlines()[0] if err else 'error'}")
    if bad:
        rep.fail(f"{len(bad)}/{len(blocks)} Mermaid diagram(s) fail to render:\n       " + "\n       ".join(bad))
    else:
        rep.ok(f"{len(blocks)} Mermaid diagrams render")


def check_content(md: str, depth: str, rep: Report, sections: bool):
    ph = sorted(set(re.findall(r"\{\{[^}]{1,60}\}\}", FENCE.sub("", md))))  # mermaid {{hexagons}} are fine
    if ph:
        rep.fail(f"{len(ph)} unfilled template placeholder(s): " + ", ".join(ph[:10]))
    tbd = len(re.findall(r"\b(TBD|TODO|lorem ipsum)\b", FENCE.sub("", md), re.I))
    if tbd:
        rep.warn(f"{tbd} TBD/TODO/lorem ipsum mention(s) in prose")
    if sections:
        n_h2 = len(re.findall(r"^##\s+\d+\.", md, re.M))
        n_plain = len(re.findall(r"💡", md))
        if n_h2 and n_plain < max(3, n_h2 // 2):
            rep.warn(f"only {n_plain} plain-English (💡) callouts for {n_h2} numbered sections; the owner needs these")
        else:
            rep.ok(f"{n_plain} plain-English callouts")
        body, _, appendix_b = md.partition("Appendix B")
        n_unv = len(re.findall(r"⚠️\s*\**\s*Unverified", body, re.I))
        if n_unv and appendix_b.count("|") < 4 and "None" not in appendix_b[:400]:
            rep.warn(f"{n_unv} ⚠️ Unverified item(s) in the text but Appendix B looks empty")
    words = len(re.findall(r"\w+", FENCE.sub("", md)))
    if depth != "quick" and sections and words < 1500:
        rep.warn(f"guide is short ({words} words). Fine for a tiny app, otherwise add depth")


def check_pdf(pdf: Path, md: str, rep: Report):
    if not pdf.exists():
        rep.fail(f"PDF not found: {pdf}")
        return
    if pdf.stat().st_size < 5000:
        rep.fail(f"PDF looks empty ({pdf.stat().st_size} bytes)")
        return
    try:
        from pypdf import PdfReader  # type: ignore
        r = PdfReader(str(pdf))
        pages = len(r.pages)
        images = 0
        for page in r.pages:
            try:
                images += len(page.images)
            except Exception:
                pass
        n_diag = len(MERMAID_BLOCK.findall(md))
        rep.ok(f"PDF has {pages} pages, {images} images")
        if n_diag and images < n_diag:
            rep.warn(f"PDF has {images} images but the guide has {n_diag} diagrams; some may not have rendered")
    except ImportError:
        rep.ok(f"PDF exists ({pdf.stat().st_size // 1024} KB); install pypdf for deeper checks")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("--project", default=".", help="project root the paths are relative to")
    ap.add_argument("--pdf")
    ap.add_argument("--depth", choices=["quick", "standard", "deep"], default="standard")
    ap.add_argument("--no-sections", action="store_true", help="skip section checks (for HEALTH_REPORT.md, explain notes)")
    ap.add_argument("--no-render", action="store_true", help="skip rendering Mermaid (faster)")
    args = ap.parse_args()

    md_path = Path(args.markdown)
    md = md_path.read_text(encoding="utf-8")
    project = Path(args.project).resolve()
    rep = Report()

    check_paths(md, project, rep)
    check_secrets(md, rep)
    if not args.no_sections:
        check_sections(md, args.depth, rep)
    if not args.no_render:
        check_mermaid(md, rep)
    check_content(md, args.depth, rep, not args.no_sections)
    if args.pdf:
        check_pdf(Path(args.pdf), md, rep)

    rep.print()
    sys.exit(1 if rep.fails else 0)


if __name__ == "__main__":
    main()
