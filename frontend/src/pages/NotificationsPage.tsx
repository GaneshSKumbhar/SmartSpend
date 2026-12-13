import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, CheckCheck } from "lucide-react";
import { notificationApi, userApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/format";
import { Badge, Button, Card, EmptyState } from "../components/ui/Primitives";

export function NotificationsPage() {
  const { user, setUserDirect } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const [unreadOnly, setUnreadOnly] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["notifications", unreadOnly],
    queryFn: () => notificationApi.list(unreadOnly),
  });

  const markReadMutation = useMutation({
    mutationFn: (id: string) => notificationApi.markRead(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    },
  });

  const markAllMutation = useMutation({
    mutationFn: () => notificationApi.markAllRead(),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      showToast(res.message);
    },
  });

  const prefsMutation = useMutation({
    mutationFn: (prefs: {
      notify_budget_warnings: boolean;
      notify_budget_exceeded: boolean;
      notify_recurring_reminders: boolean;
      email_notifications_enabled: boolean;
    }) => userApi.updateNotifications(prefs),
    onSuccess: (updated) => {
      setUserDirect(updated);
      showToast("Notification preferences saved.");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to save preferences.", "error");
    },
  });

  const togglePref = (
    key:
      | "notify_budget_warnings"
      | "notify_budget_exceeded"
      | "notify_recurring_reminders"
      | "email_notifications_enabled"
  ) => {
    if (!user) return;
    prefsMutation.mutate({
      notify_budget_warnings: user.notify_budget_warnings,
      notify_budget_exceeded: user.notify_budget_exceeded,
      notify_recurring_reminders: user.notify_recurring_reminders,
      email_notifications_enabled: user.email_notifications_enabled,
      [key]: !user[key],
    });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="space-y-4 lg:col-span-2">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setUnreadOnly(false)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                !unreadOnly
                  ? "bg-navy-900 text-white dark:bg-teal-600"
                  : "border border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-navy-900 dark:text-slate-300"
              }`}
            >
              All ({data?.total ?? 0})
            </button>
            <button
              type="button"
              onClick={() => setUnreadOnly(true)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                unreadOnly
                  ? "bg-navy-900 text-white dark:bg-teal-600"
                  : "border border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-navy-900 dark:text-slate-300"
              }`}
            >
              Unread ({data?.unread_count ?? 0})
            </button>
          </div>
          {(data?.unread_count ?? 0) > 0 && (
            <Button
              variant="secondary"
              size="sm"
              loading={markAllMutation.isPending}
              onClick={() => markAllMutation.mutate()}
            >
              <CheckCheck className="h-4 w-4" />
              Mark All Read
            </Button>
          )}
        </div>

        {isLoading ? (
          <Card className="p-8 text-center text-sm text-slate-500">Loading notifications...</Card>
        ) : !data || data.items.length === 0 ? (
          <EmptyState
            icon={<Bell className="h-6 w-6" />}
            title="You're all caught up"
            description="Budget warnings, exceeded alerts, and recurring reminders will appear here."
          />
        ) : (
          <div className="space-y-3">
            {data.items.map((n) => (
              <Card
                key={n.id}
                className={`p-4 ${
                  !n.is_read ? "border-l-4 border-l-teal-500" : "opacity-80"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          n.notification_type === "budget_exceeded"
                            ? "danger"
                            : n.notification_type === "budget_warning"
                            ? "warning"
                            : "teal"
                        }
                      >
                        {n.notification_type.replace("_", " ")}
                      </Badge>
                      <span className="text-xs text-slate-400">{formatDate(n.created_at)}</span>
                    </div>
                    <h3 className="mt-1.5 text-sm font-semibold text-slate-900 dark:text-white">
                      {n.title}
                    </h3>
                    <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{n.message}</p>
                  </div>
                  {!n.is_read && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => markReadMutation.mutate(n.id)}
                      aria-label="Mark as read"
                    >
                      <Check className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Preferences Panel */}
      <Card className="h-fit p-5">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Notification Settings
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Choose which financial alerts are delivered to your account.
        </p>

        <div className="mt-4 space-y-4">
          {[
            {
              key: "notify_budget_warnings" as const,
              label: "Budget Threshold Warnings",
              desc: "Alert when spending hits 80% (or custom warning %).",
            },
            {
              key: "notify_budget_exceeded" as const,
              label: "Budget Exceeded Alerts",
              desc: "Alert when a budget reaches or exceeds 100%.",
            },
            {
              key: "notify_recurring_reminders" as const,
              label: "Recurring Execution Alerts",
              desc: "Notify when recurring rules record transactions.",
            },
            {
              key: "email_notifications_enabled" as const,
              label: "Email / SNS Delivery",
              desc: "Send alerts via configured SMTP or Amazon SNS provider.",
            },
          ].map((item) => (
            <label
              key={item.key}
              className="flex cursor-pointer items-start justify-between gap-3 rounded-lg border border-slate-200 p-3 dark:border-slate-800"
            >
              <div>
                <p className="text-sm font-medium text-slate-800 dark:text-slate-200">
                  {item.label}
                </p>
                <p className="text-xs text-slate-500">{item.desc}</p>
              </div>
              <input
                type="checkbox"
                checked={Boolean(user?.[item.key])}
                onChange={() => togglePref(item.key)}
                className="mt-1 h-4 w-4 accent-teal-600"
              />
            </label>
          ))}
        </div>
      </Card>
    </div>
  );
}
