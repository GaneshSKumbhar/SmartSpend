import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  BellRing,
  CheckCircle2,
  Cloud,
  Lock,
  PiggyBank,
  Receipt,
  Repeat,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { Moon, Sun } from "lucide-react";

const FEATURES = [
  {
    icon: BarChart3,
    title: "Real-Time Financial Analytics",
    desc: "Compare income vs. expenses, inspect category distribution, and track monthly savings trends calculated from your actual ledger.",
  },
  {
    icon: PiggyBank,
    title: "Smart Monthly Budgeting",
    desc: "Configure overall and category-level caps with automatic 80% warning and 100% exceeded alerts.",
  },
  {
    icon: Receipt,
    title: "Encrypted Receipt Vault",
    desc: "Attach PDF or image receipts to transactions with strict ownership controls and private S3 presigned access in production.",
  },
  {
    icon: Repeat,
    title: "Idempotent Recurring Rules",
    desc: "Automate weekly, monthly, or yearly income and bills without duplicate postings.",
  },
  {
    icon: BellRing,
    title: "Actionable Alerts & Digests",
    desc: "Receive in-app notifications, SMTP emails, or Amazon SNS alerts when budgets near capacity.",
  },
  {
    icon: ShieldCheck,
    title: "Zero-Trust Resource Isolation",
    desc: "Argon2 password hashing, short-lived JWT access tokens, rotating refresh sessions, and strict user-level database ownership.",
  },
];

export function LandingPage() {
  const { isAuthenticated } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-navy-950 dark:text-slate-100">
      {/* Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-navy-950/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Wallet className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">SmartSpend</span>
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#features" className="hover:text-teal-600">
              Features
            </a>
            <a href="#analytics-preview" className="hover:text-teal-600">
              Analytics
            </a>
            <a href="#security" className="hover:text-teal-600">
              Security
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-navy-800"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-sm font-medium text-white hover:bg-teal-700"
              >
                Open Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-navy-800"
                >
                  Log in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-teal-700"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200 bg-navy-900 py-20 text-white dark:border-slate-800">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3 py-1 text-xs font-medium text-teal-300">
              <Cloud className="h-3.5 w-3.5" />
              Cloud-Ready Personal Finance Platform
            </div>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
              Track Smarter. <span className="text-teal-400">Spend Better.</span>
            </h1>
            <p className="mt-4 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
              SmartSpend unifies exact decimal expense tracking, monthly category budgets,
              recurring automation, receipt storage, and CSV/PDF reporting in one secure
              workspace.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-lg hover:bg-teal-500"
              >
                Create Free Account
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-navy-800 px-6 py-3 text-sm font-semibold text-slate-200 hover:bg-navy-700"
              >
                Sign In to Workspace
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-6 text-xs text-slate-400">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Exact Decimal Ledger (INR default)
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                CSV & PDF Export
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Private Receipt Storage
              </span>
            </div>
          </div>

          {/* Product Preview Card (explicitly labeled architectural preview) */}
          <div id="analytics-preview" className="rounded-2xl border border-slate-700/80 bg-navy-800 p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between border-b border-slate-700 pb-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-teal-400">
                  Interactive Workspace Preview
                </p>
                <p className="text-sm font-semibold text-white">Monthly Financial Overview</p>
              </div>
              <span className="rounded-md bg-emerald-500/15 px-2.5 py-1 text-xs font-medium text-emerald-300">
                Sample Illustration
              </span>
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div className="rounded-xl border border-slate-700 bg-navy-900 p-3.5">
                <p className="text-[11px] text-slate-400">Income</p>
                <p className="mt-1 text-base font-bold text-emerald-400 tabular-nums">₹95,000.00</p>
              </div>
              <div className="rounded-xl border border-slate-700 bg-navy-900 p-3.5">
                <p className="text-[11px] text-slate-400">Expenses</p>
                <p className="mt-1 text-base font-bold text-rose-400 tabular-nums">₹49,200.00</p>
              </div>
              <div className="rounded-xl border border-slate-700 bg-navy-900 p-3.5">
                <p className="text-[11px] text-slate-400">Net Savings</p>
                <p className="mt-1 text-base font-bold text-teal-400 tabular-nums">₹45,800.00</p>
              </div>
            </div>
            <div className="mt-5 space-y-3">
              <div>
                <div className="mb-1 flex justify-between text-xs">
                  <span className="text-slate-300">Overall Monthly Budget</span>
                  <span className="text-teal-300 tabular-nums">82.0% used</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-navy-950">
                  <div className="h-full w-[82%] rounded-full bg-amber-400" />
                </div>
              </div>
              <div>
                <div className="mb-1 flex justify-between text-xs">
                  <span className="text-slate-300">Food & Groceries</span>
                  <span className="text-emerald-300 tabular-nums">64.0% used</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-navy-950">
                  <div className="h-full w-[64%] rounded-full bg-emerald-500" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
        <div className="mb-12 text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Built for Real Personal Finance Control
          </h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 sm:text-base">
            Every metric, budget warning, and exported statement comes directly from your database ledger.
          </p>
        </div>
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card transition-shadow hover:shadow-md dark:border-slate-800 dark:bg-navy-900"
            >
              <div className="mb-4 inline-flex rounded-xl bg-teal-50 p-3 text-teal-600 dark:bg-teal-950/60 dark:text-teal-400">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                {desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Security Banner */}
      <section id="security" className="border-t border-slate-200 bg-white py-16 dark:border-slate-800 dark:bg-navy-900">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-8 px-4 sm:px-6 md:flex-row">
          <div className="flex items-start gap-4">
            <div className="rounded-2xl bg-navy-900 p-3.5 text-teal-400 dark:bg-navy-800">
              <Lock className="h-6 w-6" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                Security & Cloud Architecture by Design
              </h3>
              <p className="mt-1 max-w-xl text-sm text-slate-600 dark:text-slate-400">
                PostgreSQL NUMERIC precision, Argon2id password hashing, single-use password reset
                tokens, private S3 receipt buckets with presigned URLs, and strict user ownership
                checks on every API path.
              </p>
            </div>
          </div>
          <Link
            to="/register"
            className="shrink-0 rounded-xl bg-navy-900 px-5 py-3 text-sm font-semibold text-white hover:bg-navy-800 dark:bg-teal-600 dark:hover:bg-teal-500"
          >
            Start Tracking Now
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 py-8 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6">
          <span className="font-medium text-slate-700 dark:text-slate-300">
            SmartSpend — Track Smarter. Spend Better.
          </span>
          <div className="flex items-center gap-6">
            <Link to="/login" className="hover:text-teal-600">
              Login
            </Link>
            <Link to="/register" className="hover:text-teal-600">
              Register
            </Link>
            <Link to="/forgot-password" className="hover:text-teal-600">
              Reset Password
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
