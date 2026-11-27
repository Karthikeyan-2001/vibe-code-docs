# Scan: studybuddy-ai
_Scanned 2026-11-23 · 26 files · 20 source files · 383 lines_

> Automated first pass. Verify every item against the code before documenting it.

## Stack
- **ai**: OpenAI
- **database**: Supabase, Supabase (SSR), Supabase (local config / migrations)
- **framework**: Next.js
- **language**: TypeScript
- **payments**: Stripe
- **styling**: Lucide icons, Tailwind CSS
- **tooling**: ESLint
- **ui**: React
- **built with (hints)**: Bolt.new

## Languages
| Language | Files | Lines |
|---|---|---|
| TypeScript (React) | 10 | 194 |
| TypeScript | 7 | 105 |
| JavaScript | 2 | 7 |
| JSON | 2 | 29 |
| example | 1 | 7 |
| .gitignore | 1 | 3 |
| Markdown | 1 | 3 |
| CSS | 1 | 1 |
| SQL | 1 | 34 |

## Top-level folders
`app` (10), `(root)` (8), `components` (4), `lib` (3), `supabase` (1)

## Entry points
- `app/layout.tsx`
- `app/page.tsx`
- `middleware.ts`

## Scripts
**package.json**
- `dev`: `next dev`
- `build`: `next build`
- `start`: `next start`
- `lint`: `next lint`

## Pages / screens (5)
| URL | File | Source |
|---|---|---|
| `/` | `app/page.tsx` | file-based route |
| `/dashboard` | `app/dashboard/page.tsx` | file-based route |
| `/decks/[id]` | `app/decks/[id]/page.tsx` | file-based route |
| `/login` | `app/login/page.tsx` | file-based route |
| `/pricing` | `app/pricing/page.tsx` | file-based route |

## API endpoints (3)
| Method | Path | File | Source |
|---|---|---|---|
| POST | `/api/checkout` | `app/api/checkout/route.ts` | file-based route |
| POST | `/api/generate` | `app/api/generate/route.ts` | file-based route |
| POST | `/api/webhooks/stripe` | `app/api/webhooks/stripe/route.ts` | file-based route |

## Data
| Table / model | Evidence |
|---|---|
| `cards` | SQL supabase/migrations/0001_init.sql; query in app/api/generate/route.ts; query in app/decks/[id]/page.tsx |
| `decks` | SQL supabase/migrations/0001_init.sql; query in app/api/generate/route.ts; query in app/dashboard/page.tsx; query in app/decks/[id]/page.tsx; query in components/AdminStats.tsx |
| `profiles` | SQL supabase/migrations/0001_init.sql; query in app/api/webhooks/stripe/route.ts; query in app/dashboard/page.tsx; query in components/AdminStats.tsx |
- **RLS enabled (migrations)**: `decks`, `profiles`
- **Tables with policies**: `decks`, `profiles`
- **Schema files**: `supabase/migrations/0001_init.sql`

## Environment variables (7): names only
| Name | Public? | Secret-looking? | Declared in | Used in |
|---|---|---|---|---|
| `NEXT_PUBLIC_SITE_URL` | yes |  | .env.example | `app/api/checkout/route.ts` |
| `NEXT_PUBLIC_STRIPE_PRICE_ID` | yes |  | .env.example | `app/api/checkout/route.ts` |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | yes |  | .env.example | `lib/supabase/client.ts`, `lib/supabase/server.ts`, `middleware.ts` |
| `NEXT_PUBLIC_SUPABASE_URL` | yes |  | .env.example | `lib/supabase/admin.ts`, `lib/supabase/client.ts`, `lib/supabase/server.ts` +1 |
| `OPENAI_API_KEY` | no | yes | .env.example | `app/api/generate/route.ts` |
| `STRIPE_SECRET_KEY` | no | yes | .env.example | `app/api/checkout/route.ts` |
| `SUPABASE_SERVICE_ROLE_KEY` | no | yes | .env.example | `lib/supabase/admin.ts` |

## Tests: 0 file(s)

## Risk hints (8): confirm each by reading the code
| Severity | Area | Issue | Location | Note |
|---|---|---|---|---|
| 🔴 critical | Security | Supabase service-role key referenced in client-side code | `components/AdminStats.tsx` | The service-role key bypasses all Row Level Security. It must only be used on the server. |
| 🔴 critical | Security | Tables created without Row Level Security in migrations | `cards` | With Supabase, a table without RLS can be read/changed by anyone holding the public anon key (which is in your frontend). Confirm in the dashboard. |
| 🟠 high | Security | Server endpoint with no visible authentication check | `app/api/generate/route.ts` | Anyone on the internet can call it directly. Confirm it is meant to be public, otherwise check the session inside the handler. |
| 🟠 high | Security | Stripe webhook handler without signature verification | `app/api/webhooks/stripe/route.ts` | Anyone could fake a 'payment succeeded' event. Use stripe.webhooks.constructEvent with STRIPE_WEBHOOK_SECRET. |
| 🟡 medium | Maintainability | Type/lint errors ignored during build | `next.config.js` | Errors are hidden instead of fixed; bugs can ship silently. |
| 🟡 medium | Reliability | Empty catch block (errors silently swallowed) | `app/login/page.tsx` | Failures disappear without a trace; log or show them. |
| 🟡 medium | Security | Raw HTML injection (possible XSS if content comes from users) | `components/Flashcard.tsx:9` | Check the HTML is sanitized (e.g. DOMPurify) or comes from a trusted source. |
| 🟡 medium | Testing | No automated tests found | `-` | Changes can break things without anyone noticing. |

## File inventory
| File | Lines |
|---|---|
| `.env.example` | 7 |
| `.gitignore` | 3 |
| `README.md` | 3 |
| `app/api/checkout/route.ts` | 20 |
| `app/api/generate/route.ts` | 24 |
| `app/api/webhooks/stripe/route.ts` | 13 |
| `app/dashboard/page.tsx` | 23 |
| `app/decks/[id]/page.tsx` | 17 |
| `app/globals.css` | 1 |
| `app/layout.tsx` | 11 |
| `app/login/page.tsx` | 34 |
| `app/page.tsx` | 14 |
| `app/pricing/page.tsx` | 19 |
| `components/AdminStats.tsx` | 20 |
| `components/DeckCard.tsx` | 10 |
| `components/Flashcard.tsx` | 13 |
| `components/GenerateForm.tsx` | 33 |
| `lib/supabase/admin.ts` | 7 |
| `lib/supabase/client.ts` | 6 |
| `lib/supabase/server.ts` | 11 |
| `middleware.ts` | 24 |
| `next.config.js` | 6 |
| `package.json` | 28 |
| `supabase/migrations/0001_init.sql` | 34 |
| `tailwind.config.js` | 1 |
| `tsconfig.json` | 1 |
