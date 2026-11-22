# Health report checklist

Check each item against the real code. Only report what you confirmed; scanner hints are leads, not findings.

## Severity rules

| Severity | Use when | Examples |
|---|---|---|
| 🔴 **Critical** | Data breach, money loss, or account takeover is plausible now | secret key in client code or git; DB readable/writable by anyone (no RLS); admin route without auth; webhook without signature check that grants paid access |
| 🟠 **High** | Serious bug or security gap needing specific conditions | missing ownership check (user A can edit user B's item by changing an id); no input validation on writes; XSS via `dangerouslySetInnerHTML` with user content; secrets logged |
| 🟡 **Medium** | Reliability/maintainability problem that will bite soon | errors swallowed silently; no loading/error states; giant 800-line component; duplicated logic; no env validation; no pagination |
| 🔵 **Low** | Hygiene | unused deps, TODOs, console.logs, inconsistent naming, missing README |

Overall rating: 🔴 if any Critical · 🟡 if any High or 3+ Medium · 🟢 otherwise.

## Security

- [ ] **Secrets in code**: API keys/tokens/passwords in source files, committed `.env` (check `.gitignore` covers `.env*`), keys in `git log -p` history if git is available (`git log -p | grep -E 'sk_live|AKIA|-----BEGIN'` quietly; report location only).
- [ ] **Secrets exposed to the browser**: secret-looking vars with `NEXT_PUBLIC_` / `VITE_` / `EXPO_PUBLIC_` / `REACT_APP_` prefix; service-role keys (`SUPABASE_SERVICE_ROLE_KEY`) imported in client components; OpenAI/Stripe secret calls from the browser.
- [ ] **Authentication on every server entry point**: each API route / server action / edge function checks the session *inside the handler* (middleware alone can be bypassed for API routes if the matcher misses them).
- [ ] **Authorization / ownership (IDOR)**: queries filter by the current user (`.eq('user_id', user.id)`, `where: { userId }`); updates/deletes check ownership.
- [ ] **Supabase RLS / Firebase rules**: migrations contain `enable row level security` + policies for every table; `firestore.rules` not `allow read, write: if true`. No migrations → ⚠️ Unverified + 🔴 "check in dashboard now".
- [ ] **Input validation**: request bodies validated (zod/yup/pydantic) before DB writes.
- [ ] **Injection**: string-built SQL (`` `SELECT … ${x}` ``), `eval`, `child_process` with user input, raw `$queryRawUnsafe`.
- [ ] **XSS**: `dangerouslySetInnerHTML`, `v-html`, `innerHTML =` with user data; markdown rendered without sanitizing.
- [ ] **Webhooks**: Stripe/others verify signatures (`stripe.webhooks.constructEvent`); idempotency.
- [ ] **CORS**: `Access-Control-Allow-Origin: *` on authenticated endpoints.
- [ ] **Rate limiting** on login, signup, password reset, AI endpoints (cost!) and email sending.
- [ ] **File uploads**: type/size limits, public bucket exposure.
- [ ] **Passwords** (hand-rolled auth): hashed with bcrypt/argon2, never plain/MD5/SHA1.
- [ ] **Dependencies**: very old major versions; known-vulnerable packages if `npm audit`/`pip-audit` output is available offline (don't install tools).

## Reliability

- [ ] Errors caught and shown to users; not `catch {}` or `console.log(err)` only.
- [ ] React error boundaries / `error.tsx` / `not-found.tsx`.
- [ ] Loading and empty states.
- [ ] Env vars validated at startup (fails loudly vs. undefined at runtime).
- [ ] Unhandled promises (`async` calls without `await` or `.catch`).
- [ ] External calls have timeouts/retries where it matters (payments, AI).
- [ ] Race conditions on payments/credits (double charging, negative balances).

## Maintainability (typical vibe-code smells)

- [ ] Giant files (> 400 lines) and god components.
- [ ] Duplicate implementations of the same thing (two Supabase clients, three date formatters, copy-pasted fetch logic).
- [ ] Dead code: unused components/routes/files, commented-out blocks.
- [ ] Mixed patterns: half server actions / half API routes; two styling systems; two state libraries.
- [ ] `any` everywhere / TypeScript errors ignored (`ignoreBuildErrors: true`, `// @ts-ignore`).
- [ ] Hardcoded values that should be config (URLs, prices, emails).
- [ ] TODO/FIXME/HACK count.
- [ ] Unused dependencies in `package.json`.

## Testing & ops

- [ ] Any tests? What do they cover? (Usually none: say so and suggest the 3 most valuable first tests.)
- [ ] CI runs lint/typecheck/tests?
- [ ] Logging/monitoring (Sentry, logs) present?
- [ ] Database backups / migrations under version control?
- [ ] README with setup steps?

## Performance

- [ ] N+1 queries (DB call inside a loop/map).
- [ ] Lists without pagination/limit.
- [ ] Huge client bundles (heavy libs imported in client components, everything `"use client"`).
- [ ] Unoptimised images (`<img>` with large assets vs `next/image`).
- [ ] Missing indexes on frequently filtered columns (if schema visible).

## Writing each finding

```markdown
| 3 | 🔴 Critical | Security | Supabase service-role key used in browser code | `src/lib/supabaseAdmin.ts:4` (imported by `src/pages/Admin.tsx`) | Anyone can open dev tools, copy this key and read or delete every row in your database. | Move admin queries to a Supabase Edge Function or server route; rotate the key in Supabase → Settings → API. |
```
Be specific: file, line, what an attacker/user could actually do, and the concrete fix.
