# Mermaid diagram guide

Broken or unreadable diagrams are the most common failure. Follow the rules, copy the patterns, and **always render with `scripts/render_diagrams.py` before writing them into the guide.**

## Syntax rules (prevent 90% of render errors)

1. **Quote every label** that contains anything other than letters, digits and spaces: `api["POST /api/checkout"]`, `db[("Postgres (Supabase)")]`. When in doubt, quote.
2. **Node IDs**: letters/digits/underscore only, camelCase: `apiCheckout`, never `api/checkout` or `api-checkout`.
3. **Reserved words** can't be bare IDs: `end`, `graph`, `subgraph`, `style`, `class`, `click`, `default`. Use `endNode`, `styleSvc`.
4. **No** `;`, `#`, `{}` or unescaped `"` inside labels. Use `#quot;` for a quote, or rephrase. `<br/>` is fine for line breaks.
5. **Edge labels**: `A -->|"Sends JSON"| B`, quoted.
6. **Subgraph titles**: `subgraph fe["Frontend (browser)"]` … `end`.
7. **erDiagram**: entity names one word (`USER_PROFILE`), attribute lines `type name PK|FK|UK "comment"`; type must be one token (`string`, `int`, `uuid`, `timestamp`, `boolean`, `json`, `float`). No dots, no `[]`.
8. **sequenceDiagram**: participant aliases simple (`participant API as "Next.js API"` is not valid; use `participant API as Next.js API` with no quotes). Avoid `;` and `#` in messages. Use `autonumber` for step numbers.
9. **stateDiagram-v2**: state names one word; use `state "Long name" as longName` for descriptive labels.
10. **Size**: ≤ ~25 nodes per diagram, ≤ ~12 participants per sequence. Split instead of cramming.
11. Direction: `LR` for context/deployment (wide), `TB`/`TD` for architecture/flows (tall pages print better).

## Shapes vocabulary (be consistent across all diagrams)

| Thing | Shape | Example |
|---|---|---|
| Person/user | stadium | `user(["Customer"])` |
| Your app's UI | rounded box | `web("Next.js web app")` |
| Server code / API | box | `api["API routes"]` |
| Database | cylinder | `db[("Postgres")]` |
| External service | hexagon / subroutine | `stripe{{"Stripe"}}` |
| Queue / job | parallelogram | `cron[/"Nightly cron"/]` |
| Decision | diamond | `auth{"Signed in?"}` |

Optional colour classes (keep subtle; PDFs print):
```
classDef ext fill:#fff4e6,stroke:#d9480f,color:#222
classDef store fill:#e7f5ff,stroke:#1864ab,color:#222
classDef app fill:#ebfbee,stroke:#2b8a3e,color:#222
class stripe,resend ext
class db store
```

## Diagram catalogue with patterns

### 1. System context (`flowchart LR`)
The app as one box, people on the left, external services on the right.
```mermaid
flowchart LR
  user(["Freelancer"]) -->|"Uses in browser"| app("InvoiceFlow web app")
  client(["Client"]) -->|"Opens invoice link, pays"| app
  app -->|"Stores data, auth"| supa[("Supabase")]
  app -->|"Card payments"| stripe{{"Stripe"}}
  app -->|"Sends emails"| resend{{"Resend"}}
  stripe -->|"Webhook: payment succeeded"| app
```

### 2. Architecture / containers (`flowchart TB` + subgraphs)
```mermaid
flowchart TB
  subgraph browser["Browser"]
    ui("React pages and components")
  end
  subgraph vercel["Vercel"]
    rsc["Server components"]
    api["API routes /api/*"]
    mw["middleware.ts auth guard"]
  end
  subgraph supabase["Supabase"]
    auth["Auth"]
    db[("Postgres + RLS")]
    storage[("Storage bucket: logos")]
  end
  stripe{{"Stripe"}}
  ui --> mw --> rsc
  ui -->|"fetch JSON"| api
  rsc --> db
  api --> db
  api -->|"create checkout"| stripe
  stripe -->|"webhook"| api
  ui -->|"sign in"| auth
  ui -->|"upload logo"| storage
```

### 3. Component map (`flowchart TB`)
Real folders/modules and who imports whom. Group by feature.

### 4. User flow (`flowchart TD`)
Screens as rounded boxes, decisions as diamonds, real page names and URLs.
```mermaid
flowchart TD
  landing("Landing /") --> signedIn{"Signed in?"}
  signedIn -->|"No"| login("Login /login")
  login --> dash
  signedIn -->|"Yes"| dash("Dashboard /dashboard")
  dash --> newInv("New invoice /invoices/new")
  newInv --> preview("Preview and send")
  preview --> dash
```

### 5 & 6. Request lifecycle / key journeys (`sequenceDiagram`)
```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant UI as InvoiceForm.tsx
  participant API as POST /api/invoices
  participant DB as Supabase invoices
  participant M as Resend
  U->>UI: Fills form, clicks Send
  UI->>API: fetch with JSON body
  API->>API: Validate with zod, check session
  API->>DB: insert invoice row
  DB-->>API: new invoice id
  API->>M: send email with pay link
  API-->>UI: 200 id and status
  UI-->>U: Toast Invoice sent
```
Include the failure branch for important flows with `alt` / `else` / `end`.

### 7. Data model (`erDiagram`)
```mermaid
erDiagram
  USERS ||--o{ INVOICES : creates
  CLIENTS ||--o{ INVOICES : receives
  INVOICES ||--|{ INVOICE_ITEMS : contains
  USERS {
    uuid id PK
    string email UK
    timestamp created_at
  }
  INVOICES {
    uuid id PK
    uuid user_id FK
    uuid client_id FK
    string status "draft, sent, paid"
    int total_cents
  }
```
Cardinality: `||--||` one-one, `||--o{` one-to-zero-or-many, `||--|{` one-to-one-or-many, `}o--o{` many-many.

### 8. Deployment (`flowchart LR`)
Developer → git → CI → hosting → runtime services, with environments.
```mermaid
flowchart LR
  dev(["Developer"]) -->|"git push"| gh["GitHub repo"]
  gh -->|"auto deploy"| vercel["Vercel build"]
  vercel --> prod("Production app.example.com")
  vercel --> preview("Preview deploys per PR")
  prod --> supa[("Supabase project")]
  prod --> stripe{{"Stripe live mode"}}
```

### 9. State machine (`stateDiagram-v2`)
```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> sent: user clicks Send
  sent --> paid: Stripe webhook
  sent --> overdue: due date passes
  overdue --> paid: Stripe webhook
  paid --> [*]
```

## Writing diagrams into the guide

````markdown
```mermaid
<contents of docs/diagrams/02-architecture.mmd>
```
*Figure 2. Architecture: what runs where and how the pieces talk.*
````

`build_pdf.py` renders these blocks to images for the PDF automatically.
