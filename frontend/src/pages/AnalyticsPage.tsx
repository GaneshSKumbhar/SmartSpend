import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, FileSpreadsheet, TrendingDown, TrendingUp } from "lucide-react";
import { analyticsApi } from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency } from "../utils/format";
import { Badge, Button, Card, Skeleton } from "../components/ui/Primitives";

export function AnalyticsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [exporting, setExporting] = useState<"csv" | "pdf" | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["analytics", startDate, endDate],
    queryFn: () => analyticsApi.get(startDate || undefined, endDate || undefined),
  });

  const currency = data?.currency || user?.default_currency || "INR";

  const handleExport = async (kind: "csv" | "pdf") => {
    setExporting(kind);
    try {
      const blob =
        kind === "csv"
          ? await analyticsApi.downloadCsv(startDate || undefined, endDate || undefined)
          : await analyticsApi.downloadPdf(startDate || undefined, endDate || undefined);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `smartspend-report.${kind}`;
      a.click();
      URL.revokeObjectURL(url);
      showToast(`Exported ${kind.toUpperCase()} report.`);
    } catch {
      showToast(`Failed to export ${kind.toUpperCase()} report.`, "error");
    } finally {
      setExporting(null);
    }
  };

  const monthlyData = (data?.monthly_series || []).map((m) => ({
    label: m.label,
    income: Number(m.income),
    expense: Number(m.expense),
    savings: Number(m.savings),
  }));

  const yearlyData = (data?.yearly_trend || []).map((m) => ({
    label: m.label,
    income: Number(m.income),
    expense: Number(m.expense),
    savings: Number(m.savings),
  }));

  const categoryData = (data?.category_distribution || []).map((c) => ({
    name: c.category_name,
    value: Number(c.amount),
    color: c.color,
    pct: c.percentage,
  }));

  return (
    <div className="space-y-6">
      {/* Filters & Exports */}
      <Card className="p-4">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2">
              <label htmlFor="an-start" className="text-xs font-medium text-slate-500">
                From
              </label>
              <input
                id="an-start"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-navy-800"
              />
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="an-end" className="text-xs font-medium text-slate-500">
                To
              </label>
              <input
                id="an-end"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-navy-800"
              />
            </div>
            {(startDate || endDate) && (
              <button
                type="button"
                onClick={() => {
                  setStartDate("");
                  setEndDate("");
                }}
                className="text-xs font-medium text-teal-600 hover:underline"
              >
                Reset to last 6 months
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              loading={exporting === "csv"}
              onClick={() => handleExport("csv")}
            >
              <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
              Export CSV
            </Button>
            <Button
              size="sm"
              loading={exporting === "pdf"}
              onClick={() => handleExport("pdf")}
            >
              <Download className="h-4 w-4" />
              Export PDF Report
            </Button>
          </div>
        </div>
      </Card>

      {isLoading || !data ? (
        <div className="grid gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i} className="p-5">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="mt-3 h-7 w-32" />
            </Card>
          ))}
        </div>
      ) : (
        <>
          {/* Insights Strip */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="p-5">
              <p className="text-xs font-medium text-slate-500">Highest Expense Category</p>
              <p className="mt-2 text-lg font-bold text-slate-900 dark:text-white">
                {data.insights.highest_expense_category || "None"}
              </p>
              <p className="mt-1 text-xs text-slate-500 tabular-nums">
                {formatCurrency(data.insights.highest_expense_amount, currency)}
              </p>
            </Card>

            <Card className="p-5">
              <p className="text-xs font-medium text-slate-500">MoM Expense Change</p>
              <p className="mt-2 flex items-center gap-1.5 text-lg font-bold tabular-nums">
                {data.insights.month_over_month_expense_change_pct !== null ? (
                  <>
                    {Number(data.insights.month_over_month_expense_change_pct) <= 0 ? (
                      <TrendingDown className="h-5 w-5 text-emerald-500" />
                    ) : (
                      <TrendingUp className="h-5 w-5 text-rose-500" />
                    )}
                    {data.insights.month_over_month_expense_change_pct}%
                  </>
                ) : (
                  "N/A"
                )}
              </p>
              <p className="mt-1 text-xs text-slate-500">Latest month vs prior month</p>
            </Card>

            <Card className="p-5">
              <p className="text-xs font-medium text-slate-500">Avg. Monthly Savings</p>
              <p className="mt-2 text-lg font-bold text-teal-600 tabular-nums">
                {formatCurrency(data.insights.average_monthly_savings, currency)}
              </p>
              <p className="mt-1 text-xs capitalize text-slate-500">
                Trend: {data.insights.savings_trend.replace("_", " ")}
              </p>
            </Card>

            <Card className="p-5">
              <p className="text-xs font-medium text-slate-500">Range Totals</p>
              <p className="mt-2 text-lg font-bold text-emerald-600 tabular-nums">
                {formatCurrency(data.net_savings, currency)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {data.insights.total_transactions_in_range} transaction(s) in range
              </p>
            </Card>
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="mb-1 text-base font-semibold">Income vs. Expenses by Month</h2>
              <p className="mb-4 text-xs text-slate-500">
                {data.start_date} to {data.end_date}
              </p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={monthlyData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v: number) => formatCurrency(v, currency)} />
                    <Bar dataKey="income" name="Income" fill="#10b981" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="expense" name="Expenses" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="mb-1 text-base font-semibold">Yearly Trend & Monthly Savings</h2>
              <p className="mb-4 text-xs text-slate-500">12-month calendar overview</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={yearlyData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v: number) => formatCurrency(v, currency)} />
                    <Line
                      type="monotone"
                      dataKey="savings"
                      name="Net Savings"
                      stroke="#0d9488"
                      strokeWidth={2.5}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="expense"
                      name="Expenses"
                      stroke="#f97316"
                      strokeWidth={2}
                      dot={{ r: 2 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="mb-3 text-base font-semibold">Category Spending Distribution</h2>
              {categoryData.length === 0 ? (
                <p className="py-12 text-center text-sm text-slate-400">
                  No expenses in selected range.
                </p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={categoryData}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={55}
                        outerRadius={90}
                      >
                        {categoryData.map((c) => (
                          <Cell key={c.name} fill={c.color} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(v: number) => formatCurrency(v, currency)} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            <Card className="p-5">
              <h2 className="mb-3 text-base font-semibold">Top Spending Categories</h2>
              {data.top_spending_categories.length === 0 ? (
                <p className="py-12 text-center text-sm text-slate-400">No spending records yet.</p>
              ) : (
                <div className="space-y-3">
                  {data.top_spending_categories.map((item) => (
                    <div key={item.category_id}>
                      <div className="mb-1 flex justify-between text-xs font-medium">
                        <span className="flex items-center gap-2">
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: item.color }}
                          />
                          {item.category_name} ({item.transaction_count} tx)
                        </span>
                        <span className="tabular-nums">
                          {formatCurrency(item.amount, currency)} ({item.share_pct}%)
                        </span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-navy-800">
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${Math.min(100, Number(item.share_pct))}%`,
                            backgroundColor: item.color,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {data.budget_utilization.length > 0 && (
            <Card className="overflow-hidden">
              <div className="border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
                <h2 className="text-base font-semibold">Budget Utilization</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-navy-800">
                    <tr>
                      <th className="px-4 py-2.5">Budget</th>
                      <th className="px-4 py-2.5">Month</th>
                      <th className="px-4 py-2.5 text-right">Allocated</th>
                      <th className="px-4 py-2.5 text-right">Spent</th>
                      <th className="px-4 py-2.5 text-right">Usage</th>
                      <th className="px-4 py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {data.budget_utilization.map((u) => (
                      <tr key={u.budget_id}>
                        <td className="px-4 py-2.5 font-medium">{u.label}</td>
                        <td className="px-4 py-2.5 text-slate-500">{u.month}</td>
                        <td className="px-4 py-2.5 text-right tabular-nums">
                          {formatCurrency(u.allocated, currency)}
                        </td>
                        <td className="px-4 py-2.5 text-right tabular-nums">
                          {formatCurrency(u.spent, currency)}
                        </td>
                        <td className="px-4 py-2.5 text-right tabular-nums">{u.utilization_pct}%</td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variant={
                              u.status === "exceeded"
                                ? "danger"
                                : u.status === "warning"
                                ? "warning"
                                : "success"
                            }
                          >
                            {u.status}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
