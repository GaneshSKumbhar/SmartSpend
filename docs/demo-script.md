# SmartSpend Demo Walkthrough Script

1. **Start the Stack**:
   ```bash
   docker compose up --build -d
   docker compose exec backend python -m app.db.seed --demo
   ```
2. **Landing & Authentication**:
   - Visit `http://localhost:3000` to view the landing page.
   - Click **Log in** and click **Fill Demo** (`demo@smartspend.app` / `DemoUser@2026`).
3. **Personalized Dashboard**:
   - Inspect current balance, period income, expenses, net savings, and budget progress.
   - Switch between **This Month**, **Last Month**, and **This Year** to observe real period comparisons.
4. **Transactions & Receipts**:
   - Navigate to **Transactions**, filter by category or search term, click **New Transaction** to log an expense, and open its **Details** modal to attach a PNG/PDF receipt, preview, and download it.
5. **Budgets & Threshold Alerts**:
   - Visit **Budgets** to inspect the `warning` (80%+) and `exceeded` (100%+) status badges, then check the **Notifications** bell for triggered threshold alerts.
6. **Analytics & Exports**:
   - Open **Analytics & Reports** to review monthly/yearly Recharts visualizations and download **Export CSV** and **Export PDF Report**.
7. **Recurring Automation**:
   - Open **Recurring**, create a weekly/monthly schedule starting today, and click **Run Due Rules Now** to verify generation and duplicate-safe idempotency.
8. **Clean Real User Isolation**:
   - Sign out and **Register** a brand-new account. Verify the dashboard displays the clean first-use empty state with zero fabricated transactions.
