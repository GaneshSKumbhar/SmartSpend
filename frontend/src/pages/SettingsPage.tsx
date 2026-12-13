import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Moon, Sun } from "lucide-react";
import { userApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { useToast } from "../context/ToastContext";
import { Button, Card } from "../components/ui/Primitives";

const profileSchema = z.object({
  full_name: z.string().min(2, "Name must be at least 2 characters").max(120),
  default_currency: z.string().min(3),
  timezone: z.string().min(2),
});

const passwordSchema = z
  .object({
    current_password: z.string().min(1, "Current password is required"),
    new_password: z
      .string()
      .min(8, "Minimum 8 characters")
      .regex(/[A-Za-z]/, "Include at least one letter")
      .regex(/\d/, "Include at least one number"),
    confirm_password: z.string(),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

type ProfileForm = z.infer<typeof profileSchema>;
type PasswordForm = z.infer<typeof passwordSchema>;

export function SettingsPage() {
  const { user, setUserDirect } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { showToast } = useToast();
  const queryClient = useQueryClient();

  const profileForm = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    values: {
      full_name: user?.full_name || "",
      default_currency: user?.default_currency || "INR",
      timezone: user?.timezone || "Asia/Kolkata",
    },
  });

  const pwdForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: "", new_password: "", confirm_password: "" },
  });

  const profileMutation = useMutation({
    mutationFn: (v: ProfileForm) => userApi.updateProfile(v),
    onSuccess: (updated) => {
      setUserDirect(updated);
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      showToast("Profile updated.");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to update profile.", "error");
    },
  });

  const pwdMutation = useMutation({
    mutationFn: (v: PasswordForm) =>
      userApi.changePassword({
        current_password: v.current_password,
        new_password: v.new_password,
      }),
    onSuccess: (res) => {
      pwdForm.reset();
      showToast(res.message);
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Could not change password.", "error");
    },
  });

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card className="p-6">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Profile & Regional Preferences
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Configure your display name, ledger currency, and timezone for month boundaries.
        </p>

        <form
          onSubmit={profileForm.handleSubmit((v) => profileMutation.mutate(v))}
          className="mt-5 space-y-4"
        >
          <div>
            <label className="mb-1 block text-sm font-medium">Email</label>
            <input
              type="email"
              value={user?.email || ""}
              disabled
              className="w-full rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-sm text-slate-500 dark:border-slate-800 dark:bg-navy-800/60"
            />
          </div>

          <div>
            <label htmlFor="set-name" className="mb-1 block text-sm font-medium">
              Full Name
            </label>
            <input
              id="set-name"
              type="text"
              {...profileForm.register("full_name")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            />
            {profileForm.formState.errors.full_name && (
              <p className="mt-1 text-xs text-rose-600">
                {profileForm.formState.errors.full_name.message}
              </p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="set-currency" className="mb-1 block text-sm font-medium">
                Currency
              </label>
              <select
                id="set-currency"
                {...profileForm.register("default_currency")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
                <option value="GBP">GBP (£)</option>
                <option value="AUD">AUD (A$)</option>
                <option value="CAD">CAD (C$)</option>
                <option value="SGD">SGD (S$)</option>
                <option value="JPY">JPY (¥)</option>
              </select>
            </div>
            <div>
              <label htmlFor="set-tz" className="mb-1 block text-sm font-medium">
                Timezone
              </label>
              <select
                id="set-tz"
                {...profileForm.register("timezone")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="Asia/Kolkata">Asia/Kolkata</option>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
                <option value="Asia/Singapore">Asia/Singapore</option>
              </select>
            </div>
          </div>

          <Button type="submit" loading={profileMutation.isPending}>
            Save Profile
          </Button>
        </form>
      </Card>

      <div className="space-y-6">
        <Card className="p-6">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Change Password
          </h2>
          <form
            onSubmit={pwdForm.handleSubmit((v) => pwdMutation.mutate(v))}
            className="mt-4 space-y-4"
          >
            <div>
              <label htmlFor="cur-pwd" className="mb-1 block text-sm font-medium">
                Current Password
              </label>
              <input
                id="cur-pwd"
                type="password"
                {...pwdForm.register("current_password")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
            </div>
            <div>
              <label htmlFor="new-pwd" className="mb-1 block text-sm font-medium">
                New Password
              </label>
              <input
                id="new-pwd"
                type="password"
                {...pwdForm.register("new_password")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
              {pwdForm.formState.errors.new_password && (
                <p className="mt-1 text-xs text-rose-600">
                  {pwdForm.formState.errors.new_password.message}
                </p>
              )}
            </div>
            <div>
              <label htmlFor="conf-pwd" className="mb-1 block text-sm font-medium">
                Confirm New Password
              </label>
              <input
                id="conf-pwd"
                type="password"
                {...pwdForm.register("confirm_password")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              />
              {pwdForm.formState.errors.confirm_password && (
                <p className="mt-1 text-xs text-rose-600">
                  {pwdForm.formState.errors.confirm_password.message}
                </p>
              )}
            </div>
            <Button type="submit" variant="secondary" loading={pwdMutation.isPending}>
              Update Password
            </Button>
          </form>
        </Card>

        <Card className="flex items-center justify-between p-6">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">Appearance</h2>
            <p className="text-xs text-slate-500">
              Current theme: <strong className="capitalize">{theme}</strong>
            </p>
          </div>
          <Button variant="secondary" onClick={toggleTheme}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            Switch to {theme === "dark" ? "Light" : "Dark"}
          </Button>
        </Card>
      </div>
    </div>
  );
}
