<div align="center">

<img src="plugins/vibe-code-docs/.claude-plugin/icon.png" width="96" alt="vibe-code-docs icon">

# vibe-code-docs

**You vibe-coded an app. Now understand it.**

A Claude plugin that reads your codebase and writes the documentation you never had:
a plain-English project guide with **architecture, HLD, LLD, flowcharts, sequence diagrams, ERD, API reference, setup steps, a change cookbook and a security health report**, delivered as **Markdown + PDF**.

[Install](#install) · [What you get](#what-you-get) · [Commands](#commands) · [Example](examples/studybuddy-ai/docs/PROJECT_GUIDE.md) · [How it works](#how-it-works)

</div>

![Example PDF pages: cover, architecture, user flow, health report](assets/preview.png)

---

## Why

Tools like Cursor, Lovable, Bolt, v0, Replit and Claude let anyone ship a working app in a weekend. But then:

- you don't know which file does what, so every change feels risky,
- a developer or investor asks "how does it work?" and you can't answer,
- you have no idea whether your database is open to the internet.

`vibe-code-docs` acts as a **senior architect and a patient teacher**. It reads every relevant file, traces how your app actually works, and explains it twice: once in plain English, once technically, with real file paths for every claim.

## What you get

`docs/PROJECT_GUIDE.md` and `docs/PROJECT_GUIDE.pdf`:

| # | Section | What's in it |
|---|---|---|
| 1 | **TL;DR** | What the app does in 3 sentences, features, stack, health rating 🟢🟡🔴 |
| 2 | **The Big Picture** | An analogy for the whole system, system-context diagram, "a day in the life" |
| 3 | **Tech Stack** | Every technology, its version, and what it does *in your app* |
| 4 | **Project Map** | Annotated folder tree + "where do I change…?" table |
| 5 | **High-Level Design** | Architecture diagram, components, data flow, external services, auth model, deployment |
| 6 | **Low-Level Design** | Component map, module breakdown, pages & routes, API reference, ERD, state, error handling |
| 7 | **Key Flows** | User-flow chart, request lifecycle, a sequence diagram per key journey with the exact file chain |
| 8 | **Config & Env Vars** | Every variable: required?, public or secret?, where to get it (names only, never values) |
| 9 | **Run & Deploy** | Copy-paste setup, scripts, how deployment works, common errors |
| 10 | **Change Cookbook** | Recipes for *your* app: add a page, add a DB field, change prices… |
| 11 | **Health Report** | Severity-ranked findings (exposed secrets, missing auth, RLS, fake webhooks, XSS…) + "fix these 5 first" |
| 12 | **Glossary** | Every technical term in one plain sentence |
| A/B | **Appendices** | File index, and every unverified assumption so you know what to double-check |

Plus `docs/diagrams/*.mmd|.svg|.png`: 8–10 Mermaid diagrams you can edit and reuse.

👉 **See a full example:** [`examples/studybuddy-ai/docs/PROJECT_GUIDE.md`](examples/studybuddy-ai/docs/PROJECT_GUIDE.md) ([PDF](examples/studybuddy-ai/docs/PROJECT_GUIDE.pdf)), generated from the deliberately flawed sample app in [`examples/studybuddy-ai`](examples/studybuddy-ai).

## Install

### Claude Code (plugin marketplace)

```bash
/plugin marketplace add Karthikeyan-2001/vibe-code-docs
/plugin install vibe-code-docs@vibe-code-docs
```

Or from your terminal:

```bash
claude plugin marketplace add Karthikeyan-2001/vibe-code-docs
claude plugin install vibe-code-docs@vibe-code-docs
```

### Claude apps (claude.ai / desktop)

1. Download `vibe-code-docs-skill.zip` from the [Releases](../../releases) page (or build it: `./scripts/package-skill.sh`).
2. Upload it as a skill in Claude's settings (Capabilities → Skills).
3. Upload a zip of your project and say *"Document this app"*.

### Manual (any Claude Code project)

```bash
git clone https://github.com/Karthikeyan-2001/vibe-code-docs
cp -r vibe-code-docs/plugins/vibe-code-docs/skills/document ~/.claude/skills/vibe-code-docs
```

## Commands

| Command | What it does |
|---|---|
| `/vibe-code-docs:document [path] [--audience owner\|developer\|both] [--depth quick\|standard\|deep]` | Full project guide (Markdown + PDF) |
| `/vibe-code-docs:health-check [path]` | Only the security & health report, fast |
| `/vibe-code-docs:explain <file \| folder \| feature>` | Explain one part, e.g. `/vibe-code-docs:explain "what happens when someone signs up"` |

You can also just ask in plain words: *"document my app"*, *"is my app safe?"*, *"explain src/lib/auth.ts"*. The skills trigger automatically.

**Depth options**

- `quick`: TL;DR, big picture, stack, architecture, user flow, top risks (5–10 pages)
- `standard` (default): everything above
- `deep`: standard plus every exported function and an example request for every endpoint

## How it works

```mermaid
flowchart LR
  scan["1. Scan<br/>scan_repo.py"] --> read["2. Read the code<br/>trace key flows"]
  read --> diag["3. Diagrams<br/>render_diagrams.py"]
  diag --> write["4. Write guide<br/>section spec"]
  write --> health["5. Health report<br/>checklist"]
  health --> pdf["6. PDF<br/>build_pdf.py"]
  pdf --> verify["7. Verify<br/>verify_docs.py"]
  verify -->|"FAIL"| write
```

| Script | Job |
|---|---|
| `scan_repo.py` | Read-only recon: file inventory, stack detection (Next.js, Vite/React, SvelteKit, Nuxt, Remix, Astro, Expo, Express, FastAPI, Flask, Django, Supabase, Firebase, Prisma, Drizzle…), pages, API endpoints, env-var **names**, tables, RLS coverage, and automated risk hints with secrets redacted |
| `render_diagrams.py` | Renders Mermaid to SVG/PNG, lints common mistakes, reports exact parse errors so Claude fixes them before they reach your docs |
| `build_pdf.py` | Markdown → styled PDF with cover page, clickable contents, rendered diagrams, callout boxes and page numbers (Chrome/Chromium → WeasyPrint → wkhtmltopdf fallback) |
| `verify_docs.py` | Quality gate: every file path cited must exist (no invented files), no secrets leaked, all sections present, all diagrams render, PDF has pages and images |

### Ground rules the skill follows

1. **Evidence only.** Every claim cites a real file. Anything uncertain is tagged ⚠️ Unverified and collected in Appendix B.
2. **Read-only.** It never edits your code. It only writes inside `docs/`.
3. **No secret leaks.** Env vars are documented by name; hardcoded secrets are reported by location, redacted.
4. **Two layers.** Every section starts with a 💡 plain-English summary.
5. **Honest, kind health report.** Real risks, real locations, concrete fixes, and what's good.

## Requirements

- **Python 3.9+** (scripts use only the standard library; `markdown` and `pypdf` are used if present)
- **For diagrams:** [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) → `npm i -g @mermaid-js/mermaid-cli`
- **For the PDF:** Google Chrome / Chromium / Edge (already on most machines), or WeasyPrint, or wkhtmltopdf

Missing a tool? You still get the Markdown guide with live Mermaid diagrams (GitHub and VS Code render them), and the skill tells you the one command that would produce the PDF.

## Repo layout

```text
vibe-code-docs/
├── .claude-plugin/marketplace.json          # marketplace catalog
├── plugins/vibe-code-docs/
│   ├── .claude-plugin/{plugin.json,icon.png}
│   ├── README.md
│   └── skills/
│       ├── document/                         # /vibe-code-docs:document (main skill)
│       │   ├── SKILL.md
│       │   ├── references/                   # section spec, Mermaid guide, health checklist, stack detection, style
│       │   ├── templates/                    # guide skeleton + print.css
│       │   └── scripts/                      # scan, render, build PDF, verify
│       ├── health-check/SKILL.md             # /vibe-code-docs:health-check
│       └── explain/SKILL.md                  # /vibe-code-docs:explain
├── examples/studybuddy-ai/                   # sample vibe-coded app + its generated docs
├── scripts/package-skill.sh                  # builds the claude.ai skill zip
└── assets/preview.png
```

## Customising

- **Branding:** pass `--css my-brand.css` to `build_pdf.py`, or edit `templates/print.css` (colours are CSS variables at the top).
- **Sections:** edit `references/doc-structure.md`; it's the spec the skill writes to.
- **Health rules:** add checks to `references/health-checklist.md` or risk patterns to `scan_repo.py`.

## Contributing

Issues and PRs welcome, especially new framework detectors, health checks and example apps. Please run the pipeline on `examples/studybuddy-ai` before submitting:

```bash
S=plugins/vibe-code-docs/skills/document/scripts
python3 $S/scan_repo.py examples/studybuddy-ai
python3 $S/verify_docs.py examples/studybuddy-ai/docs/PROJECT_GUIDE.md --project examples/studybuddy-ai --pdf examples/studybuddy-ai/docs/PROJECT_GUIDE.pdf
claude plugin validate .
```

## License

MIT. See [LICENSE](LICENSE).
