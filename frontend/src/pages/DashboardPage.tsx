import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowDownRight,
  ArrowUpRight,
  PiggyBank,
  Plus,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { dashboardApi } from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import type { TransactionType } from "../types/api";
import { formatCurrency, formatDate } from "../utils/format";
import { Badge, Button, Card, EmptyState, Skeleton } from "../components/ui/Primitives";
import { TransactionModal } from "../components/transactions/TransactionModal";

function DeltaChip({ value, invert = false }: { value: string | null; invert?: boolean }) {
  if (value === null) return <span className="text-xs text-slate-400">No prior period data</span>;
  const num = Number(value);
  const isPositive = num >= 0;
  const good = invert ? !isPositive : isPositive;
  return (
    <span
      className={`inline-flex items-center gap-0.5 text-xs font-medium ${
        good ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"
      }`}
    >
      {isPositive ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
      {Math.abs(num).toFixed(1)}% vs prior period
    </span>
  );
}

export function DashboardPage() {
  const { user } = useAuth();
  const [period, setPeriod] = useState("current_month");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
  const [txModalOpen, setTxModalOpen] = useState(false);
  const [txModalType, setTxModalType] = useState<TransactionType>("expense");

  const customReady = period !== "custom" || (Boolean(customStart) && Boolean(customEnd));

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["dashboard", period, customStart, customEnd],
    queryFn: () =>
      dashboardApi.summary({
        period,
        start_date: period === "custom" ? customStart : undefined,
        end_date: period === "custom" ? customEnd : undefined,
      }),
    enabled: customReady,
  });

  const openQuickAdd = (t: TransactionType) => {
    setTxModalType(t);
    setTxModalOpen(true);
  };

  const currency = data?.currency || user?.default_currency || "INR";

  const chartSeries = (data?.income_vs_expense || []).map((p) => ({
    label: p.label,
    income: Number(p.income),
    expense: Number(p.expense),
    savings: Number(p.savings),
  }));

  const pieData = (data?.category_expenses || []).map((c) => ({
    name: c.category_name,
    value: Number(c.amount),
    color: c.color,
    pct: c.percentage,
  }));

  return (
    <div className="space-y-6">
      {/* Header Controls & Quick Actions */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: "current_month", label: "This Month" },
            { id: "previous_month", label: "Last Month" },
            { id: "year", label: "This Year" },
            { id: "custom", label: "Custom" },
          ].map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => setPeriod(p.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                period === p.id
                  ? "bg-navy-900 text-white dark:bg-teal-600"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-navy-900 dark:text-slate-300"
              }`}
            >
              {p.label}
            </button>
          ))}
          {period === "custom" && (
            <div className="flex items-center gap-2">
              <input
                type="date"
                aria-label="Start date"
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-navy-900"
              />
              <span className="text-xs text-slate-400">to</span>
              <input
                type="date"
                aria-label="End date"
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-navy-900"
              />
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="secondary" onClick={() => openQuickAdd("income")}>
            <Plus className="h-4 w-4 text-emerald-600" />
            Add Income
          </Button>
          <Button size="sm" onClick={() => openQuickAdd("expense")}>
            <Plus className="h-4 w-4" />
            Add Expense
          </Button>
          <Link
            to="/budgets"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-navy-800 dark:text-slate-200"
          >
            <PiggyBank className="h-4 w-4 text-teal-600" />
            Set Budget
          </Link>
        </div>
      </div>

      {isError && (
        <Card className="border-rose-300 p-4 text-sm text-rose-600 dark:border-rose-800 dark:text-rose-300">
          Failed to load dashboard: {error instanceof Error ? error.message : "Unknown error"}
        </Card>
      )}

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i} className="p-5">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="mt-3 h-8 w-36" />
              <Skeleton className="mt-3 h-3 w-28" />
            </Card>
          ))}
        </div>
      ) : data && !data.has_any_transactions ? (
        <EmptyState
          icon={<Wallet className="h-7 w-7" />}
          title="Welcome to your SmartSpend ledger"
          description="Your workspace is clean and ready. Record your first income or expense, or create a monthly budget to unlock real-time financial insights."
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Button onClick={() => openQuickAdd("income")}>Add First Income</Button>
              <Button variant="secondary" onClick={() => openQuickAdd("expense")}>
                Add First Expense
              </Button>
            </div>
          }
        />
      ) : (
        data && (
          <>
            {/* KPI Summary Cards */}
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
              <Card className="p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Current Balance
                </p>
                <p className="mt-2 text-2xl font-bold text-slate-900 tabular-nums dark:text-white">
                  {formatCurrency(data.current_balance, currency)}
                </p>
                <p className="mt-1 text-xs text-slate-400">All-time net position</p>
              </Card>

              <Card className="p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Period Income
                </p>
                <p className="mt-2 text-2xl font-bold text-emerald-600 tabular-nums dark:text-emerald-400">
                  {formatCurrency(data.total_income, currency)}
                </p>
                <div className="mt-1">
                  <DeltaChip value={data.comparison.income_change_pct} />
                </div>
              </Card>

              <Card className="p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Period Expenses
                </p>
                <p className="mt-2 text-2xl font-bold text-rose-600 tabular-nums dark:text-rose-400">
                  {formatCurrency(data.total_expenses, currency)}
                </p>
                <div className="mt-1">
                  <DeltaChip value={data.comparison.expense_change_pct} invert />
                </div>
              </Card>

              <Card className="p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Net Savings
                </p>
                <p className="mt-2 text-2xl font-bold text-teal-600 tabular-nums dark:text-teal-400">
                  {formatCurrency(data.net_savings, currency)}
                </p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Savings rate: {data.savings_rate_pct}%
                </p>
              </Card>

              <Card className="p-5">
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Budget Usage
                </p>
                {data.overall_budget_limit ? (
                  <>
                    <p className="mt-2 text-2xl font-bold text-slate-900 tabular-nums dark:text-white">
                      {data.overall_budget_usage_pct}%
                    </p>
                    <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-navy-800">
                      <div
                        className={`h-full rounded-full ${
                          Number(data.overall_budget_usage_pct) >= 100
                            ? "bg-rose-500"
                            : Number(data.overall_budget_usage_pct) >= 80
                            ? "bg-amber-500"
                            : "bg-teal-500"
                        }`}
                        style={{ width: `${Math.min(100, Number(data.overall_budget_usage_pct))}%` }}
                      />
                    </div>
                  </>
                ) : (
                  <div className="mt-2">
                    <p className="text-sm text-slate-500">No overall budget set</p>
                    <Link to="/budgets" className="mt-1 inline-block text-xs font-medium text-teal-600 hover:underline">
                      Configure budget →
                    </Link>
                  </div>
                )}
              </Card>
            </div>

            {/* Charts Row 1 */}
            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="p-5 lg:col-span-2">
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                      Income vs. Expenses
                    </h2>
                    <p className="text-xs text-slate-500">Monthly cashflow comparison</p>
                  </div>
                </div>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartSeries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip
                        formatter={(value: number) => formatCurrency(value, currency)}
                      />
                      <Bar dataKey="income" name="Income" fill="#10b981" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="expense" name="Expenses" fill="#0f172a" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card className="p-5">
                <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                  Expenses by Category
                </h2>
                <p className="mb-3 text-xs text-slate-500">Selected period breakdown</p>
                {pieData.length === 0 ? (
                  <p className="py-16 text-center text-sm text-slate-400">
                    No expenses recorded in this period.
                  </p>
                ) : (
                  <>
                    <div className="h-52">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={pieData}
                            dataKey="value"
                            nameKey="name"
                            innerRadius={50}
                            outerRadius={80}
                            paddingAngle={2}
                          >
                            {pieData.map((entry) => (
                              <Cell key={entry.name} fill={entry.color} />
                            ))}
                          </Pie>
                          <Tooltip formatter={(v: number) => formatCurrency(v, currency)} />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <ul className="mt-2 space-y-1.5 text-xs">
                      {pieData.slice(0, 5).map((item) => (
                        <li key={item.name} className="flex items-center justify-between">
                          <span className="flex items-center gap-2">
                            <span
                              className="h-2.5 w-2.5 rounded-full"
                              style={{ backgroundColor: item.color }}
                            />
                            <span className="text-slate-700 dark:text-slate-300">{item.name}</span>
                          </span>
                          <span className="font-medium tabular-nums">
                            {formatCurrency(item.value, currency)} ({item.pct}%)
                          </span>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </Card>
            </div>

            {/* Spending Trend & Budgets / Recent Transactions */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="p-5">
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                      Monthly Spending & Savings Trend
                    </h2>
                    <p className="text-xs text-slate-500">Expense trajectory over time</p>
                  </div>
                  <TrendingUp className="h-4 w-4 text-teal-600" />
                </div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartSeries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
                      <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip formatter={(v: number) => formatCurrency(v, currency)} />
                      <Area
                        type="monotone"
                        dataKey="expense"
                        name="Expenses"
                        stroke="#0d9488"
                        fill="#14b8a6"
                        fillOpacity={0.2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card className="p-5">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                    Budget Progress
                  </h2>
                  <Link to="/budgets" className="text-xs font-medium text-teal-600 hover:underline">
                    Manage all
                  </Link>
                </div>
                {data.budgets.length === 0 ? (
                  <p className="py-10 text-center text-sm text-slate-400">
                    No budgets configured for this month.
                  </p>
                ) : (
                  <div className="space-y-4">
                    {data.budgets.slice(0, 4).map((b) => (
                      <div key={b.id}>
                        <div className="mb-1 flex items-center justify-between text-xs">
                          <span className="font-medium text-slate-800 dark:text-slate-200">
                            {b.is_overall ? "Overall Monthly Budget" : b.category_name}
                          </span>
                          <span className="tabular-nums text-slate-500">
                            {formatCurrency(b.spent_amount, currency)} /{" "}
                            {formatCurrency(b.amount_limit, currency)} ({b.percentage_used}%)
                          </span>
                        </div>
                        <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-navy-800">
                          <div
                            className={`h-full rounded-full ${
                              b.status === "exceeded"
                                ? "bg-rose-500"
                                : b.status === "warning"
                                ? "bg-amber-500"
                                : "bg-emerald-500"
                            }`}
                            style={{ width: `${Math.min(100, Number(b.percentage_used))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>

            {/* Recent Transactions */}
            <Card className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
                <h2 className="text-base font-semibold text-slate-900 dark:text-white">
                  Recent Transactions
                </h2>
                <Link to="/transactions" className="text-xs font-medium text-teal-600 hover:underline">
                  View all transactions →
                </Link>
              </div>
              <div className="divide-y divide-slate-200 dark:divide-slate-800">
                {data.recent_transactions.map((tx) => (
                  <div
                    key={tx.id}
                    className="flex items-center justify-between px-5 py-3 text-sm"
                  >
                    <div className="flex items-center gap-3">
                      <span
                        className="h-3 w-3 rounded-full"
                        style={{ backgroundColor: tx.category_color }}
                      />
                      <div>
                        <p className="font-medium text-slate-900 dark:text-white">{tx.title}</p>
                        <p className="text-xs text-slate-500">
                          {tx.category_name} • {formatDate(tx.transaction_date)}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant={tx.type === "income" ? "success" : "neutral"}>
                        {tx.type}
                      </Badge>
                      <span
                        className={`font-semibold tabular-nums ${
                          tx.type === "income"
                            ? "text-emerald-600 dark:text-emerald-400"
                            : "text-slate-900 dark:text-white"
                        }`}
                      >
                        {tx.type === "income" ? "+" : "-"}
                        {formatCurrency(tx.amount, currency)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </>
        )
      )}

      <TransactionModal
        open={txModalOpen}
        onClose={() => setTxModalOpen(false)}
        defaultType={txModalType}
      />
    </div>
  );
}
