#!/usr/bin/env python3
"""
scan_repo.py: fast, read-only reconnaissance of a codebase for vibe-code-docs.

Produces <out>/scan.json and <out>/scan.md with:
  inventory & line counts, detected stack, entry points, candidate pages/routes,
  API endpoints, env-var NAMES (never values) and where they're used, schema files,
  deployment config, tests, and automated risk hints (secrets are redacted).

Usage:
  python3 scan_repo.py [PROJECT_DIR] [--out DIR] [--max-files N]

Standard library only. Never modifies the project.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import USUALLY_PUBLIC, find_secrets  # noqa: E402

IGNORE_DIRS = {
    "node_modules", ".git", ".next", ".nuxt", ".svelte-kit", ".output", ".vercel", ".netlify",
    "dist", "build", "out", "coverage", ".turbo", ".cache", ".parcel-cache", ".expo", ".idea",
    ".vscode", "__pycache__", ".venv", "venv", "env", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "target", "vendor", "Pods", ".gradle", ".dart_tool", "bower_components", ".angular",
    ".docusaurus", "storybook-static", ".wrangler", "docs",  # docs/ = our output; scanned separately if needed
}
IGNORE_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock", "poetry.lock",
                "Pipfile.lock", "Cargo.lock", "composer.lock", "Gemfile.lock", ".DS_Store"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".bmp", ".avif", ".mp4", ".webm", ".mov",
              ".mp3", ".wav", ".ogg", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".pdf", ".zip", ".gz", ".tar",
              ".jar", ".exe", ".dll", ".so", ".dylib", ".bin", ".wasm", ".lockb", ".map", ".psd", ".sketch", ".fig"}
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".rb", ".php",
            ".go", ".rs", ".java", ".kt", ".swift", ".dart", ".cs", ".sql", ".prisma", ".graphql", ".gql"}
CLIENT_HINT_DIRS = ("components", "hooks", "pages", "app", "src", "views", "screens", "public")

LANG = {".ts": "TypeScript", ".tsx": "TypeScript (React)", ".js": "JavaScript", ".jsx": "JavaScript (React)",
        ".mjs": "JavaScript", ".cjs": "JavaScript", ".vue": "Vue", ".svelte": "Svelte", ".astro": "Astro",
        ".py": "Python", ".rb": "Ruby", ".php": "PHP", ".go": "Go", ".rs": "Rust", ".java": "Java",
        ".kt": "Kotlin", ".swift": "Swift", ".dart": "Dart", ".cs": "C#", ".sql": "SQL", ".prisma": "Prisma",
        ".css": "CSS", ".scss": "SCSS", ".html": "HTML", ".md": "Markdown", ".json": "JSON",
        ".yml": "YAML", ".yaml": "YAML", ".toml": "TOML", ".graphql": "GraphQL"}

# dependency name (or prefix ending with /) -> (category, label)
DEP_SIGNATURES = {
    "next": ("framework", "Next.js"), "react": ("ui", "React"), "vue": ("ui", "Vue"), "nuxt": ("framework", "Nuxt"),
    "svelte": ("ui", "Svelte"), "@sveltejs/kit": ("framework", "SvelteKit"), "astro": ("framework", "Astro"),
    "@remix-run/react": ("framework", "Remix"), "@angular/core": ("framework", "Angular"), "solid-js": ("ui", "SolidJS"),
    "vite": ("build", "Vite"), "expo": ("framework", "Expo (React Native)"), "react-native": ("framework", "React Native"),
    "electron": ("framework", "Electron"), "react-router-dom": ("routing", "React Router"), "react-router": ("routing", "React Router"),
    "@tanstack/react-router": ("routing", "TanStack Router"), "wouter": ("routing", "wouter"),
    "express": ("backend", "Express"), "fastify": ("backend", "Fastify"), "hono": ("backend", "Hono"), "koa": ("backend", "Koa"),
    "@nestjs/core": ("backend", "NestJS"), "@trpc/server": ("backend", "tRPC"), "graphql": ("backend", "GraphQL"),
    "@apollo/server": ("backend", "Apollo Server"), "convex": ("backend", "Convex"),
    "@supabase/supabase-js": ("database", "Supabase"), "@supabase/ssr": ("database", "Supabase (SSR)"),
    "firebase": ("database", "Firebase"), "firebase-admin": ("database", "Firebase Admin"),
    "@prisma/client": ("orm", "Prisma"), "prisma": ("orm", "Prisma"), "drizzle-orm": ("orm", "Drizzle"),
    "mongoose": ("orm", "Mongoose (MongoDB)"), "mongodb": ("database", "MongoDB"), "pg": ("database", "PostgreSQL (pg)"),
    "mysql2": ("database", "MySQL"), "better-sqlite3": ("database", "SQLite"), "@libsql/client": ("database", "Turso/libSQL"),
    "@neondatabase/serverless": ("database", "Neon Postgres"), "@planetscale/database": ("database", "PlanetScale"),
    "typeorm": ("orm", "TypeORM"), "sequelize": ("orm", "Sequelize"), "kysely": ("orm", "Kysely"), "knex": ("orm", "Knex"),
    "@upstash/redis": ("database", "Upstash Redis"), "ioredis": ("database", "Redis"),
    "next-auth": ("auth", "Auth.js (NextAuth)"), "@auth/core": ("auth", "Auth.js"), "@clerk/nextjs": ("auth", "Clerk"),
    "@clerk/clerk-react": ("auth", "Clerk"), "@kinde-oss/kinde-auth-nextjs": ("auth", "Kinde"), "lucia": ("auth", "Lucia"),
    "better-auth": ("auth", "Better Auth"), "@auth0/nextjs-auth0": ("auth", "Auth0"), "jsonwebtoken": ("auth", "JWT (jsonwebtoken)"),
    "bcrypt": ("auth", "bcrypt"), "bcryptjs": ("auth", "bcryptjs"), "passport": ("auth", "Passport"),
    "stripe": ("payments", "Stripe"), "@stripe/stripe-js": ("payments", "Stripe.js"), "@lemonsqueezy/lemonsqueezy.js": ("payments", "Lemon Squeezy"),
    "@paddle/paddle-js": ("payments", "Paddle"), "resend": ("email", "Resend"), "@sendgrid/mail": ("email", "SendGrid"),
    "nodemailer": ("email", "Nodemailer"), "postmark": ("email", "Postmark"), "@react-email/components": ("email", "React Email"),
    "openai": ("ai", "OpenAI"), "@anthropic-ai/sdk": ("ai", "Anthropic"), "@google/generative-ai": ("ai", "Google Gemini"),
    "@google/genai": ("ai", "Google Gen AI"), "ai": ("ai", "Vercel AI SDK"), "langchain": ("ai", "LangChain"),
    "@langchain/core": ("ai", "LangChain"), "replicate": ("ai", "Replicate"), "groq-sdk": ("ai", "Groq"),
    "@pinecone-database/pinecone": ("ai", "Pinecone"),
    "@aws-sdk/client-s3": ("storage", "AWS S3"), "uploadthing": ("storage", "UploadThing"), "cloudinary": ("storage", "Cloudinary"),
    "@vercel/blob": ("storage", "Vercel Blob"),
    "posthog-js": ("analytics", "PostHog"), "@vercel/analytics": ("analytics", "Vercel Analytics"), "mixpanel-browser": ("analytics", "Mixpanel"),
    "@sentry/nextjs": ("monitoring", "Sentry"), "@sentry/react": ("monitoring", "Sentry"), "@sentry/node": ("monitoring", "Sentry"),
    "zustand": ("state", "Zustand"), "jotai": ("state", "Jotai"), "@reduxjs/toolkit": ("state", "Redux Toolkit"), "redux": ("state", "Redux"),
    "@tanstack/react-query": ("state", "TanStack Query"), "swr": ("state", "SWR"), "recoil": ("state", "Recoil"), "mobx": ("state", "MobX"),
    "tailwindcss": ("styling", "Tailwind CSS"), "@radix-ui/": ("styling", "Radix UI (shadcn/ui)"), "styled-components": ("styling", "styled-components"),
    "@mui/material": ("styling", "Material UI"), "@chakra-ui/react": ("styling", "Chakra UI"), "@mantine/core": ("styling", "Mantine"),
    "framer-motion": ("styling", "Framer Motion"), "lucide-react": ("styling", "Lucide icons"),
    "zod": ("validation", "Zod"), "yup": ("validation", "Yup"), "react-hook-form": ("forms", "React Hook Form"),
    "socket.io": ("realtime", "Socket.IO"), "pusher": ("realtime", "Pusher"), "@liveblocks/client": ("realtime", "Liveblocks"),
    "jest": ("testing", "Jest"), "vitest": ("testing", "Vitest"), "@playwright/test": ("testing", "Playwright"),
    "cypress": ("testing", "Cypress"), "@testing-library/react": ("testing", "Testing Library"),
    "typescript": ("language", "TypeScript"), "eslint": ("tooling", "ESLint"), "prettier": ("tooling", "Prettier"),
}
PY_SIGNATURES = {
    "fastapi": ("backend", "FastAPI"), "flask": ("backend", "Flask"), "django": ("backend", "Django"),
    "djangorestframework": ("backend", "Django REST Framework"), "streamlit": ("framework", "Streamlit"),
    "gradio": ("framework", "Gradio"), "sqlalchemy": ("orm", "SQLAlchemy"), "sqlmodel": ("orm", "SQLModel"),
    "pydantic": ("validation", "Pydantic"), "openai": ("ai", "OpenAI"), "anthropic": ("ai", "Anthropic"),
    "langchain": ("ai", "LangChain"), "supabase": ("database", "Supabase"), "psycopg2": ("database", "PostgreSQL"),
    "psycopg": ("database", "PostgreSQL"), "pymongo": ("database", "MongoDB"), "stripe": ("payments", "Stripe"),
    "celery": ("background", "Celery"), "pytest": ("testing", "pytest"), "uvicorn": ("server", "Uvicorn"),
    "gunicorn": ("server", "Gunicorn"), "boto3": ("storage", "AWS (boto3)"), "redis": ("database", "Redis"),
}
CONFIG_SIGNALS = {
    "vercel.json": "Vercel", ".vercel": "Vercel", "netlify.toml": "Netlify", "Dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose", "docker-compose.yaml": "Docker Compose", "compose.yaml": "Docker Compose",
    "fly.toml": "Fly.io", "render.yaml": "Render", "railway.json": "Railway", "railway.toml": "Railway",
    "wrangler.toml": "Cloudflare Workers/Pages", "wrangler.jsonc": "Cloudflare Workers/Pages", "firebase.json": "Firebase Hosting",
    "app.yaml": "Google App Engine", "Procfile": "Heroku-style Procfile", ".replit": "Replit", "replit.nix": "Replit",
    "amplify.yml": "AWS Amplify", "serverless.yml": "Serverless Framework", "apprunner.yaml": "AWS App Runner",
}
VIBE_TOOL_SIGNALS = {
    ".bolt": "Bolt.new", "lovable": "Lovable", ".lovable": "Lovable", "src/integrations/supabase": "Lovable (Supabase integration)",
    ".cursor": "Cursor", ".cursorrules": "Cursor", ".windsurfrules": "Windsurf", "CLAUDE.md": "Claude Code",
    ".replit": "Replit", "v0": "v0 (possible)", "components.json": "shadcn/ui",
}

ENV_CODE_PATTERNS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"process\.env\[\s*['\"]([A-Z][A-Z0-9_]+)['\"]\s*\]"),
    re.compile(r"import\.meta\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"Deno\.env\.get\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"os\.environ(?:\.get)?\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"os\.environ\[\s*['\"]([A-Z][A-Z0-9_]+)['\"]\s*\]"),
    re.compile(r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"env\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
]
PUBLIC_PREFIXES = ("NEXT_PUBLIC_", "VITE_", "EXPO_PUBLIC_", "REACT_APP_", "PUBLIC_", "NUXT_PUBLIC_", "GATSBY_")
SECRETY_NAME = re.compile(r"(SECRET|PRIVATE|SERVICE_ROLE|PASSWORD|PASSWD|TOKEN|API_KEY|APIKEY|ACCESS_KEY|WEBHOOK)", re.I)
BUILTIN_ENV = {"NODE_ENV", "PORT", "HOST", "CI", "VERCEL", "VERCEL_ENV", "VERCEL_URL", "HOME", "PATH", "DEBUG", "TZ"}

SSR_FRAMEWORKS = {"Next.js", "SvelteKit", "Nuxt", "Remix", "Astro", "Angular"}
SPA_LIBS = {"Vite", "React", "Vue", "Svelte", "SolidJS"}
HTTP_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")


# ------------------------------------------------------------------ utils ---
def rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def read_text(p: Path, limit: int = 600_000) -> str:
    try:
        if p.stat().st_size > limit:
            return ""
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def load_json(p: Path) -> dict:
    try:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        txt = re.sub(r"^\s*//.*$", "", txt, flags=re.M)  # tolerate jsonc comments
        return json.loads(txt)
    except Exception:
        return {}


def walk(root: Path, max_files: int):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not (d.startswith(".") and d not in {".github", ".claude", ".cursor", ".bolt", ".lovable"}))
        for fn in sorted(filenames):
            if fn in IGNORE_FILES:
                continue
            p = Path(dirpath) / fn
            if p.suffix.lower() in BINARY_EXT or fn.endswith(".min.js") or fn.endswith(".min.css"):
                continue
            files.append(p)
            if len(files) >= max_files:
                return files, True
    return files, False


def count_lines(text: str) -> int:
    return text.count("\n") + (1 if text and not text.endswith("\n") else 0)


# ------------------------------------------------------------- detectors ---
def next_app_route(relpath: str) -> tuple[str, str] | None:
    """app/(group)/blog/[slug]/page.tsx -> ('page', '/blog/[slug]')"""
    m = re.match(r"^(?:src/)?app/(.*?)(page|route)\.(?:tsx|ts|jsx|js|mdx)$", relpath)
    if not m:
        return None
    segs = [s for s in m.group(1).split("/") if s]
    segs = [s for s in segs if not (s.startswith("(") and s.endswith(")")) and not s.startswith("@") and not s.startswith("_")]
    url = "/" + "/".join(segs)
    return ("page" if m.group(2) == "page" else "api", url.rstrip("/") or "/")


def next_pages_route(relpath: str) -> tuple[str, str] | None:
    m = re.match(r"^(?:src/)?pages/(.*)\.(?:tsx|ts|jsx|js|mdx)$", relpath)
    if not m:
        return None
    inner = m.group(1)
    base = inner.split("/")[-1]
    if base.startswith("_"):
        return None
    if inner.endswith("/index") or inner == "index":
        inner = inner[: -len("index")].rstrip("/")
    kind = "api" if inner.startswith("api/") or inner == "api" else "page"
    return (kind, "/" + inner if inner else "/")


def sveltekit_route(relpath: str) -> tuple[str, str] | None:
    m = re.match(r"^src/routes/(.*?)\+(page|server|page\.server|layout)\.(?:svelte|ts|js)$", relpath)
    if not m or m.group(2) == "layout":
        return None
    segs = [s for s in m.group(1).split("/") if s and not (s.startswith("(") and s.endswith(")"))]
    kind = "api" if m.group(2) == "server" else "page"
    return (kind, "/" + "/".join(segs) if segs else "/")


def file_route(relpath: str, stacks: set[str]) -> tuple[str, str] | None:
    """Generic file-based routing for Nuxt/Astro/Remix/expo/Vercel functions/Supabase functions."""
    m = re.match(r"^supabase/functions/([^/_][^/]*)/index\.(ts|js)$", relpath)
    if m:
        return ("api", f"/functions/v1/{m.group(1)}  (Supabase Edge Function)")
    m = re.match(r"^netlify/functions/([^/]+?)(?:/index)?\.(ts|js|mjs)$", relpath)
    if m:
        return ("api", f"/.netlify/functions/{m.group(1)}")
    if "Nuxt" in stacks:
        m = re.match(r"^(?:src/)?pages/(.*)\.vue$", relpath)
        if m:
            u = re.sub(r"(^|/)index$", "", m.group(1))
            return ("page", "/" + u)
        m = re.match(r"^server/api/(.*)\.(ts|js)$", relpath)
        if m:
            return ("api", "/api/" + re.sub(r"(^|/)index$", "", m.group(1)))
    if "Astro" in stacks:
        m = re.match(r"^src/pages/(.*)\.(astro|md|mdx|ts|js)$", relpath)
        if m:
            u = re.sub(r"(^|/)index$", "", m.group(1))
            return ("api" if m.group(2) in ("ts", "js") else "page", "/" + u)
    if "Remix" in stacks or "React Router" in stacks:
        m = re.match(r"^app/routes/(.*)\.(tsx|ts|jsx|js)$", relpath)
        if m:
            name = m.group(1).replace("/route", "")
            u = "/".join(s for s in name.replace(".", "/").split("/") if s not in ("_index", "index") and not s.startswith("_"))
            u = re.sub(r"\$(\w+)", r":\1", u)
            return ("page", "/" + u)
    if "Expo (React Native)" in stacks:
        m = re.match(r"^(?:src/)?app/(.*)\.(tsx|jsx|ts|js)$", relpath)
        if m and not m.group(1).split("/")[-1].startswith("_"):
            segs = [s for s in m.group(1).split("/") if not (s.startswith("(") and s.endswith(")"))]
            u = "/".join(segs)
            u = re.sub(r"(^|/)index$", "", u)
            return ("page", "/" + u + "  (screen)")
    if re.match(r"^api/.*\.(ts|js|py)$", relpath) and "Next.js" not in stacks:
        return ("api", "/" + re.sub(r"\.(ts|js|py)$", "", relpath))
    return None


RE_REACT_ROUTER = [re.compile(r"<Route[^>]*?\bpath\s*=\s*[{]?\s*['\"`]([^'\"`]+)['\"`]"),
                   re.compile(r"\bpath\s*:\s*['\"`]([/\w\-:*.]*)['\"`]")]
RE_EXPRESS = re.compile(r"\b(?:app|router|server|api|routes?|fastify|hono)\s*\.\s*(get|post|put|patch|delete|all|options)\s*\(\s*['\"`]([^'\"`]+)['\"`]", re.I)
RE_EXPRESS_USE = re.compile(r"\b(?:app|router|server)\s*\.\s*(?:use|route)\s*\(\s*['\"`](/[^'\"`]*)['\"`]\s*,\s*([A-Za-z_$][\w$]*)")
RE_PY_ROUTE = re.compile(r"@\s*(?:\w+)\.(get|post|put|patch|delete|route|api_route|websocket)\(\s*['\"]([^'\"]+)['\"](?:[^)]*methods\s*=\s*\[([^\]]*)\])?", re.I)
RE_PY_PREFIX = re.compile(r"APIRouter\([^)]*prefix\s*=\s*['\"]([^'\"]+)['\"]|Blueprint\([^)]*url_prefix\s*=\s*['\"]([^'\"]+)['\"]")
RE_DJANGO = re.compile(r"\b(?:re_)?path\(\s*r?['\"]([^'\"]*)['\"]\s*,\s*([\w.]+)")
RE_NEXT_METHOD = re.compile(r"export\s+(?:async\s+)?(?:function|const)\s+(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b")
RE_SERVER_ACTION_FILE = re.compile(r"^\s*['\"]use server['\"]", re.M)
RE_EXPORTED_FN = re.compile(r"export\s+(?:async\s+)?function\s+(\w+)|export\s+const\s+(\w+)\s*=\s*(?:async\s*)?\(")
RE_CONVEX = re.compile(r"export\s+const\s+(\w+)\s*=\s*(query|mutation|action|internalMutation|internalQuery|internalAction|httpAction)\s*\(")
RE_FIREBASE_FN = re.compile(r"export(?:s)?\s*(?:const\s+)?\.?(\w+)\s*=\s*(?:functions\.)?(?:https\.)?(onRequest|onCall|onDocumentCreated|onDocumentWritten|onSchedule)")
RE_SUPA_FROM = re.compile(r"\.from\(\s*['\"`]([\w\-]+)['\"`]\s*\)")
RE_SUPA_RPC = re.compile(r"\.rpc\(\s*['\"`]([\w\-]+)['\"`]")
RE_SUPA_BUCKET = re.compile(r"storage\s*\.from\(\s*['\"`]([\w\-]+)['\"`]")
RE_FIRESTORE = re.compile(r"\bcollection\(\s*\w+\s*,\s*['\"`]([\w\-]+)['\"`]")
RE_PRISMA_MODEL = re.compile(r"^\s*model\s+(\w+)\s*\{", re.M)
RE_SQL_TABLE = re.compile(r"create\s+table\s+(?:if\s+not\s+exists\s+)?(?:\"?public\"?\.)?\"?(\w+)\"?", re.I)
RE_SQL_RLS = re.compile(r"alter\s+table\s+(?:\"?public\"?\.)?\"?(\w+)\"?\s+enable\s+row\s+level\s+security", re.I)
RE_SQL_POLICY = re.compile(r"create\s+policy\s+.+?\s+on\s+(?:\"?public\"?\.)?\"?(\w+)\"?", re.I | re.S)
RE_DRIZZLE = re.compile(r"(?:pgTable|mysqlTable|sqliteTable)\(\s*['\"`](\w+)['\"`]")
RE_MONGOOSE = re.compile(r"(?:mongoose\.)?model\(\s*['\"`](\w+)['\"`]")
RE_DJANGO_MODEL = re.compile(r"^class\s+(\w+)\(\s*(?:models\.Model|\w*Model)\s*\)", re.M)
RE_SQLA_MODEL = re.compile(r"__tablename__\s*=\s*['\"](\w+)['\"]")
RE_LOVABLE_TYPES_TABLE = re.compile(r"^\s{6}(\w+):\s*\{\s*$", re.M)


def detect(root: Path, files: list[Path]):
    rels = {rel(p, root): p for p in files}
    stack: dict[str, set[str]] = defaultdict(set)
    deps_all: dict[str, str] = {}
    manifests = []
    scripts: dict[str, dict] = {}
    engines = {}

    # --- JS manifests (root + nested, for monorepos)
    for r, p in rels.items():
        if p.name == "package.json":
            pj = load_json(p)
            if not pj:
                continue
            manifests.append(r)
            d = {**pj.get("dependencies", {}), **pj.get("devDependencies", {}), **pj.get("peerDependencies", {})}
            deps_all.update(d)
            if pj.get("scripts"):
                scripts[r] = pj["scripts"]
            if pj.get("engines"):
                engines[r] = pj["engines"]
    for dep, ver in deps_all.items():
        for sig, (cat, label) in DEP_SIGNATURES.items():
            if (sig.endswith("/") and dep.startswith(sig)) or dep == sig:
                stack[cat].add(label)

    # --- Python manifests
    py_deps = set()
    for r, p in rels.items():
        if p.name in ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "Pipfile", "setup.py", "environment.yml"):
            manifests.append(r)
            txt = read_text(p).lower()
            for name in PY_SIGNATURES:
                if re.search(rf"(^|[\s\"'\[,=]){re.escape(name)}([\s\"'<>=~!\[,;]|$)", txt, re.M):
                    py_deps.add(name)
    for name in py_deps:
        cat, label = PY_SIGNATURES[name]
        stack[cat].add(label)
    for r in rels:
        if r.endswith("manage.py"):
            stack["backend"].add("Django")
        if r.endswith("go.mod"):
            stack["language"].add("Go"); manifests.append(r)
        if r.endswith("Cargo.toml"):
            stack["language"].add("Rust"); manifests.append(r)
        if r.endswith("Gemfile"):
            stack["language"].add("Ruby"); manifests.append(r)
        if r.endswith("composer.json"):
            stack["language"].add("PHP"); manifests.append(r)
        if r.endswith("pubspec.yaml"):
            stack["framework"].add("Flutter"); manifests.append(r)

    # --- Hosting / config
    hosting = set()
    for r in rels:
        base = r.split("/")[-1]
        if base in CONFIG_SIGNALS:
            hosting.add(CONFIG_SIGNALS[base])
        if r.startswith(".github/workflows/"):
            hosting.add("GitHub Actions (CI/CD)")
    if (root / ".vercel").exists():
        hosting.add("Vercel")
    if hosting:
        stack["hosting"] |= hosting
    if any(r.startswith("supabase/") for r in rels):
        stack["database"].add("Supabase (local config / migrations)")

    # --- Vibe tools
    vibe = set()
    for sig, label in VIBE_TOOL_SIGNALS.items():
        if sig in ("v0",):
            continue
        if (root / sig).exists() or any(r.startswith(sig + "/") or r == sig for r in rels):
            vibe.add(label)
    readme = read_text(root / "README.md").lower()
    for k, label in (("lovable", "Lovable"), ("bolt.new", "Bolt.new"), ("v0.dev", "v0"), ("replit", "Replit"), ("cursor", "Cursor")):
        if k in readme:
            vibe.add(label)

    flat = {lbl for s in stack.values() for lbl in s}
    return rels, stack, flat, deps_all, manifests, scripts, engines, sorted(vibe)


def analyse(root: Path, files: list[Path], max_files_hit: bool):
    rels, stack, flat, deps, manifests, scripts, engines, vibe = detect(root, files)

    inventory = []
    by_lang = Counter()
    lines_by_lang = Counter()
    pages, apis, actions = [], [], []
    env_uses: dict[str, set[str]] = defaultdict(set)
    env_declared: dict[str, set[str]] = defaultdict(set)
    tables: dict[str, set[str]] = defaultdict(set)   # name -> sources
    rls_enabled, policies = set(), set()
    buckets, rpcs = set(), set()
    risks = []
    todo_count = 0
    tests = []
    schema_files = []
    entry_points = []
    client_files = set()
    big_files = []
    express_prefix_vars = {}

    def risk(sev, area, issue, loc, detail=""):
        risks.append({"severity": sev, "area": area, "issue": issue, "location": loc, "detail": detail})

    # gitignore check
    gi = read_text(root / ".gitignore")
    env_files = [r for r in rels if re.search(r"(^|/)\.env(\.[\w.-]+)?$", r)]
    tracked = None
    if (root / ".git").exists():
        try:
            out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, timeout=30)
            if out.returncode == 0:
                tracked = set(out.stdout.splitlines())
        except Exception:
            pass

    for ef in env_files:
        p = rels[ef]
        is_example = re.search(r"\.(example|sample|template|dist|defaults?)$", ef) is not None
        for line in read_text(p).splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
            if m:
                env_declared[m.group(1)].add(ef)
                # the value is deliberately never read or stored
        if not is_example:
            ignored = bool(re.search(r"(^|\n)\s*\.env(\*|\.local|\.\*)?\s*($|\n)|(^|\n)\s*\.env\*", gi)) or ".env" in gi.split()
            if tracked is not None and ef in tracked:
                risk("critical", "Security", f"Real env file `{ef}` is committed to git", ef, "Anyone with repo access can read every secret in it. Remove it from git, add it to .gitignore, and rotate the keys.")
            elif not ignored:
                risk("high", "Security", f"`{ef}` is not covered by .gitignore", ".gitignore", "It could be committed by accident. Add `.env*` (and keep `!.env.example`) to .gitignore.")

    for r, p in rels.items():
        ext = p.suffix.lower()
        text = read_text(p)
        n = count_lines(text) if text else 0
        lang = LANG.get(ext, ext.lstrip(".") or p.name)
        by_lang[lang] += 1
        lines_by_lang[lang] += n
        inventory.append({"path": r, "lines": n, "lang": lang})
        is_code = ext in CODE_EXT
        is_env_file = r in env_files

        if re.search(r"(\.test\.|\.spec\.|^tests?/|/tests?/|__tests__/|^e2e/|/e2e/|test_\w+\.py$|_test\.py$)", r):
            tests.append(r)
        if re.search(r"(schema\.prisma|/migrations/|drizzle|models\.py$|/models/|schema\.(ts|js|sql)$|\.sql$|firestore\.rules$|storage\.rules$|database\.rules\.json$|supabase/.*types\.ts$|integrations/supabase/types\.ts$)", r):
            schema_files.append(r)
        if re.match(r"^(?:src/)?(app/layout|app/page|pages/_app|pages/index|main|index|App|server|app)\.(tsx|ts|jsx|js|mjs|py|vue)$", r) or r in ("index.html", "manage.py", "main.py", "app.py", "server.py", "wsgi.py", "asgi.py", "src/index.html") or re.match(r"^(?:src/)?middleware\.(ts|js)$", r):
            entry_points.append(r)
        if not text:
            continue

        if is_code and n > 400:
            big_files.append((r, n))

        # --- routes
        for fn in (next_app_route, next_pages_route, sveltekit_route):
            res = fn(r)
            if res and (fn is not next_pages_route or "Next.js" in flat) and (fn is not next_app_route or "Next.js" in flat) and (fn is not sveltekit_route or "SvelteKit" in flat):
                kind, url = res
                if kind == "page":
                    pages.append({"url": url, "file": r, "source": "file-based route"})
                else:
                    methods = sorted(set(RE_NEXT_METHOD.findall(text))) or (["(default handler)"] if "export default" in text else ["?"])
                    apis.append({"method": ",".join(methods), "path": url, "file": r, "source": "file-based route"})
                break
        else:
            res = file_route(r, flat)
            if res:
                kind, url = res
                (pages if kind == "page" else apis).append(
                    {"url": url, "file": r, "source": "file-based route"} if kind == "page"
                    else {"method": "?", "path": url, "file": r, "source": "file-based route"})

        if ext in (".tsx", ".jsx", ".ts", ".js") and ("react-router" in text or "<Route" in text or "createBrowserRouter" in text):
            for pat in RE_REACT_ROUTER:
                for m in pat.finditer(text):
                    path = m.group(1)
                    if (path.startswith("/") or path == "*") and len(path) < 120:
                        pages.append({"url": path, "file": r, "source": "React Router"})
        if is_code and ext in (".ts", ".js", ".mjs", ".cjs", ".tsx", ".jsx"):
            for m in RE_EXPRESS_USE.finditer(text):
                express_prefix_vars[m.group(2)] = m.group(1)
            for m in RE_EXPRESS.finditer(text):
                path = m.group(2)
                if path.startswith("/") or path == "*":
                    apis.append({"method": m.group(1).upper(), "path": path, "file": r, "source": "Express-style"})
            if RE_SERVER_ACTION_FILE.search(text):
                for m in RE_EXPORTED_FN.finditer(text):
                    actions.append({"name": m.group(1) or m.group(2), "file": r})
            for m in RE_CONVEX.finditer(text):
                actions.append({"name": f"{m.group(1)} ({m.group(2)})", "file": r})
            for m in RE_FIREBASE_FN.finditer(text):
                apis.append({"method": m.group(2), "path": m.group(1), "file": r, "source": "Firebase function"})
        if ext == ".py":
            prefix = ""
            pm = RE_PY_PREFIX.search(text)
            if pm:
                prefix = pm.group(1) or pm.group(2) or ""
            for m in RE_PY_ROUTE.finditer(text):
                verb = m.group(1).upper()
                if verb in ("ROUTE", "API_ROUTE"):
                    meths = re.findall(r"['\"](\w+)['\"]", m.group(3) or "") or ["GET"]
                    verb = ",".join(x.upper() for x in meths)
                apis.append({"method": verb, "path": prefix + m.group(2), "file": r, "source": "Python decorator"})
            if p.name == "urls.py":
                for m in RE_DJANGO.finditer(text):
                    apis.append({"method": "*", "path": "/" + m.group(1), "file": r, "source": f"Django → {m.group(2)}"})

        # --- data
        if is_code:
            for m in RE_SUPA_BUCKET.finditer(text):
                buckets.add(m.group(1))
            bucket_spans = {mm.span(1) for mm in RE_SUPA_BUCKET.finditer(text)}
            if "supabase" in text.lower() or "Supabase" in flat:
                for m in RE_SUPA_FROM.finditer(text):
                    if m.span(1) not in bucket_spans and m.group(1) not in buckets:
                        tables[m.group(1)].add(f"query in {r}")
            for m in RE_SUPA_RPC.finditer(text):
                rpcs.add(m.group(1))
            for m in RE_FIRESTORE.finditer(text):
                tables[m.group(1)].add(f"Firestore collection in {r}")
            for m in RE_DRIZZLE.finditer(text):
                tables[m.group(1)].add(f"Drizzle schema {r}")
            for m in RE_MONGOOSE.finditer(text):
                if "mongoose" in text:
                    tables[m.group(1)].add(f"Mongoose model {r}")
            if ext == ".py":
                for m in RE_DJANGO_MODEL.finditer(text):
                    tables[m.group(1)].add(f"Django model {r}")
                for m in RE_SQLA_MODEL.finditer(text):
                    tables[m.group(1)].add(f"SQLAlchemy model {r}")
        if ext == ".prisma":
            for m in RE_PRISMA_MODEL.finditer(text):
                tables[m.group(1)].add(f"Prisma schema {r}")
        if ext == ".sql":
            for m in RE_SQL_TABLE.finditer(text):
                tables[m.group(1)].add(f"SQL {r}")
            rls_enabled |= {m.group(1) for m in RE_SQL_RLS.finditer(text)}
            policies |= {m.group(1) for m in RE_SQL_POLICY.finditer(text)}
        if r.endswith("integrations/supabase/types.ts") or r.endswith("database.types.ts"):
            tm = re.search(r"Tables:\s*\{(.*?)\n\s{4}\}", text, re.S)
            if tm:
                for m in RE_LOVABLE_TYPES_TABLE.finditer(tm.group(1)):
                    if m.group(1) not in ("Row", "Insert", "Update", "Relationships"):
                        tables[m.group(1)].add(f"generated types {r}")

        # --- env usage
        if is_code or ext in (".yml", ".yaml", ".toml", ".json"):
            for pat in ENV_CODE_PATTERNS:
                for m in pat.finditer(text):
                    env_uses[m.group(1)].add(r)

        # --- client / server heuristics (where does this code run?)
        if re.search(r"^\s*['\"]use client['\"]", text, re.M):
            client_files.add(r)
        elif (not (flat & SSR_FRAMEWORKS) and (flat & SPA_LIBS) and r.startswith("src/") and is_code
              and not re.search(r"(^|/)(server|api|functions|backend)/", r)):
            client_files.add(r)  # SPA: everything under src/ is shipped to the browser

        # --- risk hints
        if not is_env_file:
            for label, red, line in find_secrets(text):
                sev = "medium" if label in USUALLY_PUBLIC else "critical"
                if label == "JWT (possibly a Supabase key)":
                    sev = "high" if "service_role" in text.lower() else "low"
                risk(sev, "Security", f"{label} hardcoded in source", f"{r}:{line}", f"Value redacted: {red}. Move it to an environment variable{' and rotate it' if sev == 'critical' else ''}.")
        if "dangerouslySetInnerHTML" in text or re.search(r"\bv-html\b|\.innerHTML\s*=", text):
            ln = next((i + 1 for i, l in enumerate(text.splitlines()) if "dangerouslySetInnerHTML" in l or "v-html" in l or ".innerHTML" in l), 0)
            risk("medium", "Security", "Raw HTML injection (possible XSS if content comes from users)", f"{r}:{ln}", "Check the HTML is sanitized (e.g. DOMPurify) or comes from a trusted source.")
        if re.search(r"(?<![\w.])eval\(|new Function\(", text) and is_code:
            risk("high", "Security", "`eval` / `new Function` used", r, "Executes strings as code; dangerous with any user input.")
        if re.search(r"service_role|SERVICE_ROLE", text) and r in client_files:
            risk("critical", "Security", "Supabase service-role key referenced in client-side code", r, "The service-role key bypasses all Row Level Security. It must only be used on the server.")
        if re.search(r"(queryRawUnsafe|executeRawUnsafe)|(?:query|execute)\(\s*`[^`]*(SELECT|INSERT|UPDATE|DELETE)[^`]*\$\{", text, re.I):
            risk("high", "Security", "SQL built from string interpolation (possible SQL injection)", r, "Use parameterized queries / the ORM's safe API.")
        if re.search(r"Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*['\"]|origin\s*:\s*['\"]\*['\"]|cors\(\s*\)", text):
            risk("medium", "Security", "CORS allows any origin", r, "Fine for public read-only APIs; risky for authenticated endpoints.")
        if re.search(r"webhook", r, re.I) or re.search(r"stripe.*webhook|webhook.*stripe", text, re.I | re.S):
            if "stripe" in text.lower() and "constructEvent" not in text and "constructEventAsync" not in text and re.search(r"(POST|post|req\.body|request\.json)", text):
                risk("high", "Security", "Stripe webhook handler without signature verification", r, "Anyone could fake a 'payment succeeded' event. Use stripe.webhooks.constructEvent with STRIPE_WEBHOOK_SECRET.")
        if re.search(r"ignoreBuildErrors\s*:\s*true|ignoreDuringBuilds\s*:\s*true", text):
            risk("medium", "Maintainability", "Type/lint errors ignored during build", r, "Errors are hidden instead of fixed; bugs can ship silently.")
        if re.search(r"allow\s+read\s*,\s*write\s*:\s*if\s+true|allow\s+read,\s*write;", text):
            risk("critical", "Security", "Firebase security rules allow anyone to read and write", r, "Your whole database is public. Restrict rules to authenticated owners.")
        if re.search(r"catch\s*(\(\s*\w*\s*\))?\s*\{\s*\}", text):
            risk("medium", "Reliability", "Empty catch block (errors silently swallowed)", r, "Failures disappear without a trace; log or show them.")
        todo_count += len(re.findall(r"\b(TODO|FIXME|HACK|XXX)\b", text))

        # server entry points with no visible auth check (webhooks are expected to use signatures instead)
        is_entry = bool(re.search(r"(^|/)(app|src/app)/.*route\.(ts|js)$|(^|/)pages/api/|^supabase/functions/.+/index\.(ts|js)$|(^|/)server/api/", r)) \
            or (RE_SERVER_ACTION_FILE.search(text) is not None and is_code)
        if is_entry and not re.search(r"webhook|cron|health|public|og", r, re.I):
            if not re.search(r"getUser|getSession|auth\(\)|currentUser|getServerSession|getToken|verifyIdToken|requireAuth|withAuth|"
                             r"clerkClient|validateRequest|jwt\.verify|Authorization|session", text):
                risk("high", "Security", "Server endpoint with no visible authentication check", r,
                     "Anyone on the internet can call it directly. Confirm it is meant to be public, otherwise check the session inside the handler.")

        if ext in (".ts", ".tsx", ".js", ".jsx") and re.search(r"localStorage\.setItem\(\s*['\"`][^'\"`]*(token|jwt|session)", text, re.I):
            risk("medium", "Security", "Auth token stored in localStorage", r, "Readable by any script on the page (XSS); httpOnly cookies are safer.")

    # --- post processing
    env_names = sorted((set(env_uses) | set(env_declared)) - BUILTIN_ENV)
    env_table = []
    for name in env_names:
        public = name.startswith(PUBLIC_PREFIXES)
        secretish = bool(SECRETY_NAME.search(name))
        env_table.append({
            "name": name,
            "public": public,
            "secret_looking": secretish,
            "declared_in": sorted(env_declared.get(name, [])),
            "used_in": sorted(env_uses.get(name, []))[:8],
            "used_in_count": len(env_uses.get(name, [])),
        })
        if public and secretish and not re.search(r"(ANON|PUBLISHABLE|PUBLIC_KEY|SITE_KEY|PK_)", name):
            risk("critical", "Security", f"Secret-looking variable `{name}` has a public (browser-exposed) prefix",
                 ", ".join(sorted(env_uses.get(name, []))[:3]) or "env file",
                 "Variables with this prefix are bundled into the JavaScript every visitor downloads.")
    undocumented = [e["name"] for e in env_table if e["used_in_count"] and not e["declared_in"]]

    sql_tables = {t for t, src in tables.items() if any(s.startswith("SQL ") for s in src)}
    if sql_tables and ("Supabase" in flat or any(r.startswith("supabase/") for r in rels)):
        no_rls = sorted(t for t in sql_tables if t not in rls_enabled)
        if no_rls:
            risk("critical", "Security", "Tables created without Row Level Security in migrations", ", ".join(no_rls[:10]),
                 "With Supabase, a table without RLS can be read/changed by anyone holding the public anon key (which is in your frontend). Confirm in the dashboard.")
        no_pol = sorted(t for t in rls_enabled if t not in policies)
        if no_pol:
            risk("low", "Security", "RLS enabled but no policies found in migrations (table may be inaccessible or policies live in dashboard)", ", ".join(no_pol[:10]))
    elif "Supabase" in flat and tables and not sql_tables:
        risk("high", "Security", "Supabase tables are used but no migrations/RLS policies are in the repo", ", ".join(sorted(tables)[:8]),
             "Row Level Security can't be verified from code. Check every table in Supabase → Authentication → Policies.")

    for r, n in sorted(big_files, key=lambda x: -x[1])[:10]:
        risk("medium" if n > 700 else "low", "Maintainability", f"Very large file ({n} lines)", r, "Hard to understand and change safely; consider splitting.")
    if not tests:
        risk("medium", "Testing", "No automated tests found", "-", "Changes can break things without anyone noticing.")
    if todo_count:
        risk("low", "Maintainability", f"{todo_count} TODO/FIXME/HACK comments", "various", "Unfinished work left in the code.")
    if not (root / "README.md").exists() and not (root / "readme.md").exists():
        risk("low", "Docs", "No README", "-", "")
    if undocumented:
        risk("low", "Config", f"{len(undocumented)} env vars used in code but not listed in any .env example", ", ".join(undocumented[:8]),
             "New developers won't know they need them; add them to .env.example (names only).")

    # dedupe pages/apis
    def dedupe(items, keys):
        seen, out = set(), []
        for it in items:
            k = tuple(it[k] for k in keys)
            if k not in seen:
                seen.add(k)
                out.append(it)
        return out
    pages = sorted(dedupe(pages, ("url", "file")), key=lambda x: x["url"])
    apis = sorted(dedupe(apis, ("method", "path", "file")), key=lambda x: x["path"])

    sev_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    risks = dedupe(risks, ("issue", "location"))
    risks.sort(key=lambda x: sev_order[x["severity"]])

    top_dirs = Counter()
    for item in inventory:
        parts = item["path"].split("/")
        top_dirs[parts[0] if len(parts) > 1 else "(root)"] += 1

    source_files = sum(1 for i in inventory if Path(i["path"]).suffix.lower() in CODE_EXT)
    return {
        "project": root.name,
        "root": str(root),
        "scanned_on": date.today().isoformat(),
        "truncated": max_files_hit,
        "totals": {"files": len(inventory), "source_files": source_files, "lines": sum(i["lines"] for i in inventory)},
        "languages": [{"lang": k, "files": v, "lines": lines_by_lang[k]} for k, v in by_lang.most_common()],
        "stack": {k: sorted(v) for k, v in sorted(stack.items())},
        "built_with_hints": vibe,
        "manifests": manifests,
        "scripts": scripts,
        "engines": engines,
        "dependencies": dict(sorted(deps.items())),
        "entry_points": sorted(set(entry_points)),
        "top_level_dirs": dict(top_dirs.most_common()),
        "pages": pages,
        "api_endpoints": apis,
        "server_actions": actions,
        "router_prefixes": express_prefix_vars,
        "data": {
            "tables_or_models": {k: sorted(v)[:5] for k, v in sorted(tables.items())},
            "rls_enabled": sorted(rls_enabled), "tables_with_policies": sorted(policies),
            "storage_buckets": sorted(buckets), "rpc_functions": sorted(rpcs),
            "schema_files": sorted(schema_files),
        },
        "env_vars": env_table,
        "env_files": env_files,
        "tests": tests[:50],
        "test_count": len(tests),
        "large_files": [{"path": r, "lines": n} for r, n in sorted(big_files, key=lambda x: -x[1])],
        "risk_hints": risks,
        "inventory": sorted(inventory, key=lambda x: x["path"]),
    }


# ---------------------------------------------------------------- report ---
def to_markdown(s: dict) -> str:
    L = []
    a = L.append
    a(f"# Scan: {s['project']}")
    a(f"_Scanned {s['scanned_on']} · {s['totals']['files']} files · {s['totals']['source_files']} source files · {s['totals']['lines']:,} lines_" + (" · **truncated: --max-files reached**" if s["truncated"] else ""))
    a("\n> Automated first pass. Verify every item against the code before documenting it.\n")
    a("## Stack")
    for cat, items in s["stack"].items():
        a(f"- **{cat}**: {', '.join(items)}")
    if s["built_with_hints"]:
        a(f"- **built with (hints)**: {', '.join(s['built_with_hints'])}")
    a("\n## Languages")
    a("| Language | Files | Lines |\n|---|---|---|")
    for l in s["languages"][:12]:
        a(f"| {l['lang']} | {l['files']} | {l['lines']:,} |")
    a("\n## Top-level folders")
    a(", ".join(f"`{k}` ({v})" for k, v in s["top_level_dirs"].items()))
    a("\n## Entry points")
    a("\n".join(f"- `{e}`" for e in s["entry_points"]) or "- (none detected; look for main/index files)")
    a("\n## Scripts")
    for mf, sc in s["scripts"].items():
        a(f"**{mf}**")
        for k, v in sc.items():
            a(f"- `{k}`: `{v}`")
    if s["engines"]:
        a(f"\nEngines: {json.dumps(s['engines'])}")
    a(f"\n## Pages / screens ({len(s['pages'])})")
    if s["pages"]:
        a("| URL | File | Source |\n|---|---|---|")
        for p in s["pages"][:200]:
            a(f"| `{p['url']}` | `{p['file']}` | {p['source']} |")
    else:
        a("None detected automatically. Check the router setup by hand.")
    a(f"\n## API endpoints ({len(s['api_endpoints'])})")
    if s["api_endpoints"]:
        a("| Method | Path | File | Source |\n|---|---|---|---|")
        for p in s["api_endpoints"][:300]:
            a(f"| {p['method']} | `{p['path']}` | `{p['file']}` | {p['source']} |")
    else:
        a("None detected. The app may talk straight to a BaaS (Supabase/Firebase) from the browser.")
    if s["router_prefixes"]:
        a("\nRouter mount prefixes (join with the paths above): " + ", ".join(f"`{v}` → `{k}`" for k, v in s["router_prefixes"].items()))
    if s["server_actions"]:
        a(f"\n## Server actions / backend functions ({len(s['server_actions'])})")
        for x in s["server_actions"][:100]:
            a(f"- `{x['name']}` in `{x['file']}`")
    d = s["data"]
    a("\n## Data")
    if d["tables_or_models"]:
        a("| Table / model | Evidence |\n|---|---|")
        for t, src in d["tables_or_models"].items():
            a(f"| `{t}` | {'; '.join(src)} |")
    else:
        a("No tables/models detected.")
    for label, key in (("RLS enabled (migrations)", "rls_enabled"), ("Tables with policies", "tables_with_policies"),
                       ("Storage buckets", "storage_buckets"), ("RPC functions", "rpc_functions"), ("Schema files", "schema_files")):
        if d[key]:
            a(f"- **{label}**: " + ", ".join(f"`{x}`" for x in d[key][:40]))
    a(f"\n## Environment variables ({len(s['env_vars'])}): names only")
    if s["env_vars"]:
        a("| Name | Public? | Secret-looking? | Declared in | Used in |\n|---|---|---|---|---|")
        for e in s["env_vars"]:
            used = ", ".join(f"`{u}`" for u in e["used_in"][:3]) + (f" +{e['used_in_count'] - 3}" if e["used_in_count"] > 3 else "")
            a(f"| `{e['name']}` | {'yes' if e['public'] else 'no'} | {'yes' if e['secret_looking'] else ''} | {', '.join(e['declared_in']) or '-'} | {used or '-'} |")
    a(f"\n## Tests: {s['test_count']} file(s)")
    for t in s["tests"][:15]:
        a(f"- `{t}`")
    a(f"\n## Risk hints ({len(s['risk_hints'])}): confirm each by reading the code")
    icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}
    if s["risk_hints"]:
        a("| Severity | Area | Issue | Location | Note |\n|---|---|---|---|---|")
        for r in s["risk_hints"]:
            a(f"| {icon[r['severity']]} {r['severity']} | {r['area']} | {r['issue']} | `{r['location']}` | {r['detail']} |")
    a("\n## File inventory")
    a("| File | Lines |\n|---|---|")
    for i in s["inventory"][:600]:
        a(f"| `{i['path']}` | {i['lines']} |")
    if len(s["inventory"]) > 600:
        a(f"\n…and {len(s['inventory']) - 600} more (see scan.json).")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--out", default=None, help="output folder (default: <project>/docs/_notes)")
    ap.add_argument("--max-files", type=int, default=5000)
    args = ap.parse_args()

    root = Path(args.project).resolve()
    if not root.is_dir():
        sys.exit(f"Not a directory: {root}")
    out = Path(args.out).resolve() if args.out else root / "docs" / "_notes"
    out.mkdir(parents=True, exist_ok=True)

    files, truncated = walk(root, args.max_files)
    result = analyse(root, files, truncated)
    (out / "scan.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / "scan.md").write_text(to_markdown(result), encoding="utf-8")

    t = result["totals"]
    print(f"Scanned {t['files']} files ({t['source_files']} source, {t['lines']:,} lines)")
    for cat, items in result["stack"].items():
        print(f"  {cat:<11} {', '.join(items)}")
    sev = Counter(r["severity"] for r in result["risk_hints"])
    print(f"  pages={len(result['pages'])} endpoints={len(result['api_endpoints'])} actions={len(result['server_actions'])} "
          f"tables={len(result['data']['tables_or_models'])} env_vars={len(result['env_vars'])} tests={result['test_count']}")
    print(f"  risk hints: {sev.get('critical', 0)} critical, {sev.get('high', 0)} high, {sev.get('medium', 0)} medium, {sev.get('low', 0)} low")
    print(f"Wrote {out / 'scan.md'} and {out / 'scan.json'}")


if __name__ == "__main__":
    main()
