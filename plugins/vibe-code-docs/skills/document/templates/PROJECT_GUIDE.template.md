# {{APP_NAME}}: Project Guide

> Generated {{DATE}} by vibe-code-docs · Stack: {{STACK_ONE_LINER}} · Source: `{{SOURCE}}`

## Table of Contents

1. [TL;DR](#1-tldr)
2. [The Big Picture](#2-the-big-picture)
3. [Tech Stack](#3-tech-stack)
4. [Project Map](#4-project-map)
5. [High-Level Design (HLD)](#5-high-level-design-hld)
6. [Low-Level Design (LLD)](#6-low-level-design-lld)
7. [How It Works: Key Flows](#7-how-it-works-key-flows)
8. [Configuration & Environment Variables](#8-configuration--environment-variables)
9. [Running, Building & Deploying](#9-running-building--deploying)
10. [Change Cookbook](#10-change-cookbook)
11. [Health Report](#11-health-report)
12. [Glossary](#12-glossary)
- [Appendix A: File Index](#appendix-a-file-index)
- [Appendix B: Unverified Assumptions](#appendix-b-unverified-assumptions)

---

## 1. TL;DR

> 💡 **Read this if you read nothing else.**

**What it is:** {{2–3 plain sentences}}

**What users can do:**
- {{feature}}

**How it's built:** {{framework · database · auth · hosting}}

**Health:** {{🟢/🟡/🔴}} {{one sentence}} ({{n}} critical · {{n}} high · {{n}} medium · {{n}} low)

## 2. The Big Picture

> 💡 **In plain English:** {{analogy}}

```mermaid
{{01-system-context.mmd}}
```
*Figure 1. System context: who uses the app and what it talks to.*

**A day in the life**
1. {{step}}

## 3. Tech Stack

> 💡 **In plain English:** {{summary}}

| Layer | Technology | Version | What it does here | Configured in |
|---|---|---|---|---|
| | | | | |

## 4. Project Map

> 💡 **In plain English:** {{summary}}

```text
{{annotated tree}}
```

**Where do I change…?**

| I want to… | Look in | Notes |
|---|---|---|
| | | |

## 5. High-Level Design (HLD)

### 5.1 Architecture overview

> 💡 **In plain English:** {{summary}}

```mermaid
{{02-architecture.mmd}}
```
*Figure 2. Architecture.*

### 5.2 Major components

| Component | Responsibility | Key files |
|---|---|---|

### 5.3 Data flow

### 5.4 External services

| Service | Purpose | Called from | Env vars | If it's down… |
|---|---|---|---|---|

### 5.5 Authentication & authorization

### 5.6 Deployment & environments

```mermaid
{{08-deployment.mmd}}
```
*Figure 8. Deployment.*

### 5.7 Design decisions & patterns

## 6. Low-Level Design (LLD)

### 6.1 Component map

```mermaid
{{03-component-map.mmd}}
```
*Figure 3. Component map.*

### 6.2 Modules

#### {{Module name}}
- **Purpose:**
- **Files:**
- **Key functions:**
- **Inputs / outputs:**
- **Depends on / used by:**
- **Gotchas:**

### 6.3 Pages & routes

| URL | File | What the user sees | Login? | Data from |
|---|---|---|---|---|

### 6.4 API reference

#### `{{METHOD}} {{/path}}`
**File:** `{{path}}` · **Auth:** {{…}} · **Touches:** {{…}}
**Request:** `{{shape}}`
**Response:** `{{shape}}` · **Errors:** {{…}}

### 6.5 Data model

```mermaid
{{07-erd.mmd}}
```
*Figure 7. Data model.*

#### `{{table}}`
| Field | Type | Required | Description |
|---|---|---|---|

### 6.6 State management

### 6.7 Error handling & logging

## 7. How It Works: Key Flows

```mermaid
{{04-user-flow.mmd}}
```
*Figure 4. User flow.*

```mermaid
{{05-request-lifecycle.mmd}}
```
*Figure 5. Request lifecycle.*

### 7.1 {{Journey}}

> 💡 {{story}}

1. {{step}}

```mermaid
{{06-journey.mmd}}
```

**File chain:** `{{a → b → c}}`

## 8. Configuration & Environment Variables

> 💡 **In plain English:** environment variables are the app's keyring: settings and secret keys kept outside the code. Only the names are listed here; never share the values.

| Variable | Required? | Public / Secret | Used in | What it's for | Where to get it |
|---|---|---|---|---|---|

## 9. Running, Building & Deploying

**Prerequisites:**

**Local setup:**
```bash
```

| Command | What it does |
|---|---|

**Deployment today:**

**Common errors & fixes:**

## 10. Change Cookbook

> ⚠️ **Watch out:** commit (or copy the folder) before changing anything, so you can always go back.

### 10.1 {{How do I…}}
**Files:** `{{…}}`
1. {{step}}

**Test it:** {{…}}

## 11. Health Report

> 💡 **In plain English:** {{overall verdict}}

**Overall: {{🟢/🟡/🔴}}** · {{n}} critical · {{n}} high · {{n}} medium · {{n}} low

| # | Severity | Area | Issue | Location | Why it matters | Suggested fix |
|---|---|---|---|---|---|---|

**Top 5 things to fix first**
1. {{…}} (effort: {{🟢/🟡/🔴}})

**What's good**
- {{…}}

## 12. Glossary

| Term | Meaning |
|---|---|

## Appendix A: File Index

| File | Lines | What it does |
|---|---|---|

## Appendix B: Unverified Assumptions

| # | Assumption | How to confirm |
|---|---|---|
