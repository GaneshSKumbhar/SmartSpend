import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "../context/ThemeContext";
import { ToastProvider } from "../context/ToastContext";
import { AuthProvider } from "../context/AuthContext";
import { AppRoutes } from "../App";
import { LandingPage } from "../pages/LandingPage";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";

function renderWithProviders(ui: React.ReactElement, initialEntries = ["/"]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={qc}>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

describe("SmartSpend Frontend", () => {
  it("renders landing page with Register and Login navigation", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByRole("heading", { name: /Track Smarter/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Log in/i })).toHaveAttribute("href", "/login");
    expect(screen.getByRole("link", { name: /Get Started/i })).toHaveAttribute("href", "/register");
  });

  it("validates login form and allows filling demo credentials", async () => {
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />);

    await user.click(screen.getByRole("button", { name: /Sign In/i }));
    expect(await screen.findByText(/Enter a valid email address/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Fill Demo/i }));
    expect(screen.getByLabelText(/Email address/i)).toHaveValue("demo@smartspend.app");
  });

  it("validates password confirmation on registration form", async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />);

    await user.type(screen.getByLabelText(/Full Name/i), "Test User");
    await user.type(screen.getByLabelText(/Email address/i), "test@example.com");
    await user.type(screen.getByLabelText(/^Password$/i), "StrongPass1");
    await user.type(screen.getByLabelText(/Confirm Password/i), "DifferentPass1");
    await user.click(screen.getByRole("button", { name: /Create Account/i }));

    expect(await screen.findByText(/Passwords do not match/i)).toBeInTheDocument();
  });

  it("renders authenticated dashboard empty state and navigates to transactions", async () => {
    localStorage.setItem("smartspend_access_token", "fake-access");
    localStorage.setItem("smartspend_refresh_token", "fake-refresh");

    const mockFetch = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/users/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "alice@example.com",
            full_name: "Alice",
            default_currency: "INR",
            timezone: "Asia/Kolkata",
            is_active: true,
            is_demo: false,
            notify_budget_warnings: true,
            notify_budget_exceeded: true,
            notify_recurring_reminders: true,
            email_notifications_enabled: false,
            created_at: "2026-12-01T00:00:00Z",
            updated_at: "2026-12-01T00:00:00Z",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/notifications")) {
        return new Response(JSON.stringify({ items: [], unread_count: 0, total: 0 }), {
          status: 200,
        });
      }
      if (url.includes("/dashboard/summary")) {
        return new Response(
          JSON.stringify({
            period: "current_month",
            start_date: "2026-12-01",
            end_date: "2026-12-31",
            currency: "INR",
            current_balance: "0.00",
            total_income: "0.00",
            total_expenses: "0.00",
            net_savings: "0.00",
            savings_rate_pct: "0.0",
            overall_budget_limit: null,
            overall_budget_spent: "0.00",
            overall_budget_usage_pct: "0.0",
            comparison: { income_change_pct: null, expense_change_pct: null, savings_change_pct: null },
            income_vs_expense: [],
            category_expenses: [],
            monthly_spending_trend: [],
            budgets: [],
            recent_transactions: [],
            has_any_transactions: false,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/transactions")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "tx1",
                user_id: "u1",
                category_id: "c1",
                category_name: "Food",
                category_color: "#f97316",
                recurring_transaction_id: null,
                title: "Metro Coffee",
                amount: "220.00",
                type: "expense",
                transaction_date: "2026-12-10",
                payment_method: "UPI",
                notes: null,
                receipts: [],
                created_at: "2026-12-10T10:00:00Z",
                updated_at: "2026-12-10T10:00:00Z",
              },
            ],
            total: 1,
            page: 1,
            page_size: 15,
            total_pages: 1,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/categories")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    vi.stubGlobal("fetch", mockFetch);
    const user = userEvent.setup();

    renderWithProviders(<AppRoutes />, ["/dashboard"]);

    expect(
      await screen.findByText(/Welcome to your SmartSpend ledger/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /^Transactions$/i }));
    await waitFor(() => {
      expect(screen.getByText("Metro Coffee")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Delete Metro Coffee/i }));
    expect(await screen.findByText(/Are you sure you want to delete/i)).toBeInTheDocument();
  });
});
