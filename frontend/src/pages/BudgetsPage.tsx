import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertTriangle, Edit2, PiggyBank, Plus, Trash2 } from "lucide-react";
import { budgetApi, categoryApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Budget } from "../types/api";
import { currentMonthKey, formatCurrency } from "../utils/format";
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Modal,
  Skeleton,
} from "../components/ui/Primitives";

const budgetSchema = z.object({
  month: z.string().regex(/^\d{4}-\d{2}$/, "Valid YYYY-MM required"),
  scope: z.string().min(1),
  amount_limit: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid positive amount")
    .refine((v) => Number(v) > 0, "Limit must be positive"),
  warning_threshold_pct: z.coerce.number().int().min(1).max(100),
  critical_threshold_pct: z.coerce.number().int().min(1).max(200),
  notes: z.string().max(500).optional(),
});

type BudgetForm = z.infer<typeof budgetSchema>;

export function BudgetsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();

  const [month, setMonth] = useState(currentMonthKey());
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Budget | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Budget | null>(null);

  const { data: budgets = [], isLoading } = useQuery({
    queryKey: ["budgets", month],
    queryFn: () => budgetApi.list(month),
  });

  const { data: expenseCategories = [] } = useQuery({
    queryKey: ["categories", "expense"],
    queryFn: () => categoryApi.list("expense"),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<BudgetForm>({
    resolver: zodResolver(budgetSchema),
    defaultValues: {
      month,
      scope: "OVERALL",
      amount_limit: "",
      warning_threshold_pct: 80,
      critical_threshold_pct: 100,
      notes: "",
    },
  });

  const openCreate = () => {
    setEditing(null);
    reset({
      month,
      scope: "OVERALL",
      amount_limit: "",
      warning_threshold_pct: 80,
      critical_threshold_pct: 100,
      notes: "",
    });
    setFormOpen(true);
  };

  const openEdit = (b: Budget) => {
    setEditing(b);
    reset({
      month: b.month,
      scope: b.is_overall ? "OVERALL" : b.category_id || "",
      amount_limit: b.amount_limit,
      warning_threshold_pct: b.warning_threshold_pct,
      critical_threshold_pct: b.critical_threshold_pct,
      notes: b.notes || "",
    });
    setFormOpen(true);
  };

  const saveMutation = useMutation({
    mutationFn: (v: BudgetForm) =>
      editing
        ? budgetApi.update(editing.id, {
            amount_limit: v.amount_limit,
            warning_threshold_pct: v.warning_threshold_pct,
            critical_threshold_pct: v.critical_threshold_pct,
            notes: v.notes || null,
          })
        : budgetApi.create({
            month: v.month,
            is_overall: v.scope === "OVERALL",
            category_id: v.scope === "OVERALL" ? null : v.scope,
            amount_limit: v.amount_limit,
            warning_threshold_pct: v.warning_threshold_pct,
            critical_threshold_pct: v.critical_threshold_pct,
            notes: v.notes || null,
          }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      showToast(editing ? "Budget updated." : "Budget created.");
      setFormOpen(false);
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Could not save budget.", "error");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => budgetApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      showToast("Budget deleted.");
      setDeleteTarget(null);
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Could not delete budget.", "error");
    },
  });

  const currency = user?.default_currency || "INR";

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <label htmlFor="budget-month" className="text-sm font-medium text-slate-600 dark:text-slate-300">
            Budget Month:
          </label>
          <input
            id="budget-month"
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-navy-900 dark:text-white"
          />
        </div>
        <Button onClick={openCreate}>
          <Plus className="h-4 w-4" />
          New Budget
        </Button>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2].map((i) => (
            <Card key={i} className="p-5">
              <Skeleton className="h-6 w-40" />
              <Skeleton className="mt-4 h-3 w-full" />
            </Card>
          ))}
        </div>
      ) : budgets.length === 0 ? (
        <EmptyState
          icon={<PiggyBank className="h-7 w-7" />}
          title={`No budgets for ${month}`}
          description="Set an overall monthly spending limit or category-specific budgets with 80% and 100% alert thresholds."
          action={<Button onClick={openCreate}>Create Monthly Budget</Button>}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {budgets.map((b) => {
            const pct = Number(b.percentage_used);
            const remainingNum = Number(b.remaining_amount);
            return (
              <Card key={b.id} className="p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      {!b.is_overall && b.category_color && (
                        <span
                          className="h-3 w-3 rounded-full"
                          style={{ backgroundColor: b.category_color }}
                        />
                      )}
                      <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                        {b.is_overall ? "Overall Monthly Budget" : b.category_name}
                      </h3>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      Alerts at {b.warning_threshold_pct}% & {b.critical_threshold_pct}%
                    </p>
                  </div>

                  <div className="flex items-center gap-1">
                    <Badge
                      variant={
                        b.status === "exceeded"
                          ? "danger"
                          : b.status === "warning"
                          ? "warning"
                          : "success"
                      }
                    >
                      {b.status === "exceeded"
                        ? "Exceeded"
                        : b.status === "warning"
                        ? "Near Limit"
                        : "On Track"}
                    </Badge>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => openEdit(b)}
                      aria-label="Edit budget"
                    >
                      <Edit2 className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setDeleteTarget(b)}
                      aria-label="Delete budget"
                    >
                      <Trash2 className="h-4 w-4 text-rose-500" />
                    </Button>
                  </div>
                </div>

                <div className="mt-4">
                  <div className="mb-1.5 flex justify-between text-xs font-medium tabular-nums">
                    <span>Spent: {formatCurrency(b.spent_amount, currency)}</span>
                    <span>Limit: {formatCurrency(b.amount_limit, currency)}</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100 dark:bg-navy-800">
                    <div
                      className={`h-full rounded-full transition-all ${
                        b.status === "exceeded"
                          ? "bg-rose-500"
                          : b.status === "warning"
                          ? "bg-amber-500"
                          : "bg-emerald-500"
                      }`}
                      style={{ width: `${Math.min(100, pct)}%` }}
                    />
                  </div>
                  <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                    <span className="tabular-nums">{b.percentage_used}% used</span>
                    <span
                      className={`tabular-nums font-medium ${
                        remainingNum < 0 ? "text-rose-600" : "text-emerald-600"
                      }`}
                    >
                      {remainingNum < 0
                        ? `Over by ${formatCurrency(Math.abs(remainingNum), currency)}`
                        : `Remaining: ${formatCurrency(b.remaining_amount, currency)}`}
                    </span>
                  </div>
                </div>

                {b.status !== "on_track" && (
                  <div
                    className={`mt-3 flex items-center gap-2 rounded-lg px-3 py-2 text-xs ${
                      b.status === "exceeded"
                        ? "bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300"
                        : "bg-amber-50 text-amber-800 dark:bg-amber-950/50 dark:text-amber-300"
                    }`}
                  >
                    <AlertTriangle className="h-4 w-4 shrink-0" />
                    <span>
                      {b.status === "exceeded"
                        ? "Budget limit exceeded for this period."
                        : "Spending has crossed your warning threshold."}
                    </span>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editing ? "Edit Budget" : "Create Monthly Budget"}
      >
        <form onSubmit={handleSubmit((v) => saveMutation.mutate(v))} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="b-month" className="mb-1 block text-sm font-medium">
                Month
              </label>
              <input
                id="b-month"
                type="month"
                disabled={Boolean(editing)}
                {...register("month")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
            <div>
              <label htmlFor="b-scope" className="mb-1 block text-sm font-medium">
                Budget Scope
              </label>
              <select
                id="b-scope"
                disabled={Boolean(editing)}
                {...register("scope")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:opacity-60 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="OVERALL">Overall Monthly Budget</option>
                {expenseCategories.map((c) => (
                  <option key={c.id} value={c.id}>
                    Category: {c.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="b-limit" className="mb-1 block text-sm font-medium">
              Allocated Limit ({currency})
            </label>
            <input
              id="b-limit"
              type="text"
              inputMode="decimal"
              {...register("amount_limit")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              placeholder="15000.00"
            />
            {errors.amount_limit && (
              <p className="mt-1 text-xs text-rose-600">{errors.amount_limit.message}</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="b-warn" className="mb-1 block text-sm font-medium">
                Warning (%)
              </label>
              <input
                id="b-warn"
                type="number"
                {...register("warning_threshold_pct")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
            <div>
              <label htmlFor="b-crit" className="mb-1 block text-sm font-medium">
                Exceeded (%)
              </label>
              <input
                id="b-crit"
                type="number"
                {...register("critical_threshold_pct")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3">
            <Button type="button" variant="secondary" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              {editing ? "Save Changes" : "Create Budget"}
            </Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        loading={deleteMutation.isPending}
        title="Delete Budget"
        message="Remove this budget? Existing transactions will not be affected."
      />
    </div>
  );
}
