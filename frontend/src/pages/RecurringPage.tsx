import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Edit2, Pause, Play, Plus, RefreshCw, Repeat, XCircle } from "lucide-react";
import { categoryApi, recurringApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { RecurringRule } from "../types/api";
import { formatCurrency, formatDate, todayIsoDate } from "../utils/format";
import { Badge, Button, Card, EmptyState, Modal, Skeleton } from "../components/ui/Primitives";

const recSchema = z.object({
  title: z.string().min(1, "Title is required").max(140),
  amount: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Valid positive amount required")
    .refine((v) => Number(v) > 0, "Amount must be positive"),
  type: z.enum(["expense", "income"]),
  category_id: z.string().min(1, "Select a category"),
  frequency: z.enum(["weekly", "monthly", "yearly"]),
  start_date: z.string().min(1, "Start date is required"),
  end_date: z.string().optional(),
  payment_method: z.string().min(1),
  description: z.string().max(1000).optional(),
});

type RecForm = z.infer<typeof recSchema>;

export function RecurringPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<RecurringRule | null>(null);

  const { data: rules = [], isLoading } = useQuery({
    queryKey: ["recurring"],
    queryFn: () => recurringApi.list(),
  });

  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: () => categoryApi.list(),
  });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<RecForm>({
    resolver: zodResolver(recSchema),
    defaultValues: {
      title: "",
      amount: "",
      type: "expense",
      category_id: "",
      frequency: "monthly",
      start_date: todayIsoDate(),
      end_date: "",
      payment_method: "Auto-Debit",
      description: "",
    },
  });

  const selectedType = watch("type");
  const filteredCats = categories.filter((c) => c.type === selectedType);

  const openCreate = () => {
    setEditing(null);
    const firstExp = categories.find((c) => c.type === "expense")?.id || "";
    reset({
      title: "",
      amount: "",
      type: "expense",
      category_id: firstExp,
      frequency: "monthly",
      start_date: todayIsoDate(),
      end_date: "",
      payment_method: "Auto-Debit",
      description: "",
    });
    setFormOpen(true);
  };

  const openEdit = (rule: RecurringRule) => {
    setEditing(rule);
    reset({
      title: rule.title,
      amount: rule.amount,
      type: rule.type,
      category_id: rule.category_id,
      frequency: rule.frequency,
      start_date: rule.start_date,
      end_date: rule.end_date || "",
      payment_method: rule.payment_method,
      description: rule.description || "",
    });
    setFormOpen(true);
  };

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["recurring"] });
    queryClient.invalidateQueries({ queryKey: ["transactions"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["budgets"] });
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  const saveMutation = useMutation({
    mutationFn: (v: RecForm) =>
      editing
        ? recurringApi.update(editing.id, {
            title: v.title,
            amount: v.amount,
            category_id: v.category_id,
            frequency: v.frequency,
            end_date: v.end_date || null,
            payment_method: v.payment_method,
            description: v.description || null,
          })
        : recurringApi.create({
            ...v,
            end_date: v.end_date || null,
            description: v.description || null,
          }),
    onSuccess: () => {
      invalidateAll();
      showToast(editing ? "Recurring rule updated." : "Recurring rule created.");
      setFormOpen(false);
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to save rule.", "error");
    },
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "pause" | "resume" | "cancel" }) => {
      if (action === "pause") return recurringApi.pause(id);
      if (action === "resume") return recurringApi.resume(id);
      return recurringApi.cancel(id);
    },
    onSuccess: () => {
      invalidateAll();
      showToast("Recurring rule status updated.");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Action failed.", "error");
    },
  });

  const processMutation = useMutation({
    mutationFn: () => recurringApi.processDue(),
    onSuccess: (res) => {
      invalidateAll();
      showToast(
        res.processed_count > 0
          ? `Processed ${res.processed_count} due recurring transaction(s).`
          : "No due recurring transactions to process right now."
      );
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Processing failed.", "error");
    },
  });

  const currency = user?.default_currency || "INR";

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Automate scheduled salaries, rent, and subscriptions with duplicate-safe execution.
        </p>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            loading={processMutation.isPending}
            onClick={() => processMutation.mutate()}
          >
            <RefreshCw className="h-4 w-4" />
            Run Due Rules Now
          </Button>
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" />
            New Recurring Rule
          </Button>
        </div>
      </div>

      {isLoading ? (
        <Card className="p-6 space-y-3">
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-12 w-full" />
        </Card>
      ) : rules.length === 0 ? (
        <EmptyState
          icon={<Repeat className="h-7 w-7" />}
          title="No recurring schedules"
          description="Set up weekly, monthly, or yearly schedules for rent, salary, or utility bills."
          action={<Button onClick={openCreate}>Create Recurring Schedule</Button>}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {rules.map((r) => (
            <Card key={r.id} className="p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className="h-3 w-3 rounded-full"
                      style={{ backgroundColor: r.category_color }}
                    />
                    <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                      {r.title}
                    </h3>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {r.category_name} • {r.frequency} • {r.payment_method}
                  </p>
                </div>
                <Badge
                  variant={
                    r.status === "active"
                      ? "success"
                      : r.status === "paused"
                      ? "warning"
                      : "neutral"
                  }
                >
                  {r.status}
                </Badge>
              </div>

              <div className="mt-4 flex items-baseline justify-between">
                <span
                  className={`text-xl font-bold tabular-nums ${
                    r.type === "income"
                      ? "text-emerald-600 dark:text-emerald-400"
                      : "text-slate-900 dark:text-white"
                  }`}
                >
                  {r.type === "income" ? "+" : "-"}
                  {formatCurrency(r.amount, currency)}
                </span>
                <span className="text-xs text-slate-500">
                  Next run: <strong>{formatDate(r.next_run_date)}</strong>
                </span>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                {r.status !== "cancelled" && (
                  <Button variant="secondary" size="sm" onClick={() => openEdit(r)}>
                    <Edit2 className="h-3.5 w-3.5" />
                    Edit
                  </Button>
                )}
                {r.status === "active" && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => actionMutation.mutate({ id: r.id, action: "pause" })}
                  >
                    <Pause className="h-3.5 w-3.5" />
                    Pause
                  </Button>
                )}
                {r.status === "paused" && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => actionMutation.mutate({ id: r.id, action: "resume" })}
                  >
                    <Play className="h-3.5 w-3.5" />
                    Resume
                  </Button>
                )}
                {r.status !== "cancelled" && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => actionMutation.mutate({ id: r.id, action: "cancel" })}
                    className="text-rose-600"
                  >
                    <XCircle className="h-3.5 w-3.5" />
                    Cancel
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editing ? "Edit Recurring Rule" : "New Recurring Transaction"}
      >
        <form onSubmit={handleSubmit((v) => saveMutation.mutate(v))} className="space-y-4">
          <div>
            <label htmlFor="rec-title" className="mb-1 block text-sm font-medium">
              Title
            </label>
            <input
              id="rec-title"
              type="text"
              {...register("title")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              placeholder="Monthly Rent"
            />
            {errors.title && <p className="mt-1 text-xs text-rose-600">{errors.title.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="rec-type" className="mb-1 block text-sm font-medium">
                Type
              </label>
              <select
                id="rec-type"
                disabled={Boolean(editing)}
                {...register("type")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="expense">Expense</option>
                <option value="income">Income</option>
              </select>
            </div>
            <div>
              <label htmlFor="rec-freq" className="mb-1 block text-sm font-medium">
                Frequency
              </label>
              <select
                id="rec-freq"
                {...register("frequency")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
                <option value="yearly">Yearly</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="rec-amt" className="mb-1 block text-sm font-medium">
                Amount ({currency})
              </label>
              <input
                id="rec-amt"
                type="text"
                inputMode="decimal"
                {...register("amount")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
              {errors.amount && <p className="mt-1 text-xs text-rose-600">{errors.amount.message}</p>}
            </div>
            <div>
              <label htmlFor="rec-cat" className="mb-1 block text-sm font-medium">
                Category
              </label>
              <select
                id="rec-cat"
                {...register("category_id")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                {filteredCats.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="rec-start" className="mb-1 block text-sm font-medium">
                Start Date
              </label>
              <input
                id="rec-start"
                type="date"
                disabled={Boolean(editing)}
                {...register("start_date")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
            <div>
              <label htmlFor="rec-end" className="mb-1 block text-sm font-medium">
                End Date (optional)
              </label>
              <input
                id="rec-end"
                type="date"
                {...register("end_date")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3">
            <Button type="button" variant="secondary" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              {editing ? "Save Changes" : "Create Schedule"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
