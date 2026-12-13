# SmartSpend Database Schema

All monetary columns use PostgreSQL `NUMERIC(14, 2)` and all primary keys use UUIDs.

## Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o{ refresh_tokens : has
    users ||--o{ password_reset_tokens : requests
    users ||--o{ categories : owns
    users ||--o{ transactions : records
    users ||--o{ budgets : configures
    users ||--o{ receipts : uploads
    users ||--o{ notifications : receives
    users ||--o{ recurring_transactions : schedules

    categories ||--o{ transactions : classifies
    categories ||--o{ budget_categories : tracks
    categories ||--o{ recurring_transactions : classifies

    budgets ||--o{ budget_categories : allocates
    transactions ||--o{ receipts : attaches
    recurring_transactions ||--o{ transactions : generates
    recurring_transactions ||--o{ recurring_executions : logs
```

## Tables & Key Constraints

1. **`users`**: Core identity, Argon2id `password_hash`, `default_currency` (`INR`), `timezone` (`Asia/Kolkata`), `is_demo` flag, and notification preferences.
2. **`refresh_tokens`**: SHA-256 `token_hash`, `expires_at`, `revoked` flag for rotating refresh sessions.
3. **`password_reset_tokens`**: SHA-256 `token_hash`, `expires_at`, `used_at` for single-use timed password resets.
4. **`categories`**: `user_id` (nullable for system defaults), `is_system_default`, `type` (`income` | `expense`), `color`, `icon`. Unique `(user_id, name, type)`.
5. **`transactions`**: `user_id`, `category_id`, `recurring_transaction_id`, `title`, `amount NUMERIC(14,2)`, `type`, `transaction_date`, `payment_method`, `notes`. Indexed on `(user_id, transaction_date)`, `(user_id, category_id)`, `(user_id, type, transaction_date)`.
6. **`budgets` & `budget_categories`**: Monthly overall (`scope_key = 'OVERALL'`) or category-specific (`scope_key = 'CAT:<uuid>'`) budgets with `UNIQUE(user_id, month_date, scope_key)` and `UNIQUE(user_id, month_date, category_id)` preventing duplicates.
7. **`receipts`**: `user_id`, `transaction_id`, sanitized `original_filename`, UUID `storage_key`, `storage_backend` (`local` | `s3`), `mime_type`, `file_size_bytes`.
8. **`recurring_transactions` & `recurring_executions`**: Frequency (`weekly` | `monthly` | `yearly`), `next_run_date`, `status` (`active` | `paused` | `cancelled`). `recurring_executions` enforces `UNIQUE(recurring_transaction_id, occurrence_date)` to guarantee idempotent execution.
9. **`notifications`**: In-app alerts with `is_read`, `read_at`, and `dedup_key` to prevent repeated alerts for the same budget threshold in the same month.
