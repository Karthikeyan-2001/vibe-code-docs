# Stack detection cheat sheet

Confirm everything `scan_repo.py` reports by opening the file it points at.

## Frontend / full-stack frameworks

| Signal | Stack | Where routes live |
|---|---|---|
| `next` dep + `app/**/page.tsx` | Next.js **App Router** | folder = URL; `(group)` folders don't count; `[id]` = dynamic; `route.ts` = API; `layout.tsx` wraps children; `"use server"` = server actions |
| `next` dep + `pages/**` | Next.js **Pages Router** | `pages/about.tsx` → `/about`; `pages/api/*` = API routes; `getServerSideProps` = server data |
| `vite` + `react-router-dom` | React SPA | `<Route path=…>` or `createBrowserRouter([...])`, usually `src/App.tsx` / `src/main.tsx` / `src/routes.tsx` |
| `@tanstack/react-router` | React SPA (TanStack) | `src/routes/` file-based or route tree |
| `nuxt` | Nuxt (Vue) | `pages/`, `server/api/` |
| `@sveltejs/kit` | SvelteKit | `src/routes/**/+page.svelte`, `+server.ts` = API, `+page.server.ts` = loaders/actions |
| `astro` | Astro | `src/pages/` |
| `@remix-run/*` / `react-router` v7 framework | Remix / RR7 | `app/routes/` (dot = slash), `loader`/`action` exports |
| `expo` / `react-native` | Mobile | `app/` (expo-router) or navigation stack definitions |
| plain `index.html` + JS | Static site | each `.html` is a page |

**Lovable / Bolt / v0 tells:** Vite + React + shadcn/ui (`components/ui/*`, `components.json`) + Tailwind + Supabase client in `src/integrations/supabase/` or `src/lib/supabase.ts`. Usually no custom backend; logic lives in the browser + Supabase (RLS, edge functions in `supabase/functions/`).

## Backends

| Signal | Stack | Routes |
|---|---|---|
| `express` | Express | `app.get/post(...)`, `router.*`, `app.use('/prefix', router)`; combine prefixes |
| `fastify`, `hono`, `koa`, `@nestjs/*` | Node API | `fastify.get`, `app.get`, `@Controller('x') @Get()` |
| `fastapi` | FastAPI | `@app.get("/x")`, `@router.post`, `APIRouter(prefix=...)` |
| `flask` | Flask | `@app.route("/x", methods=[...])`, blueprints with `url_prefix` |
| `django` | Django | `urls.py` `path()` → views; `models.py`; DRF `ViewSet`s |
| `supabase/functions/*/index.ts` | Supabase Edge Functions | function name = endpoint `/functions/v1/<name>` |
| `netlify/functions`, `api/` (Vercel) | Serverless | file = endpoint |
| `convex/` | Convex | `query`/`mutation`/`action` exports |
| `firebase.json`, `functions/` | Firebase | `onRequest`, `onCall`, Firestore triggers |

## Data layer

| Signal | Meaning | Schema source |
|---|---|---|
| `prisma/schema.prisma` | Prisma ORM | `model X { … }` blocks (authoritative) |
| `drizzle.config.*`, `pgTable(` | Drizzle | `schema.ts` |
| `supabase/migrations/*.sql` | Supabase Postgres | migrations (authoritative; look for `create policy` = RLS) |
| `supabase.from('x')` only | Supabase, no migrations | **infer** from queries → ⚠️ Unverified |
| `src/integrations/supabase/types.ts` | Lovable-generated DB types | very good schema evidence |
| `mongoose.Schema` / `model(` | MongoDB | schema files |
| `collection(db, 'x')` / `doc(` | Firestore | infer; check `firestore.rules` |
| `models.py` (Django) / SQLAlchemy `Base` | Python ORM | model classes |
| `*.sql`, `knexfile`, `typeorm` | Others | migrations/entities |

## Auth

| Signal | Provider |
|---|---|
| `next-auth` / `@auth/*` | Auth.js (`[...nextauth]` route, `auth.ts`) |
| `@clerk/*` | Clerk (`middleware.ts` with `clerkMiddleware`) |
| `supabase.auth.*` | Supabase Auth |
| `firebase/auth` | Firebase Auth |
| `@kinde-oss`, `@auth0`, `lucia`, `better-auth` | others |
| `jsonwebtoken`, `bcrypt`, custom `/login` | hand-rolled auth: review carefully |

## State & data fetching

`useState`/`useReducer` (local) · `createContext` (shared) · `zustand`, `jotai`, `redux`/`@reduxjs/toolkit` (global stores) · `@tanstack/react-query`, `swr` (server cache) · `nuqs`/search params (URL state) · Server Components (no client state).

## Integrations (grep imports)

Payments `stripe`, `@lemonsqueezy`, `paddle` · Email `resend`, `@sendgrid`, `nodemailer`, `postmark` · AI `openai`, `@anthropic-ai/sdk`, `@google/generative-ai`, `ai` (Vercel AI SDK), `langchain` · Storage `@aws-sdk/client-s3`, `uploadthing`, `cloudinary`, `supabase.storage` · Analytics `posthog`, `@vercel/analytics`, `mixpanel`, `gtag` · Monitoring `@sentry/*` · Maps `mapbox-gl`, `@react-google-maps` · Realtime `pusher`, `socket.io`, `supabase.channel`.

## Hosting & CI

`vercel.json` / `.vercel` → Vercel · `netlify.toml` → Netlify · `Dockerfile`, `docker-compose.yml` → containers · `fly.toml` → Fly.io · `render.yaml` → Render · `railway.json` → Railway · `wrangler.toml` → Cloudflare · `firebase.json` → Firebase Hosting · `.github/workflows/*.yml` → GitHub Actions (read what they run) · `.replit` → Replit.
