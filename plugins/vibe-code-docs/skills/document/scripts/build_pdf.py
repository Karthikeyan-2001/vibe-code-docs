#!/usr/bin/env python3
"""
build_pdf.py: turn PROJECT_GUIDE.md into a polished PDF.

  • renders every ```mermaid block to a PNG (mermaid-cli) and embeds it as a figure
  • Markdown → HTML (python-markdown, or pandoc as fallback)
  • adds a cover page, a clickable table of contents, callout styling, page numbers
  • prints to PDF with headless Chrome/Chromium → WeasyPrint → wkhtmltopdf (first that works)

Usage:
  python3 build_pdf.py docs/PROJECT_GUIDE.md [--out docs/PROJECT_GUIDE.pdf]
                       [--title "My App"] [--subtitle "Project Guide"] [--css custom.css] [--keep-html]

Also writes docs/_build/<name>.html (open it in any browser and Print → Save as PDF as a last resort).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SKILL_DIR, find_chrome, find_mmdc, render_mermaid  # noqa: E402

MERMAID_BLOCK = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)


# ------------------------------------------------------------- diagrams ---
def render_blocks(md: str, build: Path) -> tuple[str, int, list[str]]:
    """Replace ```mermaid blocks with <figure> HTML pointing at rendered PNGs."""
    mmdc = find_mmdc()
    ok_count, failures = 0, []
    diag_dir = build / "diagrams"
    diag_dir.mkdir(parents=True, exist_ok=True)

    def repl(m: re.Match) -> str:
        nonlocal ok_count
        src = m.group(1)
        digest = hashlib.sha1(src.encode()).hexdigest()[:10]
        mmd = diag_dir / f"d-{digest}.mmd"
        png = diag_dir / f"d-{digest}.png"
        mmd.write_text(src, encoding="utf-8")
        err = "mermaid-cli (mmdc) not installed"
        if mmdc:
            ok, err = (True, "") if png.exists() and png.stat().st_size else render_mermaid(mmd, png, mmdc, scale=2)
            if ok:
                ok_count += 1
                w = png_width(png)
                style = f' style="width:{w // 2}px"' if w else ""
                return f'\n<figure class="diagram"><img src="{png.resolve().as_uri()}"{style} alt="diagram"></figure>\n'
        line = md.count("\n", 0, m.start()) + 1
        failures.append(f"line {line}: {err.splitlines()[0] if err else 'unknown error'}")
        return ('\n<figure class="diagram failed"><pre><code>' + html.escape(src) +
                '</code></pre><figcaption>Diagram could not be rendered here. Paste the code into '
                'https://mermaid.live to view it.</figcaption></figure>\n')

    return MERMAID_BLOCK.sub(repl, md), ok_count, failures


def png_width(path: Path) -> int | None:
    """Pixel width from the PNG header (no Pillow needed)."""
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(head[16:20], "big")
    except Exception:
        pass
    return None


# ------------------------------------------------------------- markdown ---
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def fix_lists(md: str) -> str:
    """python-markdown needs a blank line before a list; GitHub doesn't. Add one where missing."""
    out, in_fence, prev = [], False, ""
    for line in md.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if (not in_fence and LIST_ITEM.match(line) and prev.strip() and not LIST_ITEM.match(prev)
                and not prev.lstrip().startswith(("|", ">", "#")) and not prev.startswith((" ", "\t"))):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def soften_code(body: str) -> str:
    """Let long inline paths wrap at / . _ - instead of overflowing table cells."""
    def repl(m):
        inner = re.sub(r"([/._\-])(?![^<]*>)", r"\1<wbr>", m.group(1))
        return f"<code>{inner}</code>"
    parts = re.split(r"(<pre>.*?</pre>)", body, flags=re.S)
    return "".join(p if p.startswith("<pre>") else re.sub(r"<code>(.*?)</code>", repl, p, flags=re.S) for p in parts)
def slugify(value: str, separator: str = "-") -> str:
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"[^\w\s-]", "", value, flags=re.U).strip().lower()
    return re.sub(r"[\s_]+", separator, value)


def md_to_html(md: str) -> tuple[str, str]:
    try:
        import markdown  # type: ignore
        conv = markdown.Markdown(
            extensions=["extra", "sane_lists", "toc", "admonition"],
            extension_configs={"toc": {"slugify": slugify, "permalink": False}},
            output_format="html5",
        )
        return conv.convert(md), "python-markdown"
    except ImportError:
        pass
    pandoc = shutil.which("pandoc")
    if pandoc:
        r = subprocess.run([pandoc, "-f", "gfm+raw_html", "-t", "html5", "--section-divs=false"],
                           input=md, capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout, "pandoc"
        r = subprocess.run([pandoc, "-f", "gfm", "-t", "html5"], input=md, capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout, "pandoc"
    # last resort: escaped text so the PDF still exists
    return "<pre>" + html.escape(md) + "</pre>", "plain-text fallback"


def ensure_heading_ids(body: str) -> str:
    seen: dict[str, int] = {}

    def repl(m):
        tag, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
        if "id=" in attrs:
            return m.group(0)
        base = slugify(inner) or "section"
        n = seen.get(base, 0)
        seen[base] = n + 1
        hid = base if n == 0 else f"{base}-{n}"
        return f'<{tag} id="{hid}"{attrs}>{inner}</{tag}>'
    return re.sub(r"<(h[23])([^>]*)>(.*?)</\1>", repl, body, flags=re.S)


def build_toc(body: str) -> str:
    items = re.findall(r'<(h[23])[^>]*id="([^"]+)"[^>]*>(.*?)</\1>', body, flags=re.S)
    parts = ['<nav class="toc"><h2>Contents</h2><ul>']
    in_li = in_sub = False
    for tag, hid, inner in items:
        text = html.unescape(re.sub(r"<[^>]+>", "", inner).replace("<wbr>", "")).strip()
        if text.lower() in ("table of contents", "contents"):
            continue
        link = f'<a href="#{hid}">{html.escape(text)}</a>'
        if tag == "h2":
            if in_sub:
                parts.append("</ul>")
                in_sub = False
            if in_li:
                parts.append("</li>")
            parts.append(f"<li>{link}")
            in_li = True
        else:
            if not in_sub:
                parts.append("<ul>")
                in_sub = True
            parts.append(f"<li>{link}</li>")
    if in_sub:
        parts.append("</ul>")
    if in_li:
        parts.append("</li>")
    parts.append("</ul></nav>")
    return "".join(parts)


def strip_md_toc(body: str) -> str:
    """Remove the Markdown 'Table of Contents' section (the PDF gets its own)."""
    return re.sub(r'<h2[^>]*>\s*(?:Table of )?Contents\s*</h2>.*?(?=<h2)', "", body, count=1, flags=re.S | re.I)


def style_callouts(body: str) -> str:
    def repl(m):
        inner = m.group(1)
        txt = re.sub(r"<[^>]+>", "", inner).strip()
        cls = ""
        if txt.startswith(("⚠", "❗", "🔴", "🚨")):
            cls = ' class="warn"'
        elif txt.startswith(("✅", "🟢")):
            cls = ' class="ok"'
        return f"<blockquote{cls}>{inner}</blockquote>"
    return re.sub(r"<blockquote>(.*?)</blockquote>", repl, body, flags=re.S)


def extract_meta(md: str) -> tuple[str | None, list[str], str]:
    """Pull '# Title' and the '> Generated … · Stack: …' line for the cover."""
    title, meta = None, []
    m = re.search(r"^#\s+(.+)$", md, re.M)
    if m:
        title = m.group(1).strip()
    g = re.search(r"^>\s*(Generated .+)$", md, re.M)
    if g:
        for part in (re.sub(r"[`*_]", "", x).strip() for x in g.group(1).split("·")):
            if not part:
                continue
            if meta and ":" not in part and not part.lower().startswith("generated"):
                meta[-1] += " · " + part   # e.g. "Stack: Next.js · Supabase · Stripe" stays on one line
            else:
                meta.append(part)
        md = md[: g.start()] + md[g.end():]
    return title, meta, md


# ------------------------------------------------------------ PDF engines ---
def pdf_chrome(html_path: Path, out: Path) -> tuple[bool, str]:
    chrome = find_chrome()
    if not chrome:
        return False, "Chrome/Chromium not found"
    base = [chrome, "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--run-all-compositor-stages-before-draw",
            "--no-pdf-header-footer", "--print-to-pdf-no-header", "--no-first-run", "--disable-sync",
            "--disable-background-networking", "--disable-component-update", "--disable-extensions", "--allow-file-access-from-files",
            f"--print-to-pdf={out}", html_path.resolve().as_uri()]
    for headless in ("--headless=new", "--headless"):
        try:
            r = subprocess.run([base[0], headless] + base[1:], capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            continue
        if out.exists() and out.stat().st_size > 1000:
            return True, f"Chrome ({Path(chrome).name})"
        last = (r.stderr or "").strip().splitlines()[-1:] if r else []
    return False, "Chrome failed: " + (" ".join(last) if last else "no output")


def pdf_weasyprint(html_path: Path, out: Path) -> tuple[bool, str]:
    try:
        from weasyprint import HTML  # type: ignore
    except Exception:
        exe = shutil.which("weasyprint")
        if not exe:
            return False, "WeasyPrint not installed"
        r = subprocess.run([exe, str(html_path), str(out)], capture_output=True, text=True)
        return (r.returncode == 0 and out.exists()), "WeasyPrint (CLI)"
    HTML(filename=str(html_path)).write_pdf(str(out))
    return out.exists(), "WeasyPrint"


def pdf_wkhtmltopdf(html_path: Path, out: Path) -> tuple[bool, str]:
    exe = shutil.which("wkhtmltopdf")
    if not exe:
        return False, "wkhtmltopdf not installed"
    r = subprocess.run([exe, "--enable-local-file-access", "--footer-center", "[page]", "--footer-font-size", "8",
                        str(html_path), str(out)], capture_output=True, text=True)
    return (r.returncode == 0 and out.exists()), "wkhtmltopdf"


def page_count(pdf: Path) -> int | None:
    try:
        from pypdf import PdfReader  # type: ignore
        return len(PdfReader(str(pdf)).pages)
    except Exception:
        pass
    exe = shutil.which("pdfinfo")
    if exe:
        r = subprocess.run([exe, str(pdf)], capture_output=True, text=True)
        m = re.search(r"Pages:\s+(\d+)", r.stdout)
        if m:
            return int(m.group(1))
    return None


# ------------------------------------------------------------------ main ---
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("--out", help="output PDF (default: next to the markdown)")
    ap.add_argument("--title", help="cover title (default: the document's # heading)")
    ap.add_argument("--subtitle", default="Project Guide")
    ap.add_argument("--css", help="extra CSS file appended after the default print.css")
    ap.add_argument("--keep-html", action="store_true", help="(HTML is always kept in _build/; flag kept for compatibility)")
    args = ap.parse_args()

    src = Path(args.markdown).resolve()
    if not src.exists():
        sys.exit(f"Not found: {src}")
    out = Path(args.out).resolve() if args.out else src.with_suffix(".pdf")
    build = src.parent / "_build"
    build.mkdir(parents=True, exist_ok=True)

    md = src.read_text(encoding="utf-8")
    doc_title, meta, md = extract_meta(md)
    title = args.title or (re.sub(r"\s*[:\-–—]\s*(Project Guide|Health Report)\s*$", "", doc_title or "") or src.stem)

    md, n_ok, failures = render_blocks(md, build)
    body, converter = md_to_html(fix_lists(md))
    body = ensure_heading_ids(body)
    body = strip_md_toc(body)
    body = style_callouts(body)
    body = soften_code(body)
    toc = build_toc(body)

    css = (SKILL_DIR / "templates" / "print.css").read_text(encoding="utf-8")
    if args.css:
        css += "\n" + Path(args.css).read_text(encoding="utf-8")
    if not meta:
        meta = [f"Generated {date.today().isoformat()}"]
    cover = (f'<section class="cover"><div class="eyebrow">Documentation</div>'
             f'<h1>{html.escape(title)}</h1><div class="subtitle">{html.escape(args.subtitle)}</div>'
             f'<div class="meta">{"".join(f"<div>{html.escape(x)}</div>" for x in meta)}</div></section>')
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}: {html.escape(args.subtitle)}</title>'
           f"<style>{css}</style></head><body>{cover}{toc}<main class=\"content\">{body}</main></body></html>")
    html_path = build / (src.stem + ".html")
    html_path.write_text(doc, encoding="utf-8")

    engine, notes = None, []
    for fn in (pdf_chrome, pdf_weasyprint, pdf_wkhtmltopdf):
        ok, info = fn(html_path, out)
        if ok:
            engine = info
            break
        notes.append(info)

    print(f"Markdown → HTML: {converter}")
    print(f"Diagrams: {n_ok} rendered" + (f", {len(failures)} FAILED" if failures else ""))
    for f in failures:
        print(f"  FAIL diagram at {f}")
    print(f"HTML: {html_path}")
    if engine:
        pc = page_count(out)
        print(f"PDF: {out} ({engine}{f', {pc} pages' if pc else ''}, {out.stat().st_size // 1024} KB)")
    else:
        print("FAIL no PDF engine worked: " + "; ".join(notes))
        print(f"Fallback: open {html_path} in a browser and use Print → Save as PDF,"
              " or run `npx md-to-pdf` on the Markdown file.")
        sys.exit(1)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
