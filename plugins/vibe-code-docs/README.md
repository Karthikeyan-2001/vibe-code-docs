# vibe-code-docs

Turn any vibe-coded or AI-generated app into a complete project guide in Markdown and PDF: a plain-English overview, architecture, HLD, LLD, Mermaid flowcharts and sequence diagrams, ERD, API reference, environment-variable table, setup guide, change cookbook and a severity-ranked security and health report. Every claim cites a real file in your project, nothing in your code is modified, and secrets are never copied into the docs.

## Commands

- `/vibe-code-docs:document [path] [--audience owner|developer|both] [--depth quick|standard|deep]`: full guide → `docs/PROJECT_GUIDE.md` + `docs/PROJECT_GUIDE.pdf`
- `/vibe-code-docs:health-check [path]`: security and code-health report only → `docs/HEALTH_REPORT.md`
- `/vibe-code-docs:explain <file | folder | feature>`: plain-English walkthrough of one part, with a diagram

Or just ask: "document my app", "is my app safe?", "explain how login works".

## Setup

Python 3.9+ is required. For rendered diagrams install mermaid-cli (`npm i -g @mermaid-js/mermaid-cli`); for the PDF you need Chrome/Chromium/Edge, WeasyPrint or wkhtmltopdf. Without them you still get the Markdown guide with live Mermaid diagrams.

See the repository README for the full section list, an example output and customisation options.
