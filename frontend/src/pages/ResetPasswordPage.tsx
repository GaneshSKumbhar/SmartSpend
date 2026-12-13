import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Wallet } from "lucide-react";
import { authApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useToast } from "../context/ToastContext";
import { Button } from "../components/ui/Primitives";

const schema = z
  .object({
    token: z.string().min(10, "Reset token is required"),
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

type ResetForm = z.infer<typeof schema>;

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResetForm>({
    resolver: zodResolver(schema),
    defaultValues: { token: params.get("token") || "" },
  });

  const onSubmit = async (values: ResetForm) => {
    setServerError(null);
    try {
      const res = await authApi.resetPassword(values.token, values.new_password);
      showToast(res.message);
      navigate("/login");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Unable to reset password.");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12 dark:bg-navy-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-card dark:border-slate-800 dark:bg-navy-900">
        <div className="mb-6 text-center">
          <Link to="/" className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-teal-600 text-white">
            <Wallet className="h-6 w-6" />
          </Link>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Set a new password</h1>
        </div>

        {serverError && (
          <div role="alert" className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label htmlFor="token" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Reset Token
            </label>
            <input
              id="token"
              type="text"
              {...register("token")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            />
            {errors.token && <p className="mt-1 text-xs text-rose-600">{errors.token.message}</p>}
          </div>

          <div>
            <label htmlFor="new_password" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              New Password
            </label>
            <input
              id="new_password"
              type="password"
              {...register("new_password")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            />
            {errors.new_password && <p className="mt-1 text-xs text-rose-600">{errors.new_password.message}</p>}
          </div>

          <div>
            <label htmlFor="confirm_password" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Confirm Password
            </label>
            <input
              id="confirm_password"
              type="password"
              {...register("confirm_password")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            />
            {errors.confirm_password && (
              <p className="mt-1 text-xs text-rose-600">{errors.confirm_password.message}</p>
            )}
          </div>

          <Button type="submit" className="w-full" loading={isSubmitting}>
            Reset Password
          </Button>
        </form>
      </div>
    </div>
  );
}
