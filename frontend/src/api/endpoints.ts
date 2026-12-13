import { apiFetch, apiFetchBlob } from "./client";
import type {
  AnalyticsResponse,
  Budget,
  Category,
  DashboardSummary,
  NotificationItem,
  NotificationListResponse,
  PaginatedResponse,
  ReceiptDetail,
  RecurringFrequency,
  RecurringRule,
  TokenResponse,
  Transaction,
  TransactionType,
  User,
} from "../types/api";

export const authApi = {
  register: (data: {
    email: string;
    full_name: string;
    password: string;
    default_currency?: string;
    timezone?: string;
  }) => apiFetch<TokenResponse>("/auth/register", { method: "POST", body: JSON.stringify(data), skipAuth: true }),

  login: (data: { email: string; password: string }) =>
    apiFetch<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify(data), skipAuth: true }),

  logout: (refreshToken: string | null) =>
    apiFetch<{ message: string }>("/auth/logout", {
      method: "POST",
      body: JSON.stringify(refreshToken ? { refresh_token: refreshToken } : {}),
    }),

  forgotPassword: (email: string) =>
    apiFetch<{ message: string }>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
      skipAuth: true,
    }),

  resetPassword: (token: string, new_password: string) =>
    apiFetch<{ message: string }>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, new_password }),
      skipAuth: true,
    }),
};

export const userApi = {
  me: () => apiFetch<User>("/users/me"),
  updateProfile: (data: { full_name?: string; default_currency?: string; timezone?: string }) =>
    apiFetch<User>("/users/me", { method: "PATCH", body: JSON.stringify(data) }),
  changePassword: (data: { current_password: string; new_password: string }) =>
    apiFetch<{ message: string }>("/users/me/change-password", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateNotifications: (data: {
    notify_budget_warnings: boolean;
    notify_budget_exceeded: boolean;
    notify_recurring_reminders: boolean;
    email_notifications_enabled: boolean;
  }) =>
    apiFetch<User>("/users/me/notifications", { method: "PUT", body: JSON.stringify(data) }),
};

export const dashboardApi = {
  summary: (params: { period: string; start_date?: string; end_date?: string }) => {
    const qs = new URLSearchParams({ period: params.period });
    if (params.start_date) qs.set("start_date", params.start_date);
    if (params.end_date) qs.set("end_date", params.end_date);
    return apiFetch<DashboardSummary>(`/dashboard/summary?${qs.toString()}`);
  },
};

export const transactionApi = {
  list: (params: {
    search?: string;
    type?: string;
    category_id?: string;
    start_date?: string;
    end_date?: string;
    sort_by?: string;
    sort_order?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    });
    return apiFetch<PaginatedResponse<Transaction>>(`/transactions?${qs.toString()}`);
  },

  get: (id: string) => apiFetch<Transaction>(`/transactions/${id}`),

  create: (data: {
    title: string;
    amount: string;
    type: TransactionType;
    category_id: string;
    transaction_date: string;
    payment_method: string;
    notes?: string | null;
  }) => apiFetch<Transaction>("/transactions", { method: "POST", body: JSON.stringify(data) }),

  update: (
    id: string,
    data: {
      title?: string;
      amount?: string;
      type?: TransactionType;
      category_id?: string;
      transaction_date?: string;
      payment_method?: string;
      notes?: string | null;
    }
  ) => apiFetch<Transaction>(`/transactions/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  delete: (id: string) =>
    apiFetch<{ message: string }>(`/transactions/${id}`, { method: "DELETE" }),
};

export const categoryApi = {
  list: (type?: TransactionType) => {
    const qs = type ? `?type=${type}` : "";
    return apiFetch<Category[]>(`/categories${qs}`);
  },
  create: (data: { name: string; type: TransactionType; color: string; icon: string }) =>
    apiFetch<Category>("/categories", { method: "POST", body: JSON.stringify(data) }),
  update: (id: string, data: { name?: string; color?: string; icon?: string }) =>
    apiFetch<Category>(`/categories/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (id: string, reassignToId?: string) => {
    const qs = reassignToId ? `?reassign_to_category_id=${encodeURIComponent(reassignToId)}` : "";
    return apiFetch<{ message: string }>(`/categories/${id}${qs}`, { method: "DELETE" });
  },
};

export const budgetApi = {
  list: (month?: string) => {
    const qs = month ? `?month=${encodeURIComponent(month)}` : "";
    return apiFetch<Budget[]>(`/budgets${qs}`);
  },
  create: (data: {
    month: string;
    is_overall: boolean;
    category_id?: string | null;
    amount_limit: string;
    warning_threshold_pct: number;
    critical_threshold_pct: number;
    notes?: string | null;
  }) => apiFetch<Budget>("/budgets", { method: "POST", body: JSON.stringify(data) }),
  update: (
    id: string,
    data: {
      amount_limit?: string;
      warning_threshold_pct?: number;
      critical_threshold_pct?: number;
      notes?: string | null;
    }
  ) => apiFetch<Budget>(`/budgets/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (id: string) => apiFetch<{ message: string }>(`/budgets/${id}`, { method: "DELETE" }),
};

export const analyticsApi = {
  get: (start_date?: string, end_date?: string) => {
    const qs = new URLSearchParams();
    if (start_date) qs.set("start_date", start_date);
    if (end_date) qs.set("end_date", end_date);
    return apiFetch<AnalyticsResponse>(`/analytics?${qs.toString()}`);
  },
  downloadCsv: (start_date?: string, end_date?: string) => {
    const qs = new URLSearchParams();
    if (start_date) qs.set("start_date", start_date);
    if (end_date) qs.set("end_date", end_date);
    return apiFetchBlob(`/analytics/export/csv?${qs.toString()}`);
  },
  downloadPdf: (start_date?: string, end_date?: string) => {
    const qs = new URLSearchParams();
    if (start_date) qs.set("start_date", start_date);
    if (end_date) qs.set("end_date", end_date);
    return apiFetchBlob(`/analytics/export/pdf?${qs.toString()}`);
  },
};

export const receiptApi = {
  list: (txId: string) => apiFetch<ReceiptDetail[]>(`/transactions/${txId}/receipts`),
  upload: (txId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<ReceiptDetail>(`/transactions/${txId}/receipts`, {
      method: "POST",
      body: fd,
    });
  },
  downloadBlob: (receiptId: string, inline = false) =>
    apiFetchBlob(`/receipts/${receiptId}/download?inline=${inline}`),
  delete: (receiptId: string) =>
    apiFetch<{ message: string }>(`/receipts/${receiptId}`, { method: "DELETE" }),
};

export const recurringApi = {
  list: () => apiFetch<RecurringRule[]>("/recurring"),
  create: (data: {
    title: string;
    amount: string;
    type: TransactionType;
    category_id: string;
    frequency: RecurringFrequency;
    start_date: string;
    end_date?: string | null;
    payment_method: string;
    description?: string | null;
  }) => apiFetch<RecurringRule>("/recurring", { method: "POST", body: JSON.stringify(data) }),
  update: (
    id: string,
    data: {
      title?: string;
      amount?: string;
      category_id?: string;
      frequency?: RecurringFrequency;
      end_date?: string | null;
      payment_method?: string;
      description?: string | null;
    }
  ) => apiFetch<RecurringRule>(`/recurring/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  pause: (id: string) => apiFetch<RecurringRule>(`/recurring/${id}/pause`, { method: "POST" }),
  resume: (id: string) => apiFetch<RecurringRule>(`/recurring/${id}/resume`, { method: "POST" }),
  cancel: (id: string) => apiFetch<RecurringRule>(`/recurring/${id}/cancel`, { method: "POST" }),
  processDue: () =>
    apiFetch<{ processed_count: number; generated_transaction_ids: string[] }>(
      "/recurring/process",
      { method: "POST" }
    ),
};

export const notificationApi = {
  list: (unreadOnly = false) =>
    apiFetch<NotificationListResponse>(`/notifications?unread_only=${unreadOnly}`),
  markRead: (id: string) =>
    apiFetch<NotificationItem>(`/notifications/${id}/read`, { method: "POST" }),
  markAllRead: () => apiFetch<{ message: string }>("/notifications/read-all", { method: "POST" }),
};
