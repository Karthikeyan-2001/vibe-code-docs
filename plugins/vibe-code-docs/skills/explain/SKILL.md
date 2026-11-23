---
name: explain
description: Explain one file, folder, feature or user flow of a vibe-coded app in plain English, with a Mermaid diagram, the exact file chain, and what is safe vs risky to change. Use when the user points at a specific part of their codebase and asks "what does this do?", "how does login work?", "explain this file", "trace what happens when I click X", or "where is Y handled?".
argument-hint: "<file | folder | feature or flow, e.g. 'checkout' or src/lib/auth.ts>"
---

# Explain This Part of My App

The user wants to understand **one specific part** of their codebase. Target: `$ARGUMENTS` (a file path, folder, feature name or flow like "what happens when someone signs up"). If it's empty, ask what they want explained.

Shared references live in `${CLAUDE_PLUGIN_ROOT}/skills/document/references/` (if not substituted, find them with `find / -path '*document/references/mermaid-guide.md' 2>/dev/null | head -1`). Use `mermaid-guide.md` for diagram syntax and `writing-style.md` for tone.

## Rules
- **Read-only.** Never change the code.
- **Evidence only**: cite file paths (and line numbers for key moments). Mark guesses ⚠️ Unverified.
- Never print secret values.

## Steps

1. **Locate it.** File/folder → open it. Feature/flow → search UI text, route names, function names (`grep -rn "Sign up" src`, `grep -rn "checkout" --include=*.ts*`) until you find the entry point (button, page, route).
2. **Trace it** end to end: UI event → handler → API/server action → validation → database/service calls → response → what the user sees. Note every file along the way and what it imports or calls.
3. **Answer in the chat** (create a file only if the user asks to save it; then write `docs/explain/<slug>.md`):

   **💡 In plain English** — 2–4 sentences, an analogy if it helps.

   **Diagram** — one Mermaid diagram: `sequenceDiagram` for a flow, `flowchart` for a file/module's relationships. If a renderer is available, render it with `${CLAUDE_PLUGIN_ROOT}/skills/document/scripts/render_diagrams.py` to make sure it's valid.

   **Step by step** — numbered, each step with its `file:line`.

   **File chain** — `Button.tsx → actions/signup.ts → supabase.auth.signUp → profiles table`

   **Key code** — at most 1–2 short excerpts (≤ 15 lines each) that matter most, each explained line by line in plain words.

   **Safe to change / careful / don't touch** — a three-row table: what can be edited freely (text, styles), what needs care (validation, queries), what will break things (auth checks, schema, webhook handling).

   **⚠️ Things I noticed** — any bugs or risks in this part (skip the section if none).

4. Offer one natural follow-up (explain the next connected piece, or run `/vibe-code-docs:document` for the whole app).
