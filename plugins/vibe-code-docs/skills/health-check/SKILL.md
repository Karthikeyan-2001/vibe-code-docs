---
name: health-check
description: Fast security and code-health audit of a vibe-coded / AI-generated app, written in plain English for a non-developer owner, with severity-ranked findings (exposed secrets, missing auth checks, Supabase RLS, IDOR, XSS, unverified webhooks, swallowed errors, giant files) and a "fix these first" list. Use when the user asks "is my app safe?", "what's wrong with my code?", "security check", "audit my app", or wants only the health report without full documentation.
argument-hint: "[path-to-project]"
---

# Vibe-Code Health Check

A focused version of the full documentation run: produce only the **Health Report**, quickly, without touching the code.

`SKILL_DIR` for shared scripts and references = `${CLAUDE_PLUGIN_ROOT}/skills/document` (if not substituted, find it with `find / -path '*document/scripts/scan_repo.py' 2>/dev/null | head -1`).

## Rules
- **Read-only.** Never modify the user's code.
- **Never print secret values**, only names and locations, redacted (`sk_live_••••`).
- **Confirm every finding by reading the code.** Scanner hints are leads; drop false positives.
- Plain English first, technical detail second.

## Steps

1. **Scan**
   ```bash
   python3 "$SKILL_DIR/scripts/scan_repo.py" <project> --out <project>/docs/_notes
   ```
   Read `scan.md`, especially *Risk hints*, *Environment variables* and *Endpoints*.

2. **Audit**: open `$SKILL_DIR/references/health-checklist.md` and work through it against the actual code. Priorities, in order:
   1. Secrets in source or exposed to the browser (public env prefixes, service-role keys in client code)
   2. Server entry points (API routes, server actions, edge functions) without auth checks inside the handler
   3. Missing ownership checks (user A can read/edit user B's data)
   4. Supabase RLS / Firebase rules missing or `if true`
   5. Payment/webhook handlers without signature verification
   6. Unvalidated input, injection, XSS
   7. Reliability and maintainability smells

3. **Write `docs/HEALTH_REPORT.md`**:
   ```markdown
   # <App Name>: Health Report
   > Generated <date> · <stack one-liner>

   > 💡 **In plain English:** <2–3 sentence verdict a non-developer understands>

   **Overall: 🟢/🟡/🔴** · n critical · n high · n medium · n low

   ## Top 5 things to fix first
   1. … (why, where, effort 🟢 minutes / 🟡 hours / 🔴 days)

   ## All findings
   | # | Severity | Area | Issue | Location | Why it matters | Suggested fix |

   ## What's good
   - …

   ## Not checked / unverified
   - … (e.g. "RLS policies live in the Supabase dashboard; check them there")
   ```

4. **Optional PDF**, if the user wants one:
   ```bash
   python3 "$SKILL_DIR/scripts/build_pdf.py" <project>/docs/HEALTH_REPORT.md --title "<App Name>" --subtitle "Health Report" --out <project>/docs/HEALTH_REPORT.pdf
   ```

5. **Verify**: `python3 "$SKILL_DIR/scripts/verify_docs.py" <project>/docs/HEALTH_REPORT.md --project <project> --no-sections` (fix any leaked secret or wrong path).

6. **Reply** with the overall rating, the top 3 issues in one line each, and offer to run `/vibe-code-docs:document` for the full guide.
