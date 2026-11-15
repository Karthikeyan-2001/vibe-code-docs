# Writing style: documentation for someone who didn't write the code

## Voice
- Confident, friendly, non-judgmental. The owner built something real; help them own it.
- Second person ("your app", "you'll find") for the owner; neutral for technical sections.
- Honest. "This part is fragile" is kinder than silence.

## Structure every section the same way
1. `> 💡 **In plain English:**` 1–3 sentences, zero jargon.
2. Diagram or table if it helps.
3. Technical detail with file paths.
4. `> ⚠️ **Watch out:**` for traps, if any.

## Plain-English techniques
- **Lead with what and why, then how.** "This file handles payments. It exists so your app never touches card numbers. Here's how it works…"
- **Use the app's own words**: real page names, button labels, feature names (grep the UI strings).
- **Analogies** for systems, then drop them. Keep them accurate:
  - Frontend = shop floor customers see · API = staff-only back room · Database = warehouse with labelled shelves · Auth = bouncer checking IDs · Env vars = the keys on the manager's keyring · Webhook = the bank phoning you when a payment clears · Cache = a sticky note so you don't walk to the warehouse every time · Migration = the renovation plan for the warehouse shelves.
- **Define jargon on first use**: "an *API route* (a URL your app's own code answers, like a phone extension)". Then add it to the Glossary.
- **Numbers over adjectives**: "34 files, 3 API routes, 5 tables", not "a moderately complex app".

## Formatting
- Short paragraphs (≤ 4 lines). Tables over walls of text. Numbered lists for any process.
- File paths in backticks, always relative to the project root.
- Code excerpts only when they explain something, ≤ 15 lines, with the path above. Never paste whole files.
- One idea per bullet.
- Headings numbered as in `doc-structure.md` so cross-references work ("see 6.4").

## Callouts
```markdown
> 💡 **In plain English:** …
> ⚠️ **Watch out:** …
> ✅ **Good news:** …
> ⚠️ **Unverified:** … (also list in Appendix B)
```

## Words to avoid
"simply", "just", "obviously", "trivial", "easy". They make a confused reader feel worse. Also avoid unexplained acronyms and hedging every sentence: mark uncertainty once with ⚠️ instead.
