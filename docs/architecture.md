# SmartSpend Architecture

## High-Level System Architecture

```mermaid
flowchart LR
    User["User Browser (React + Vite + Tailwind)"] -->|"HTTPS / SPA"| Frontend["Nginx / Static Hosting"]
    User -->|"REST API / JWT"| API["FastAPI Backend (EC2 / Docker)"]
    API -->|"SQLAlchemy + Exact Decimal"| RDS[("PostgreSQL 16 / Amazon RDS Private Subnet")]
    API -->|"StorageAdapter (Local or Presigned URLs)"| S3[("Local Disk / Private Amazon S3")]
    API -->|"EmailAdapter (Console / SMTP / SNS)"| SNS["Console / SMTP / Amazon SNS"]
    API -->|"Structured JSON Logs & Metrics"| CW["Amazon CloudWatch"]
    EB["Amazon EventBridge (Monthly Cron)"] -->|"Scheduled Trigger"| Lambda["AWS Lambda: monthly_summary.py"]
    APIGW["Amazon API Gateway (Optional)"] -->|"GET /summary"| Lambda
    Lambda -->|"Idempotent Summary & Recurring"| RDS
    Lambda -->|"Publish Digest"| SNS
```

## Implemented vs. Optional/Proposed Integrations

| Component | Status | Notes |
|---|---|---|
| FastAPI Modular Backend & Repositories | **Implemented** | Enforces ownership (`user_id`) on every query. |
| PostgreSQL + Alembic Migrations | **Implemented** | `NUMERIC(14,2)` exact monetary types & normalized FKs. |
| Local & S3 Storage Adapter | **Implemented** | Local filesystem in dev; `boto3` S3 presigned URLs in AWS mode. |
| Console, SMTP & Amazon SNS Email Adapter | **Implemented** | Console banner in dev; SMTP TLS and SNS `publish()` in production. |
| CloudWatch Structured Logging & Metrics Adapter | **Implemented** | JSON stdout logs + `CloudWatchMetricsAdapter` when `APP_MODE=aws`. |
| AWS Lambda Monthly Summary + EventBridge | **Implemented** | Handler in `backend/app/lambda_handlers/monthly_summary.py` + CFN template. |
| API Gateway HTTP API -> Lambda Summary | **Implemented (Optional CFN)** | Included in `infra/cloudformation/serverless-summary.yaml`. |
| Amazon QuickSight BI Dashboards | **Proposed / Optional** | Can connect directly to private RDS PostgreSQL via QuickSight VPC connection for executive BI reporting. |

## Why Relational PostgreSQL (RDS) Instead of DynamoDB?

1. **Financial Precision & Constraints**: PostgreSQL `NUMERIC(14,2)` guarantees exact base-10 arithmetic without IEEE-754 floating-point rounding drift, alongside `CHECK (amount > 0)` and unique budget scope constraints.
2. **ACID Transactions & Idempotency**: Recurring transaction generation (`recurring_transactions` + `transactions` + `recurring_executions` unique constraint) and category deletion reassignment require atomic multi-table transactions.
3. **Rich Analytical Queries**: Date-range filtering, multi-column sorting, pagination, month-over-month grouping, and budget aggregation map naturally to indexed relational tables.
