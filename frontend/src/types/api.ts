export type TransactionType = "income" | "expense";
export type RecurringFrequency = "weekly" | "monthly" | "yearly";
export type RecurringStatus = "active" | "paused" | "cancelled";

export interface User {
  id: string;
  email: string;
  full_name: string;
  default_currency: string;
  timezone: string;
  is_active: boolean;
  is_demo: boolean;
  notify_budget_warnings: boolean;
  notify_budget_exceeded: boolean;
  notify_recurring_reminders: boolean;
  email_notifications_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Category {
  id: string;
  user_id: string | null;
  name: string;
  type: TransactionType;
  color: string;
  icon: string;
  is_system_default: boolean;
  transaction_count: number;
  created_at: string;
  updated_at: string;
}

export interface ReceiptSummary {
  id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  created_at: string;
}

export interface ReceiptDetail extends ReceiptSummary {
  transaction_id: string;
  storage_backend: string;
  download_url: string;
  presigned_url: string | null;
}

export interface Transaction {
  id: string;
  user_id: string;
  category_id: string;
  category_name: string;
  category_color: string;
  recurring_transaction_id: string | null;
  title: string;
  amount: string;
  type: TransactionType;
  transaction_date: string;
  payment_method: string;
  notes: string | null;
  receipts: ReceiptSummary[];
  created_at: string;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Budget {
  id: string;
  month: string;
  month_date: string;
  is_overall: boolean;
  category_id: string | null;
  category_name: string | null;
  category_color: string | null;
  amount_limit: string;
  spent_amount: string;
  remaining_amount: string;
  percentage_used: string;
  warning_threshold_pct: number;
  critical_threshold_pct: number;
  status: "on_track" | "warning" | "exceeded";
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface CategoryBreakdownItem {
  category_id: string;
  category_name: string;
  color: string;
  amount: string;
  percentage: string;
}

export interface MonthlyComparisonPoint {
  month: string;
  label: string;
  income: string;
  expense: string;
  savings: string;
}

export interface DashboardSummary {
  period: string;
  start_date: string;
  end_date: string;
  currency: string;
  current_balance: string;
  total_income: string;
  total_expenses: string;
  net_savings: string;
  savings_rate_pct: string;
  overall_budget_limit: string | null;
  overall_budget_spent: string;
  overall_budget_usage_pct: string;
  comparison: {
    income_change_pct: string | null;
    expense_change_pct: string | null;
    savings_change_pct: string | null;
  };
  income_vs_expense: MonthlyComparisonPoint[];
  category_expenses: CategoryBreakdownItem[];
  monthly_spending_trend: MonthlyComparisonPoint[];
  budgets: Budget[];
  recent_transactions: Transaction[];
  has_any_transactions: boolean;
}

export interface AnalyticsResponse {
  start_date: string;
  end_date: string;
  currency: string;
  total_income: string;
  total_expenses: string;
  net_savings: string;
  monthly_series: MonthlyComparisonPoint[];
  yearly_trend: MonthlyComparisonPoint[];
  category_distribution: CategoryBreakdownItem[];
  top_spending_categories: {
    category_id: string;
    category_name: string;
    color: string;
    amount: string;
    transaction_count: number;
    share_pct: string;
  }[];
  budget_utilization: {
    budget_id: string;
    label: string;
    month: string;
    allocated: string;
    spent: string;
    remaining: string;
    utilization_pct: string;
    status: string;
  }[];
  insights: {
    highest_expense_category: string | null;
    highest_expense_amount: string;
    month_over_month_expense_change_pct: string | null;
    average_monthly_savings: string;
    savings_trend: string;
    total_transactions_in_range: number;
  };
}

export interface RecurringRule {
  id: string;
  user_id: string;
  category_id: string;
  category_name: string;
  category_color: string;
  title: string;
  amount: string;
  type: TransactionType;
  frequency: RecurringFrequency;
  start_date: string;
  end_date: string | null;
  next_run_date: string;
  last_run_at: string | null;
  payment_method: string;
  description: string | null;
  status: RecurringStatus;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  items: NotificationItem[];
  unread_count: number;
  total: number;
}
