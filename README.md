# SmartSpend — Track Smarter. Spend Better.

**SmartSpend** is a full-stack, cloud-ready personal expense tracker and financial analytics platform built with **React + TypeScript + Tailwind CSS** on the frontend, **FastAPI + SQLAlchemy + PostgreSQL** on the backend, and **AWS CloudFormation + Serverless adapters** for production cloud deployment.

---

## Core Features

- **Authentication & Security**: Registration, login, logout, session refresh/rotation, forgot/reset password (single-use expiring tokens), profile & password management, Argon2id password hashing, JWT access tokens, sliding-window auth rate limiting, and strict per-user resource ownership checks.
- **Exact Decimal Monetary Precision**: Every financial calculation uses PostgreSQL `NUMERIC(14,2)` and Python `Decimal` (default currency `INR ₹`, configurable per user; default timezone `Asia/Kolkata`).
- **Personalized Dashboard**: Live net balance, period income/expenses/savings, prior-period comparisons, budget usage progress, income vs. expenses chart, category expense donut, monthly spending trend, and recent transactions with `This Month`, `Last Month`, `This Year`, and `Custom` date filters.
- **Transaction Management**: Full CRUD, search, category/type/date-range filtering, sorting, pagination, deletion confirmation, and detail drawer.
- **Category Management**: 10 default expense categories and 6 default income categories, plus custom category CRUD with safe transaction reassignment before deletion.
- **Monthly Budgets & Alerts**: Overall and category-specific monthly budgets with duplicate prevention, timezone-aware month boundaries, and automatic threshold alerts at configurable warning (80%) and exceeded (100%) levels.
- **Analytics & Reports**: Interactive Recharts dashboards, real computed insights, **CSV export**, and **ReportLab PDF financial report export** matching ledger totals.
- **Receipt Vault**: Upload JPEG, PNG, WEBP, or PDF receipts (validated by size, MIME type, and file magic bytes), preview images, download, and delete. Uses local disk in development and private Amazon S3 with short-lived presigned URLs in AWS mode.
- **Recurring Transactions**: Weekly, monthly, and yearly rules with idempotent execution tracking (`recurring_executions` unique constraint), pause/resume/edit/cancel, and manual or EventBridge-scheduled execution.
- **Notifications**: In-app unread/read tracking, mark-all-read, preferences UI, and pluggable email/SNS adapters (Console in local dev, SMTP or Amazon SNS in production).

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL 16, Argon2-cffi, PyJWT, ReportLab |
| **Testing** | Pytest, Vitest, React Testing Library, Ruff, TypeScript (`tsc`) |
| **DevOps & Cloud** | Docker, Docker Compose, GitHub Actions, AWS CloudFormation (VPC, EC2, RDS, S3, IAM, CloudWatch, SNS, Lambda, EventBridge, API Gateway, Systems Manager) |

---

## Folder Structure

```text
ExpenseTrack/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── adapters/            # Local/S3 storage, Console/SMTP/SNS email, Log/CloudWatch metrics
│   │   ├── api/                 # FastAPI dependencies & versioned v1 routes
│   │   ├── core/                # Settings, Argon2/JWT security, structured JSON logging, rate limiting
│   │   ├── db/                  # SQLAlchemy base, session, normalized models, seed script
│   │   ├── lambda_handlers/     # AWS Lambda monthly summary (EventBridge & API Gateway)
│   │   ├── repositories/        # Ownership-enforced data access layer
│   │   ├── schemas/             # Pydantic v2 schemas with Decimal validation
│   │   └── services/            # Business logic, analytics, CSV/PDF export, recurrence engine
│   ├── tests/                   # Pytest unit & integration suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                 # Fetch client with token refresh + typed endpoints
│   │   ├── components/          # AppShell, UI primitives, transaction & receipt modals
│   │   ├── context/             # AuthContext, ThemeContext, ToastContext
│   │   ├── pages/               # Landing, Auth, Dashboard, Transactions, Budgets, Analytics, etc.
│   │   ├── tests/               # Vitest + React Testing Library tests
│   │   └── utils/               # Currency & date formatting
│   ├── Dockerfile
│   └── nginx.conf
├── infra/
│   ├── cloudformation/          # VPC, RDS, EC2/S3/SNS/CloudWatch, Lambda/EventBridge/API GW
│   └── scripts/                 # EC2 user-data & manual AWS CLI deployment scripts
├── docs/                        # Architecture, DB schema, AWS deployment, API guide, demo script
├── .github/workflows/ci.yml     # Automated lint, tests, build & Docker validation
└── docker-compose.yml           # One-command local PostgreSQL + Backend + Frontend
```

---

## Prerequisites

- **Option A (Recommended — One Command)**: Docker & Docker Compose
- **Option B (Local Dev)**: Python 3.11+, Node.js 20+, PostgreSQL 16

---

## Quick Start (Docker Compose)

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, Backend (runs `alembic upgrade head` and seeds system categories automatically), and Frontend:
   ```bash
   docker compose up --build -d
   ```
3. (Optional, local development only) Seed the isolated demo account:
   ```bash
   docker compose exec backend python -m app.db.seed --demo
   ```
4. Open the application:
   - **Frontend UI**: http://localhost:3000
   - **Backend OpenAPI Docs**: http://localhost:8000/docs

---

## Local Development Without Docker

### Backend
```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
alembic upgrade head
python -m app.db.seed --demo   # optional: seeds demo@smartspend.app
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open http://localhost:5173 (Vite proxies `/api` to `http://localhost:8000`).

---

## Local Demo Credentials

Only created when running `python -m app.db.seed --demo` (never inserted into real user accounts):
- **Email**: `demo@smartspend.app`
- **Password**: `DemoUser@2026`

---

## Running Tests & Quality Checks

### Backend
```bash
cd backend
python -m pytest -v
python -m ruff check app tests
```

### Frontend
```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## AWS Architecture Summary

SmartSpend uses clean adapter interfaces so local mode (`local` storage, `console` email, local PostgreSQL) switches to AWS mode (`s3` private presigned storage, `sns`/`smtp` notifications, RDS PostgreSQL, CloudWatch metrics/logs) purely via environment variables and IAM roles—with **zero hardcoded AWS credentials**.

See detailed documentation:
- [Architecture & Mermaid Diagram](docs/architecture.md)
- [Database Schema](docs/database-schema.md)
- [AWS Deployment & Security Guide](docs/aws-deployment.md)
- [API Guide](docs/api-guide.md)
- [Demo Walkthrough Script](docs/demo-script.md)

---

## Troubleshooting & Limitations

- **Database connection refused on startup**: Ensure PostgreSQL is running and `DATABASE_URL` matches `.env`. In Docker Compose, `backend` waits on `postgres` healthcheck automatically.
- **Email notifications in local mode**: `EMAIL_BACKEND=console` prints password reset links and email notifications directly to the backend container/terminal logs instead of sending external emails.
- **AWS resources are not auto-provisioned**: CloudFormation templates in `infra/cloudformation/` require explicit human review and manual deployment (`infra/scripts/deploy-aws.sh` or `.ps1`) to avoid unintended AWS charges.
- **PDF export transaction cap**: PDF reports render summary tables + up to 200 transactions for fast layout generation; CSV export contains the complete transaction dataset in the selected date range.
