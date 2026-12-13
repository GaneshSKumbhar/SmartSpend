# SmartSpend API Guide

Base URL: `/api/v1`  
Interactive OpenAPI Docs: `/docs` (Swagger UI) and `/redoc`.

## Authentication & Users
- `POST /api/v1/auth/register` — Create account and return JWT access + refresh tokens.
- `POST /api/v1/auth/login` — Authenticate with email and password.
- `POST /api/v1/auth/refresh` — Rotate refresh token and issue fresh access token.
- `POST /api/v1/auth/logout` — Revoke current refresh token (or all sessions).
- `POST /api/v1/auth/forgot-password` — Generate single-use 30-min reset token (printed to backend console in local mode).
- `POST /api/v1/auth/reset-password` — Consume reset token and update password.
- `GET /api/v1/users/me` — Fetch authenticated user profile.
- `PATCH /api/v1/users/me` — Update `full_name`, `default_currency`, `timezone`.
- `POST /api/v1/users/me/change-password` — Change password with current password verification.
- `PUT /api/v1/users/me/notifications` — Update notification preferences.

## Financial Resources (All Authenticated & Ownership-Enforced)
- `GET /api/v1/dashboard/summary?period=current_month|previous_month|year|custom&start_date=...&end_date=...`
- `GET|POST /api/v1/transactions` (supports `search`, `type`, `category_id`, `start_date`, `end_date`, `sort_by`, `sort_order`, `page`, `page_size`)
- `GET|PUT|DELETE /api/v1/transactions/{id}`
- `GET|POST /api/v1/categories`, `PATCH|DELETE /api/v1/categories/{id}?reassign_to_category_id=...`
- `GET|POST /api/v1/budgets`, `PATCH|DELETE /api/v1/budgets/{id}`
- `GET /api/v1/analytics?start_date=...&end_date=...`
- `GET /api/v1/analytics/export/csv` & `GET /api/v1/analytics/export/pdf`
- `POST|GET /api/v1/transactions/{id}/receipts`, `POST .../receipts/presign`, `GET /api/v1/receipts/{id}/download`, `DELETE /api/v1/receipts/{id}`
- `GET|POST /api/v1/recurring`, `PATCH /api/v1/recurring/{id}`, `POST .../pause|resume|cancel`, `POST /api/v1/recurring/process`
- `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all`
- `GET /api/v1/health`, `GET /api/v1/health/ready`
