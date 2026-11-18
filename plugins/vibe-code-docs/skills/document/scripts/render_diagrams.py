#!/usr/bin/env python3
"""
render_diagrams.py: render Mermaid diagrams to SVG/PNG and report syntax errors.

Usage:
  python3 render_diagrams.py docs/diagrams             # every *.mmd in the folder
  python3 render_diagrams.py a.mmd b.mmd --formats png  # specific files
  python3 render_diagrams.py docs/PROJECT_GUIDE.md --check   # validate ```mermaid blocks inside a Markdown file

Requires mermaid-cli (`mmdc`, from @mermaid-js/mermaid-cli) and a Chrome/Chromium.
Exit code 1 if any diagram fails, so you can loop: fix → re-run → until clean.
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import find_mmdc, render_mermaid  # noqa: E402

MERMAID_BLOCK = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)


def lint(src: str) -> list[str]:
    """Cheap static checks that catch the most common Mermaid mistakes before rendering."""
    warnings = []
    first = next((l.strip() for l in src.splitlines() if l.strip() and not l.strip().startswith("%%")), "")
    if not first.startswith(("flowchart", "graph")):
        return warnings  # label rules below only apply to flowcharts
    for i, line in enumerate(src.splitlines(), 1):
        s = re.sub(r'"[^"]*"', '""', line.strip())  # ignore text that is already quoted
        if re.match(r"^end\s*(-->|---|-\.->)", s) or re.search(r"(-->|---)\s*end\s*$", s):
            warnings.append(f"line {i}: 'end' used as a node id (reserved word)")
        # unquoted label containing risky chars:  id[foo (bar)] or id(foo/bar)
        for m in re.finditer(r"\b\w+\s*(\[|\(|\{)(?!\[|\(|\{|\"|/|\\)([^\]\)\}\"]*?[():;/#@&][^\]\)\}\"]*?)(\]|\)|\})", s):
            if not s.startswith(("%%", "classDef", "style", "click", "linkStyle")) and "-->" not in m.group(0):
                warnings.append(f"line {i}: label `{m.group(2).strip()[:40]}` has special characters; wrap it in double quotes")
                break
    return warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help=".mmd files, folders containing them, or a .md file with --check")
    ap.add_argument("--formats", default="svg,png", help="comma list: svg,png (default both)")
    ap.add_argument("--scale", type=int, default=2, help="PNG scale factor (default 2)")
    ap.add_argument("--check", action="store_true", help="validate only (render to a temp dir)")
    args = ap.parse_args()

    mmdc = find_mmdc()
    if not mmdc:
        print("FAIL mermaid-cli (mmdc) not found. Install with `npm i -g @mermaid-js/mermaid-cli`, "
              "or paste diagrams into https://mermaid.live to check them by hand.")
        sys.exit(2)

    jobs: list[tuple[str, Path]] = []   # (label, mmd path)
    tmp = Path(tempfile.mkdtemp(prefix="vcd-diagrams-"))
    for raw in args.paths:
        p = Path(raw)
        if p.is_dir():
            jobs += [(str(f), f) for f in sorted(p.glob("*.mmd"))]
        elif p.suffix.lower() in (".md", ".markdown"):
            text = p.read_text(encoding="utf-8")
            for n, m in enumerate(MERMAID_BLOCK.finditer(text), 1):
                line = text.count("\n", 0, m.start()) + 1
                f = tmp / f"block-{n:02d}.mmd"
                f.write_text(m.group(1), encoding="utf-8")
                jobs.append((f"{p.name} block {n} (line {line})", f))
        elif p.exists():
            jobs.append((str(p), p))
        else:
            print(f"WARN {raw} does not exist")

    if not jobs:
        print("No diagrams found.")
        sys.exit(0)

    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    failed = 0
    for label, src in jobs:
        text = src.read_text(encoding="utf-8")
        for w in lint(text):
            print(f"LINT {label}: {w}")
        outs = [tmp / f"{src.stem}.svg"] if args.check else [src.with_suffix("." + f) for f in formats]
        ok_all, err = True, ""
        for out in outs:
            ok, err = render_mermaid(src, out, mmdc, scale=args.scale)
            if not ok:
                ok_all = False
                break
        if ok_all:
            print(f"OK   {label}" + ("" if args.check else "  → " + ", ".join(o.name for o in outs)))
        else:
            failed += 1
            print(f"FAIL {label}\n     " + err.replace("\n", "\n     "))

    print(f"\n{len(jobs) - failed}/{len(jobs)} diagrams rendered" + (f", {failed} failed: fix the syntax (see references/mermaid-guide.md) and re-run" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
