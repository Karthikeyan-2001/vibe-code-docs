# StudyBuddy AI: Project Guide

> Generated 2026-11-23 by vibe-code-docs · Stack: Next.js 14 · Supabase · OpenAI · Stripe · Source: `examples/studybuddy-ai`

## Table of Contents

1. [TL;DR](#1-tldr)
2. [The Big Picture](#2-the-big-picture)
3. [Tech Stack](#3-tech-stack)
4. [Project Map](#4-project-map)
5. [High-Level Design (HLD)](#5-high-level-design-hld)
6. [Low-Level Design (LLD)](#6-low-level-design-lld)
7. [How It Works: Key Flows](#7-how-it-works-key-flows)
8. [Configuration & Environment Variables](#8-configuration-environment-variables)
9. [Running, Building & Deploying](#9-running-building-deploying)
10. [Change Cookbook](#10-change-cookbook)
11. [Health Report](#11-health-report)
12. [Glossary](#12-glossary)
- [Appendix A: File Index](#appendix-a-file-index)
- [Appendix B: Unverified Assumptions](#appendix-b-unverified-assumptions)

---

## 1. TL;DR

> 💡 **Read this if you read nothing else.**

**What it is:** StudyBuddy AI is a website where students paste their study notes and get a deck of flashcards written by AI. They can come back any time to flip through their decks. A paid "Pro" plan ($8/month, through Stripe) is advertised as unlimited decks.

**What users can do:**
- Create an account and sign in with email and password
- Paste notes and generate a 10-card flashcard deck
- See all their decks on a dashboard and study them card by card
- Upgrade to Pro through Stripe Checkout
- Admins see a small user/deck counter on the dashboard

**How it's built:** Next.js 14 (App Router) · Supabase for login and the database · OpenAI `gpt-4o-mini` for card generation · Stripe for subscriptions · hosting not configured in the repo.

**Health:** 🔴 Needs attention before real users. Anyone could read every user's flashcards, run up your OpenAI bill through the AI endpoint, or fake a Stripe payment to get Pro free. (3 critical · 2 high · 4 medium · 2 low)

## 2. The Big Picture

> 💡 **In plain English:** think of the app as a small study café. The **pages** are the dining room students sit in. The **API routes** are the kitchen behind a door, where the real work happens. **Supabase** is the filing cabinet that remembers every student and every deck, plus the doorman who checks IDs. **OpenAI** is a freelance writer the kitchen calls to write the flashcards, and **Stripe** is the card machine at the till.

```mermaid
flowchart LR
  student(["Student"]) -->|"Signs in, pastes notes, studies"| app("StudyBuddy AI web app")
  app -->|"Login, profiles, decks, cards"| supa[("Supabase")]
  app -->|"Turn notes into flashcards"| openai{{"OpenAI gpt-4o-mini"}}
  app -->|"Pro subscription checkout"| stripe{{"Stripe"}}
  stripe -->|"Webhook: checkout completed"| app
```
*Figure 1. System context: who uses the app and what it talks to.*

**A day in the life**
1. A student lands on `/` and clicks **Get started free**.
2. On `/login` they create an account. Supabase stores the login, and a database trigger creates their `profiles` row on the `free` plan.
3. On `/dashboard` they type a title, paste notes and click **Generate flashcards**.
4. The browser sends the notes to the app's kitchen (`/api/generate`), which asks OpenAI for 10 cards and saves the deck and cards in Supabase.
5. The student is taken to `/decks/<id>` and clicks cards to flip them.
6. If they click **Upgrade to Pro** on `/pricing`, Stripe takes payment, then tells the app (a webhook), and the app marks their profile as `pro`.

## 3. Tech Stack

> 💡 **In plain English:** these are the building blocks the app is made from. You don't need to learn all of them; the "what it does here" column is what matters.

| Layer | Technology | Version | What it does here | Configured in |
|---|---|---|---|---|
| Framework | Next.js (App Router) | 14.2.5 | Serves the pages and runs the server code (API routes) | `package.json`, `next.config.js` |
| UI | React | 18.3.1 | Builds the screens out of components | `package.json` |
| Language | TypeScript | ^5.5.4 | JavaScript with types; strict mode is **off** | `tsconfig.json` |
| Styling | Tailwind CSS | ^3.4.10 | Utility classes like `rounded-xl`, `p-4` | `tailwind.config.js`, `app/globals.css` |
| Icons | lucide-react | ^0.427.0 | Installed but not used in any file | `package.json` |
| Auth + database | Supabase (`@supabase/ssr`, `@supabase/supabase-js`) | ^0.4.0 / ^2.45.0 | Email/password login and the Postgres database | `lib/supabase/*.ts`, `supabase/migrations/0001_init.sql` |
| AI | OpenAI SDK | ^4.56.0 | Calls `gpt-4o-mini` to write flashcards | `app/api/generate/route.ts` |
| Payments | Stripe | ^16.8.0 | Creates subscription checkout sessions | `app/api/checkout/route.ts` |
| Markdown | marked | ^14.0.0 | Turns card text into HTML | `components/Flashcard.tsx` |
| Hosting | Not configured | – | No `vercel.json`, Dockerfile or CI in the repo | – |
| Testing | None | – | No test files or test runner | – |

## 4. Project Map

> 💡 **In plain English:** in Next.js, the folder structure inside `app/` *is* the website's map: each folder with a `page.tsx` becomes a URL, and each folder under `app/api/` with a `route.ts` becomes a URL that code (not people) calls.

```text
studybuddy-ai/
├── app/                      # every page and API route
│   ├── layout.tsx            # wraps every page (html/body, global CSS)
│   ├── page.tsx              # /  landing page
│   ├── login/page.tsx        # /login  sign in + sign up form
│   ├── dashboard/page.tsx    # /dashboard  list of decks + generate form
│   ├── decks/[id]/page.tsx   # /decks/<id>  study one deck
│   ├── pricing/page.tsx      # /pricing  Free vs Pro + upgrade button
│   └── api/
│       ├── generate/route.ts         # POST: notes → OpenAI → save deck
│       ├── checkout/route.ts         # POST: start Stripe checkout
│       └── webhooks/stripe/route.ts  # POST: Stripe says "paid" → plan = pro
├── components/               # reusable UI pieces
├── lib/supabase/             # three ways of talking to Supabase
│   ├── client.ts             # browser, public anon key
│   ├── server.ts             # server pages, reads the login cookie
│   └── admin.ts              # full access, service-role key (server only!)
├── supabase/migrations/      # database tables and security rules
├── middleware.ts             # bounces signed-out users away from private pages
└── next.config.js            # build settings
```

**Where do I change…?**

| I want to… | Look in | Notes |
|---|---|---|
| Change the homepage headline | `app/page.tsx` | Plain text inside the `<h1>` |
| Change prices shown | `app/pricing/page.tsx` | The real price lives in Stripe (`NEXT_PUBLIC_STRIPE_PRICE_ID`) |
| Change how many cards are generated | `app/api/generate/route.ts` | The "10 flashcards" text in the system prompt |
| Change the AI model | `app/api/generate/route.ts` | `model: "gpt-4o-mini"` |
| Change what a card looks like | `components/Flashcard.tsx` | |
| Change a deck tile on the dashboard | `components/DeckCard.tsx` | |
| Add a database column | `supabase/migrations/` | Add a new migration file, don't edit the old one |
| Change who can see which pages | `middleware.ts` | The `matcher` list at the bottom |

## 5. High-Level Design (HLD)

### 5.1 Architecture overview

> 💡 **In plain English:** some code runs in the student's browser, some runs on your server, and the data lives at Supabase. The golden rule is that secret keys may only be used on the server; one browser component currently tries to break that rule (see 11).

```mermaid
flowchart TB
  subgraph browser["Browser"]
    pages("Pages: /, /login, /pricing")
    clientComps("Client components: GenerateForm, Flashcard, AdminStats")
    browserClient["lib/supabase/client.ts (anon key)"]
  end
  subgraph server["Next.js server (Node)"]
    mw["middleware.ts (guards /dashboard, /decks)"]
    rsc["Server pages: /dashboard, /decks/[id]"]
    apiGen["POST /api/generate"]
    apiCheckout["POST /api/checkout"]
    apiHook["POST /api/webhooks/stripe"]
    adminClient["lib/supabase/admin.ts (service-role key)"]
  end
  subgraph supabase["Supabase"]
    auth["Auth (email + password)"]
    db[("Postgres: profiles, decks, cards")]
  end
  openai{{"OpenAI"}}
  stripe{{"Stripe"}}
  pages --> browserClient --> auth
  mw --> rsc --> db
  clientComps -->|"fetch"| apiGen
  pages -->|"fetch"| apiCheckout
  apiGen --> openai
  apiGen --> adminClient
  apiHook --> adminClient
  adminClient --> db
  apiCheckout --> stripe
  stripe --> apiHook
  clientComps -.->|"AdminStats imports admin client"| adminClient
```
*Figure 2. Architecture: what runs where and how the pieces talk.*

The browser pages talk to Supabase Auth directly for sign-in (`lib/supabase/client.ts`). Private pages (`/dashboard`, `/decks/[id]`) are rendered on the server after `middleware.ts` confirms a session, and read the database as the signed-in user, so Row Level Security applies. The three API routes run on the server; two of them use the **admin client** (`lib/supabase/admin.ts`), which ignores Row Level Security.

### 5.2 Major components

| Component | Responsibility | Key files |
|---|---|---|
| Auth guard | Redirects signed-out visitors from private pages to `/login` | `middleware.ts` |
| Login/sign-up | Email + password forms using Supabase Auth | `app/login/page.tsx` |
| Dashboard | Shows plan, decks, the generate form, admin stats | `app/dashboard/page.tsx` |
| Deck generator | Sends notes to OpenAI, saves deck and cards | `components/GenerateForm.tsx`, `app/api/generate/route.ts` |
| Study view | Shows a deck's cards, flip on click | `app/decks/[id]/page.tsx`, `components/Flashcard.tsx` |
| Billing | Starts Stripe checkout, upgrades plan on webhook | `app/pricing/page.tsx`, `app/api/checkout/route.ts`, `app/api/webhooks/stripe/route.ts` |
| Data access | Browser, server and admin Supabase clients | `lib/supabase/client.ts`, `lib/supabase/server.ts`, `lib/supabase/admin.ts` |

### 5.3 Data flow

Notes typed by the student travel as JSON to `/api/generate`, are forwarded to OpenAI, and the returned cards are stored in `decks` and `cards`. Reading happens on the server pages through `lib/supabase/server.ts`, which carries the student's login cookie so the database only returns their own rows (for tables that have Row Level Security). Nothing is cached beyond what Next.js does by default.

### 5.4 External services

| Service | Purpose | Called from | Env vars | If it's down… |
|---|---|---|---|---|
| Supabase | Login + database | `lib/supabase/*.ts`, `middleware.ts` | `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Nobody can sign in or see decks |
| OpenAI | Writes flashcards | `app/api/generate/route.ts` | `OPENAI_API_KEY` | Generating fails; the form stays on "Generating…" (no error handling) |
| Stripe | Pro subscription | `app/api/checkout/route.ts`, `app/api/webhooks/stripe/route.ts` | `STRIPE_SECRET_KEY`, `NEXT_PUBLIC_STRIPE_PRICE_ID` | Upgrades fail; existing users unaffected |

### 5.5 Authentication & authorization

- **Sign-in:** `supabase.auth.signInWithPassword` / `signUp` in `app/login/page.tsx`. The session is kept in cookies by `@supabase/ssr`.
- **Page protection:** `middleware.ts` calls `supabase.auth.getUser()` and redirects to `/login` for `/dashboard/*` and `/decks/*` only.
- **API protection:** only `/api/checkout` checks the session. `/api/generate` checks nothing and trusts the `userId` sent by the browser. The webhook has no Stripe signature check.
- **Database rules (RLS):** `profiles` and `decks` allow users to **select** only their own rows. `cards` has **no RLS** at all. There are no insert/update policies, which is why the app writes through the admin client.
- **Roles:** `profiles.is_admin` shows the `AdminStats` panel. It is only a display switch, not a security check.

### 5.6 Deployment & environments

> ⚠️ **Unverified:** the repo contains no hosting config. Next.js apps like this are usually deployed to Vercel; confirm where yours runs.

```mermaid
flowchart LR
  dev(["Developer"]) -->|"npm run dev"| local("localhost:3000")
  dev -->|"npm run build, npm start"| host["Node host (not configured in repo)"]
  host --> supa[("Supabase project")]
  host --> openai{{"OpenAI API"}}
  host --> stripe{{"Stripe"}}
  stripe -->|"Webhook to /api/webhooks/stripe"| host
```
*Figure 8. Deployment as far as the repo shows it.*

### 5.7 Design decisions & patterns

- **Server pages for reading, API routes for writing.** A reasonable split, but writes skip the database's own security by using the admin client.
- **Supabase trigger creates profiles** (`handle_new_user` in `supabase/migrations/0001_init.sql`), so every new user automatically gets a `free` profile. Good pattern.
- **AI output stored as-is.** Cards are saved exactly as OpenAI returns them; there's no check that the shape is right.

## 6. Low-Level Design (LLD)

### 6.1 Component map

```mermaid
flowchart LR
  layout["app/layout.tsx"] --> home["app/page.tsx"]
  layout --> login["app/login/page.tsx"]
  layout --> pricing["app/pricing/page.tsx"]
  layout --> dash["app/dashboard/page.tsx"]
  layout --> deck["app/decks/[id]/page.tsx"]
  dash --> deckCard["components/DeckCard.tsx"]
  dash --> genForm["components/GenerateForm.tsx"]
  dash --> adminStats["components/AdminStats.tsx"]
  deck --> flash["components/Flashcard.tsx"]
  login --> sbClient["lib/supabase/client.ts"]
  genForm --> sbClient
  dash --> sbServer["lib/supabase/server.ts"]
  deck --> sbServer
  adminStats --> sbAdmin["lib/supabase/admin.ts"]
  apiGen["app/api/generate/route.ts"] --> sbAdmin
  apiHook["app/api/webhooks/stripe/route.ts"] --> sbAdmin
  apiCheckout["app/api/checkout/route.ts"] --> sbServer
  genForm -.->|"fetch"| apiGen
  pricing -.->|"fetch"| apiCheckout
```
*Figure 3. Which file uses which.*

### 6.2 Modules

#### Supabase clients (`lib/supabase/`)
- **Purpose:** three pre-configured connections to Supabase for three situations.
- **Files:** `lib/supabase/client.ts`, `lib/supabase/server.ts`, `lib/supabase/admin.ts`
- **Key exports:** `supabase` (browser, anon key) · `getServerSupabase()` (server, reads cookies, setAll is a no-op) · `supabaseAdmin` (service-role key, bypasses RLS)
- **Used by:** every page and API route
- **Gotchas:** `admin.ts` must never be imported by a `"use client"` file, yet `components/AdminStats.tsx` does exactly that (see 11, finding 4).

#### Deck generation
- **Purpose:** turn notes into a saved deck.
- **Files:** `components/GenerateForm.tsx`, `app/api/generate/route.ts`
- **Flow:** form reads the user id from Supabase, POSTs `{ notes, title, userId }`; route calls OpenAI in JSON mode, inserts a deck and its cards with the admin client, returns `{ deckId }`.
- **Gotchas:** no length limit on notes (cost), no error handling (spinner never stops on failure), free-plan "3 decks per month" limit is only text: it is not enforced anywhere.

#### Billing
- **Purpose:** sell the Pro plan.
- **Files:** `app/pricing/page.tsx`, `app/api/checkout/route.ts`, `app/api/webhooks/stripe/route.ts`
- **Gotchas:** no handling of cancellations or failed payments; once `pro`, always `pro` (see Figure 9).

```mermaid
stateDiagram-v2
  [*] --> free: signup trigger creates profile
  free --> pro: Stripe webhook checkout.session.completed
  pro --> pro: no downgrade logic in code
```
*Figure 9. Plan states as implemented.*

### 6.3 Pages & routes

| URL | File | What the user sees | Login? | Data from |
|---|---|---|---|---|
| `/` | `app/page.tsx` | Headline, Get started and Pricing buttons | No | – |
| `/login` | `app/login/page.tsx` | Email/password form, switch sign in/up | No | Supabase Auth |
| `/pricing` | `app/pricing/page.tsx` | Free vs Pro, Upgrade button | No (checkout needs login) | – |
| `/dashboard` | `app/dashboard/page.tsx` | Plan, generate form, deck grid, admin panel | Yes (middleware) | `profiles`, `decks` |
| `/decks/[id]` | `app/decks/[id]/page.tsx` | Deck title and flip cards | Yes (middleware) | `decks`, `cards` |

### 6.4 API reference

#### `POST /api/generate`
**File:** `app/api/generate/route.ts` · **Auth:** none ⚠️ · **Touches:** OpenAI, `decks`, `cards` (admin client)
**Request:** `{ notes: string, title: string, userId: string }`
**Response 200:** `{ deckId: string }` · **Errors:** unhandled; any failure returns a 500
**Side effects:** spends OpenAI credits; inserts rows owned by whatever `userId` was sent

#### `POST /api/checkout`
**File:** `app/api/checkout/route.ts` · **Auth:** Supabase session required · **Touches:** Stripe
**Request:** no body · **Response 200:** `{ url: string }` · **Errors:** 401 `{ error: "Not signed in" }`

#### `POST /api/webhooks/stripe`
**File:** `app/api/webhooks/stripe/route.ts` · **Auth:** none (should be a Stripe signature) ⚠️ · **Touches:** `profiles`
**Request:** Stripe event JSON · **Response 200:** `{ received: true }`
**Side effects:** on `checkout.session.completed`, sets `profiles.plan = 'pro'` for `client_reference_id`

### 6.5 Data model

```mermaid
erDiagram
  AUTH_USERS ||--|| PROFILES : "has one"
  PROFILES ||--o{ DECKS : owns
  DECKS ||--o{ CARDS : contains
  PROFILES {
    uuid id PK
    string plan "free or pro"
    boolean is_admin
    timestamp created_at
  }
  DECKS {
    uuid id PK
    uuid user_id FK
    string title
    timestamp created_at
  }
  CARDS {
    uuid id PK
    uuid deck_id FK
    string front
    string back
  }
```
*Figure 7. Tables and how they connect.*

#### `profiles`
| Field | Type | Required | Description |
|---|---|---|---|
| `id` | uuid | yes | Same id as the Supabase Auth user |
| `plan` | text | yes | `free` (default) or `pro` |
| `is_admin` | boolean | yes | Shows the admin panel |
| `created_at` | timestamptz | no | When the profile was created |

RLS: on, select-own policy only.

#### `decks`
| Field | Type | Required | Description |
|---|---|---|---|
| `id` | uuid | yes | Deck id |
| `user_id` | uuid | no | Owner (`profiles.id`) |
| `title` | text | yes | Deck name |
| `created_at` | timestamptz | no | Creation time |

RLS: on, select-own policy only.

#### `cards`
| Field | Type | Required | Description |
|---|---|---|---|
| `id` | uuid | yes | Card id |
| `deck_id` | uuid | no | Parent deck |
| `front` | text | yes | Question side |
| `back` | text | yes | Answer side |

RLS: **off** 🔴

### 6.6 State management

Almost everything is server-rendered. Client state is local `useState` only: form fields in `app/login/page.tsx` and `components/GenerateForm.tsx`, the flip state in `components/Flashcard.tsx`, and counters in `components/AdminStats.tsx`. No global store.

### 6.7 Error handling & logging

> ⚠️ **Watch out:** errors are mostly invisible. Login failures are ignored (empty `catch` and no message when `error` is set) in `app/login/page.tsx`. Generation failures leave the button stuck. No logging or monitoring is set up.

## 7. How It Works: Key Flows

```mermaid
flowchart TD
  landing("Landing page /") -->|"Get started free"| signedIn{"Signed in?"}
  landing -->|"Pricing"| pricing("Pricing /pricing")
  signedIn -->|"No"| login("Sign in or sign up /login")
  login --> dash("Your decks /dashboard")
  signedIn -->|"Yes"| dash
  dash -->|"Paste notes, Generate flashcards"| deck("Study a deck /decks/[id]")
  dash -->|"Click a deck"| deck
  deck -->|"Click card"| flip("Card flips to show answer")
  pricing -->|"Upgrade to Pro"| stripe{{"Stripe Checkout"}}
  stripe -->|"Paid"| dash
```
*Figure 4. What a student can do, screen by screen.*

```mermaid
sequenceDiagram
  autonumber
  actor U as Student
  participant B as Browser
  participant MW as middleware.ts
  participant P as app/dashboard/page.tsx
  participant DB as Supabase Postgres
  U->>B: Opens /dashboard
  B->>MW: GET /dashboard with session cookie
  MW->>DB: supabase.auth.getUser()
  alt no session
    MW-->>B: Redirect to /login
  else signed in
    MW->>P: Continue
    P->>DB: select profile and decks (RLS limits to own rows)
    DB-->>P: rows
    P-->>B: Rendered HTML
  end
```
*Figure 5. What happens when a private page is opened.*

### 7.1 Generate a deck

> 💡 The student pastes notes and presses a button; the app asks OpenAI to write ten question/answer pairs, saves them, and opens the new deck.

1. `components/GenerateForm.tsx` gets the current user from Supabase.
2. It POSTs the notes, title and user id to `/api/generate`.
3. `app/api/generate/route.ts` sends the notes to OpenAI with a JSON-only instruction.
4. It inserts a `decks` row, then all `cards`, with the admin client.
5. The browser navigates to the new deck.

```mermaid
sequenceDiagram
  autonumber
  actor U as Student
  participant F as GenerateForm.tsx
  participant API as POST /api/generate
  participant AI as OpenAI
  participant DB as Supabase via admin client
  U->>F: Types title, pastes notes, clicks Generate
  F->>F: supabase.auth.getUser() to read user id
  F->>API: JSON notes, title, userId
  API->>AI: chat.completions gpt-4o-mini, JSON mode
  AI-->>API: cards array
  API->>DB: insert deck with user_id from request body
  API->>DB: insert cards with deck_id
  API-->>F: deckId
  F-->>U: Navigates to /decks/deckId
```

**File chain:** `GenerateForm.tsx → app/api/generate/route.ts → OpenAI → lib/supabase/admin.ts → decks, cards`

### 7.2 Upgrade to Pro

> 💡 Stripe handles the card details. When the payment succeeds, Stripe phones the app back, and the app flips the student's plan to Pro.

1. `/pricing` calls `/api/checkout`, which checks the session and creates a Stripe Checkout session tagged with the user's id.
2. The student pays on Stripe's page.
3. Stripe sends `checkout.session.completed` to `/api/webhooks/stripe`.
4. The webhook sets `plan = 'pro'` on the profile.

```mermaid
sequenceDiagram
  autonumber
  actor U as Student
  participant P as app/pricing/page.tsx
  participant C as POST /api/checkout
  participant S as Stripe
  participant W as POST /api/webhooks/stripe
  participant DB as profiles table
  U->>P: Clicks Upgrade to Pro
  P->>C: fetch POST
  C->>C: Check session, 401 if not signed in
  C->>S: checkout.sessions.create with client_reference_id
  S-->>C: Checkout URL
  C-->>P: url
  P->>S: Redirect to Stripe Checkout
  U->>S: Pays
  S->>W: checkout.session.completed event
  W->>DB: update plan to pro for client_reference_id
  S-->>U: Redirect to /dashboard?upgraded=1
```

**File chain:** `app/pricing/page.tsx → app/api/checkout/route.ts → Stripe → app/api/webhooks/stripe/route.ts → profiles`

## 8. Configuration & Environment Variables

> 💡 **In plain English:** environment variables are the app's keyring: settings and secret keys kept outside the code. Only the names are listed here; never share the values.

| Variable | Required? | Public / Secret | Used in | What it's for | Where to get it |
|---|---|---|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Yes | Public | `lib/supabase/*.ts`, `middleware.ts` | Your Supabase project address | Supabase → Project Settings → API |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | Public | `lib/supabase/client.ts`, `lib/supabase/server.ts`, `middleware.ts` | Public key, limited by RLS | Supabase → Project Settings → API |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | **Secret** | `lib/supabase/admin.ts` | Master key, bypasses RLS | Supabase → Project Settings → API |
| `OPENAI_API_KEY` | Yes | **Secret** | `app/api/generate/route.ts` | Pays for card generation | platform.openai.com → API keys |
| `STRIPE_SECRET_KEY` | Yes | **Secret** | `app/api/checkout/route.ts` | Creates checkout sessions | Stripe → Developers → API keys |
| `NEXT_PUBLIC_STRIPE_PRICE_ID` | Yes | Public | `app/api/checkout/route.ts` | Which Stripe price is Pro | Stripe → Products |
| `NEXT_PUBLIC_SITE_URL` | Yes | Public | `app/api/checkout/route.ts` | Where Stripe sends users back | Your domain |

## 9. Running, Building & Deploying

**Prerequisites:** Node.js 18.17+ (required by Next.js 14) · a Supabase project · OpenAI and Stripe accounts.

**Local setup:**
```bash
npm install
cp .env.example .env.local      # then fill in the values
# apply supabase/migrations/0001_init.sql in the Supabase SQL editor (or `supabase db push`)
npm run dev                      # open http://localhost:3000
```

| Command | What it does |
|---|---|
| `npm run dev` | Starts the app locally with live reload |
| `npm run build` | Builds for production (type and lint errors are ignored) |
| `npm run start` | Runs the production build |
| `npm run lint` | Checks code style |

**Deployment today:** not defined in the repo (see 5.6).

**Common errors & fixes:**
- *Redirect loop to /login:* Supabase URL or anon key missing in `.env.local`.
- *"relation decks does not exist":* the migration wasn't applied.
- *Upgrade never activates:* the Stripe webhook isn't pointed at `/api/webhooks/stripe` (use `stripe listen` locally).

## 10. Change Cookbook

> ⚠️ **Watch out:** commit (or copy the folder) before changing anything, so you can always go back.

### 10.1 Change the number of cards per deck
**Files:** `app/api/generate/route.ts`
1. Change "10 flashcards" in the system message.

**Test it:** generate a deck and count the cards.

### 10.2 Add a field to decks (e.g. a subject)
**Files:** a new migration in `supabase/migrations/`, `app/api/generate/route.ts`, `components/GenerateForm.tsx`, `components/DeckCard.tsx`
1. Create a migration with `alter table public.decks add column subject text;` and apply it.
2. Add an input to `components/GenerateForm.tsx` and send `subject` in the request body.
3. Include `subject` in the insert in `app/api/generate/route.ts`.
4. Select and show it in `app/dashboard/page.tsx` and `components/DeckCard.tsx`.

**Test it:** generate a deck and check the subject appears on its tile.

### 10.3 Add a new page
**Files:** a new folder under `app/`
1. Create a folder such as `app/about/` containing a `page.tsx` that exports a component.
2. If it should be private, add its path to the `matcher` in `middleware.ts`.

**Test it:** open `/about`.

### 10.4 Change the Pro price
1. Create a new price in the Stripe dashboard.
2. Update `NEXT_PUBLIC_STRIPE_PRICE_ID` and the text in `app/pricing/page.tsx`.

**Test it:** use Stripe test mode and check the amount on the checkout page.

## 11. Health Report

> 💡 **In plain English:** the app works, but three problems would let strangers read or change your data, run up your OpenAI bill, or get Pro for free. Fix the top five before inviting real users.

**Overall: 🔴** · 3 critical · 2 high · 4 medium · 2 low

| # | Severity | Area | Issue | Location | Why it matters | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 🔴 Critical | Security | `cards` table has no Row Level Security | `supabase/migrations/0001_init.sql` | Anyone with the public anon key (it's in your frontend) can read, edit or delete every card of every user | `alter table public.cards enable row level security;` plus a policy joining to `decks.user_id = auth.uid()` |
| 2 | 🔴 Critical | Security | `/api/generate` has no auth check and trusts `userId` from the browser | `app/api/generate/route.ts:7-8` | Anyone can spend your OpenAI credits and create decks in someone else's account | Get the user with `getServerSupabase().auth.getUser()` inside the route; ignore `userId` from the body; add a rate limit |
| 3 | 🔴 Critical | Security | Stripe webhook doesn't verify signatures | `app/api/webhooks/stripe/route.ts:5` | Anyone can send a fake "payment completed" and get Pro for free | Verify with `stripe.webhooks.constructEvent(rawBody, sig, STRIPE_WEBHOOK_SECRET)` |
| 4 | 🟠 High | Security | Master-key (admin) client imported by a browser component | `components/AdminStats.tsx:3`, `lib/supabase/admin.ts` | Next.js won't send `SUPABASE_SERVICE_ROLE_KEY` to the browser, so the admin panel breaks today. The tempting "fix", renaming it to `NEXT_PUBLIC_…`, would publish the key that unlocks your whole database | Move the counts into the server page (`app/dashboard/page.tsx`) or an API route that checks `is_admin` |
| 5 | 🟠 High | Business logic | Free plan limit ("3 decks per month") isn't enforced | `components/GenerateForm.tsx:30`, `app/api/generate/route.ts` | Pro has no real advantage; unlimited AI cost per free user | Count the user's decks this month in `/api/generate` and reject over the limit |
| 6 | 🟡 Medium | Security | Card text rendered as raw HTML | `components/Flashcard.tsx:9` | AI output (influenced by pasted notes) could inject scripts | Sanitize with DOMPurify or render Markdown without raw HTML |
| 7 | 🟡 Medium | Reliability | Login errors are swallowed | `app/login/page.tsx:20` | Wrong password = nothing happens; users think the site is broken | Show `error.message` under the form |
| 8 | 🟡 Medium | Reliability | No error handling in generation | `components/GenerateForm.tsx`, `app/api/generate/route.ts` | Spinner stays forever when OpenAI or the DB fails | Wrap in try/catch, return 4xx/5xx JSON, show a message |
| 9 | 🟡 Medium | Maintainability | Type and lint errors ignored at build | `next.config.js:3-4` | Bugs ship silently | Remove the two `ignore…` flags and fix the errors |
| 10 | 🔵 Low | Testing | No automated tests | – | Changes can break things unnoticed | Start with a test for `/api/generate` |
| 11 | 🔵 Low | Maintainability | `lucide-react` installed but unused | `package.json` | Extra weight | Remove it or use it |

**Top 5 things to fix first**
1. Turn on RLS for `cards` (effort: 🟢 minutes)
2. Add an auth check to `/api/generate` and stop trusting `userId` (effort: 🟢 minutes)
3. Verify Stripe webhook signatures (effort: 🟡 hours)
4. Move the admin counts to the server (effort: 🟡 hours)
5. Enforce the free-plan limit (effort: 🟡 hours)

**What's good**
- Clear, small structure: each feature lives in one obvious place.
- Server pages read data as the signed-in user, so RLS protects `profiles` and `decks`.
- Profiles are created automatically by a database trigger.
- Checkout correctly checks the session before creating a Stripe session.

## 12. Glossary

| Term | Meaning |
|---|---|
| Anon key | Supabase's public key; safe in the browser only if RLS is on |
| API route | A URL your own server code answers, called by your pages rather than people |
| App Router | The Next.js system where folders under `app/` become URLs |
| Client component | A component that runs in the browser (marked `"use client"`) |
| Environment variable | A setting or secret stored outside the code |
| Middleware | Code that runs before a page loads, here used as a login check |
| Migration | A file that creates or changes database tables |
| RLS (Row Level Security) | Database rules deciding which rows each user can see or change |
| Server component | A component rendered on the server; its code never reaches the browser |
| Service-role key | Supabase's master key that ignores RLS; server only |
| Webhook | A message another service (Stripe) sends to your app when something happens |

## Appendix A: File Index

| File | Lines | What it does |
|---|---|---|
| `app/layout.tsx` | 11 | Root HTML wrapper |
| `app/page.tsx` | 14 | Landing page |
| `app/login/page.tsx` | 34 | Sign in / sign up |
| `app/dashboard/page.tsx` | 23 | Deck list, generate form, admin panel |
| `app/decks/[id]/page.tsx` | 17 | Study a deck |
| `app/pricing/page.tsx` | 19 | Pricing and upgrade |
| `app/api/generate/route.ts` | 24 | AI deck generation |
| `app/api/checkout/route.ts` | 20 | Stripe checkout |
| `app/api/webhooks/stripe/route.ts` | 13 | Upgrade on payment |
| `components/AdminStats.tsx` | 20 | Admin counters (uses admin client) |
| `components/DeckCard.tsx` | 10 | Deck tile |
| `components/Flashcard.tsx` | 13 | Flip card |
| `components/GenerateForm.tsx` | 33 | Notes → deck form |
| `lib/supabase/admin.ts` | 7 | Service-role client |
| `lib/supabase/client.ts` | 6 | Browser client |
| `lib/supabase/server.ts` | 11 | Server client |
| `middleware.ts` | 24 | Page auth guard |
| `supabase/migrations/0001_init.sql` | 34 | Tables, RLS, signup trigger |

## Appendix B: Unverified Assumptions

| # | Assumption | How to confirm |
|---|---|---|
| 1 | The app is deployed somewhere with these env vars set | Check your hosting dashboard (likely Vercel) |
| 2 | The live database matches `supabase/migrations/0001_init.sql` | Supabase → Table editor and Authentication → Policies |
| 3 | A Stripe webhook endpoint is configured | Stripe → Developers → Webhooks |
