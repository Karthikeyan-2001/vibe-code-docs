# PROJECT_GUIDE.md: section spec

This is the authoritative structure. Keep the numbering (`verify_docs.py` checks for the headings marked **[required]**). Each section lists what goes in it and the "done" bar.

Depth key: **Q** = included in `quick`, **S** = `standard`, **D** = extra detail in `deep`.

---

## Front matter **[required] Q**

```markdown
# <App Name>: Project Guide

> Generated <YYYY-MM-DD> by vibe-code-docs · Stack: <Next.js 14 · Supabase · Stripe · Vercel> · Source: `<repo or folder>` · Commit: `<short sha if git>`
```

Then a Table of Contents (plain Markdown list of links to each `##`). The PDF builder generates its own clickable TOC; keep the Markdown one for GitHub.

---

## 1. TL;DR **[required] Q**

> 💡 Read this if you read nothing else.

- **What it is**: 2–3 sentences a non-developer understands. Name the users and the core job ("Freelancers create invoices, send them to clients by email, and get paid by card through Stripe.").
- **What users can do**: 3–7 bullets of main features.
- **How it's built**: one line (framework, database, auth, hosting).
- **Health**: 🟢 / 🟡 / 🔴 plus one sentence why, and the count of findings by severity.
- **Coverage**: what was and wasn't analysed (only if anything was skipped).

Done when: a non-technical person could describe the app correctly after reading it.

## 2. The Big Picture **[required] Q**

- `> 💡 **In plain English:**` an accurate analogy for the whole system (restaurant: the menu/dining room is the frontend, the kitchen is the API, the pantry is the database, the payment terminal is Stripe).
- **System context diagram** (diagram #1).
- "A day in the life": a short numbered narrative of what happens when a typical user uses the app, start to finish, mentioning which part does what.

## 3. Tech Stack **[required] Q**

Table:

| Layer | Technology | Version | What it does here (plain English) | Configured in |
|---|---|---|---|---|

Layers to cover where present: Frontend framework, UI/styling, State/data fetching, Backend/API, Database, ORM/query layer, Auth, File storage, Payments, Email, AI/LLM, Analytics/monitoring, Hosting, CI/CD, Testing. Versions come from manifests, not memory.

## 4. Project Map **[required] S**

- Annotated folder tree, 2–3 levels deep, noise excluded, every folder with a `# purpose` comment. Use a ```text block.
- **"Where do I change…?"** table: `I want to… | Look in | Notes` with 6–12 rows (change the homepage text, the logo, colours, prices, emails, add a page, add a DB column…).

## 5. High-Level Design (HLD) **[required] Q (5.1 only) / S**

- **5.1 Architecture overview**: plain-English box + **architecture diagram** (#2). Describe each container (browser app, server/API, database, auth, storage, third parties) and how they communicate (HTTP/REST, server actions, websockets, SDK calls).
- **5.2 Major components & responsibilities**: table `Component | Responsibility | Key files`.
- **5.3 Data flow**: how data enters, is validated, stored, read back and displayed. Where it's cached.
- **5.4 External services**: table `Service | Purpose | Called from (file) | Env vars | What breaks if it's down`.
- **5.5 Auth & authorization**: who can do what. How sign-in works, where the session lives (cookie/localStorage/JWT), which routes/endpoints are protected and how (middleware, per-handler checks, RLS). Roles/permissions table if any.
- **5.6 Deployment & environments**: **deployment diagram** (#8). Where each piece runs, how code gets there (git push → Vercel build, GitHub Action…), environments (dev/preview/prod), domains if visible in config.
- **5.7 Design decisions & patterns**: the patterns actually in use (server components vs client, REST vs server actions, optimistic UI, etc.), why they're reasonable or not, and their trade-offs.

## 6. Low-Level Design (LLD) **[required] S / D**

- **6.1 Component map**: diagram #3.
- **6.2 Modules**: for each meaningful module/folder/feature:
  - **Purpose** (plain English, 1–2 sentences)
  - **Files**: list
  - **Key functions/components**: `name(params) → returns`: what it does (only the important ones; `deep` = all exported)
  - **Inputs / outputs**, **Depends on**, **Used by**
  - **Gotchas**: surprising behaviour, hidden coupling, things easy to break
- **6.3 Pages & routes**: table `URL | File | What the user sees | Login? | Data loaded from`.
- **6.4 API reference**: per endpoint/server action:
  ```markdown
  #### `POST /api/invoices`
  **File:** `app/api/invoices/route.ts` · **Auth:** required (session cookie) · **Touches:** `invoices` table, Resend
  **Request:** `{ clientId: string, items: Item[], dueDate: string }`
  **Response 200:** `{ id: string, status: "draft" }` · **Errors:** 400 invalid body, 401 not signed in
  **Side effects:** sends email to client
  ```
  Shapes come from the code (zod schemas, TS types, how `req.body` is used). Unknown → ⚠️ Unverified. `deep`: add an example `curl`.
- **6.5 Data model**: ERD (#7) + per table: `Field | Type | Required | Description`, plus relations, indexes and RLS/security rules if visible.
- **6.6 State management**: what state lives where (server, URL, global store, component, cache) and why.
- **6.7 Error handling & logging**: what happens on failure for the user and in logs. Say plainly if errors are swallowed.

## 7. How It Works: Key Flows **[required] Q (user flow only) / S**

- **User flow diagram** (#4).
- **Request lifecycle** sequence (#5).
- For each key journey (3–6):
  1. `### 7.x <Journey name>`
  2. `> 💡` one-paragraph plain-English story
  3. numbered technical steps
  4. sequence diagram (#6)
  5. file chain in a code span: `LoginForm.tsx → lib/auth.ts → POST /api/session → users table`

## 8. Configuration & Environment Variables **[required] S**

| Variable | Required? | Public / Secret | Used in | What it's for | Where to get it |
|---|---|---|---|---|---|

Names only. Mark client-exposed prefixes as **Public** and warn if a secret-looking name has a public prefix (e.g. `NEXT_PUBLIC_STRIPE_SECRET_KEY` is 🔴).

## 9. Running, Building & Deploying **[required] S**

- Prerequisites (runtime versions from `engines`/`.nvmrc`/`.python-version`, accounts needed).
- Copy-pasteable local setup steps (clone → install → env → DB setup/migrations → dev).
- Scripts table `Command | What it does`.
- How deployment happens today.
- Common errors & fixes (inferred: missing env var, DB not migrated, wrong Node version).

## 10. Change Cookbook **[required] S**

5–10 recipes tailored to *this* app: "Add a new page", "Add a field to <real table>", "Change the brand colours", "Add an API endpoint", "Change pricing", "Edit the welcome email". Each: files to touch (real paths), ordered steps, how to test. Include a reminder to commit before changing anything.

## 11. Health Report **[required] Q (top 5 only) / S**

- Overall rating + summary counts.
- Findings table: `# | Severity | Area | Issue | Location | Why it matters (plain English) | Suggested fix`.
- **Top 5 things to fix first**: ordered, with effort estimate (🟢 minutes / 🟡 hours / 🔴 days).
- **What's good**: 3–5 genuine strengths (balanced, motivating).

## 12. Glossary **[required] S**

Every technical term used in the guide, one plain sentence each, alphabetical.

## Appendix A: File Index **[required] S**

`File | Lines | What it does`, every source file (or core files + "and N others in X" for huge repos).

## Appendix B: Unverified Assumptions **[required] Q**

Every ⚠️ item, collected, with what would confirm it ("Check the `profiles` table RLS policy in the Supabase dashboard"). If none: "None. Everything above was confirmed in the code."
