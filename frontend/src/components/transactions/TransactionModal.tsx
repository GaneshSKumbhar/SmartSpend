import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { categoryApi, transactionApi } from "../../api/endpoints";
import { ApiError } from "../../api/client";
import { useToast } from "../../context/ToastContext";
import type { Transaction, TransactionType } from "../../types/api";
import { todayIsoDate } from "../../utils/format";
import { Button, Modal } from "../ui/Primitives";

const txSchema = z.object({
  title: z.string().min(1, "Title is required").max(140),
  amount: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid positive amount (up to 2 decimals)")
    .refine((v) => Number(v) > 0, "Amount must be greater than 0"),
  type: z.enum(["income", "expense"]),
  category_id: z.string().min(1, "Select a category"),
  transaction_date: z.string().min(1, "Select a date"),
  payment_method: z.string().min(1, "Payment method is required"),
  notes: z.string().max(2000).optional(),
});

type TxForm = z.infer<typeof txSchema>;

export function TransactionModal({
  open,
  onClose,
  editing,
  defaultType = "expense",
}: {
  open: boolean;
  onClose: () => void;
  editing?: Transaction | null;
  defaultType?: TransactionType;
}) {
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: () => categoryApi.list(),
    enabled: open,
  });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    setValue,
    formState: { errors },
  } = useForm<TxForm>({
    resolver: zodResolver(txSchema),
    defaultValues: {
      title: "",
      amount: "",
      type: defaultType,
      category_id: "",
      transaction_date: todayIsoDate(),
      payment_method: "UPI",
      notes: "",
    },
  });

  const selectedType = watch("type");
  const filteredCategories = categories.filter((c) => c.type === selectedType);

  useEffect(() => {
    if (open) {
      if (editing) {
        reset({
          title: editing.title,
          amount: editing.amount,
          type: editing.type,
          category_id: editing.category_id,
          transaction_date: editing.transaction_date,
          payment_method: editing.payment_method,
          notes: editing.notes || "",
        });
      } else {
        reset({
          title: "",
          amount: "",
          type: defaultType,
          category_id: "",
          transaction_date: todayIsoDate(),
          payment_method: "UPI",
          notes: "",
        });
      }
    }
  }, [open, editing, defaultType, reset]);

  useEffect(() => {
    if (!open || editing) return;
    const currentCatId = watch("category_id");
    const stillValid = filteredCategories.some((c) => c.id === currentCatId);
    if (!stillValid && filteredCategories.length > 0) {
      setValue("category_id", filteredCategories[0].id);
    }
  }, [selectedType, filteredCategories, open, editing, setValue, watch]);

  const mutation = useMutation({
    mutationFn: (values: TxForm) =>
      editing
        ? transactionApi.update(editing.id, {
            ...values,
            notes: values.notes || null,
          })
        : transactionApi.create({
            ...values,
            notes: values.notes || null,
          }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["budgets"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      showToast(editing ? "Transaction updated." : "Transaction recorded.");
      onClose();
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to save transaction.", "error");
    },
  });

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={editing ? "Edit Transaction" : "Add Transaction"}
    >
      <form onSubmit={handleSubmit((v) => mutation.mutate(v))} className="space-y-4">
        <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1 dark:bg-navy-800">
          {(["expense", "income"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setValue("type", t)}
              className={`rounded-lg py-2 text-sm font-medium capitalize transition-colors ${
                selectedType === t
                  ? t === "income"
                    ? "bg-emerald-600 text-white shadow-sm"
                    : "bg-navy-900 text-white shadow-sm dark:bg-teal-600"
                  : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div>
          <label htmlFor="tx-title" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
            Title
          </label>
          <input
            id="tx-title"
            type="text"
            {...register("title")}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            placeholder={selectedType === "income" ? "Monthly Salary" : "Grocery Shopping"}
          />
          {errors.title && <p className="mt-1 text-xs text-rose-600">{errors.title.message}</p>}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="tx-amount" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Amount
            </label>
            <input
              id="tx-amount"
              type="text"
              inputMode="decimal"
              {...register("amount")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              placeholder="1250.00"
            />
            {errors.amount && <p className="mt-1 text-xs text-rose-600">{errors.amount.message}</p>}
          </div>

          <div>
            <label htmlFor="tx-date" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Date
            </label>
            <input
              id="tx-date"
              type="date"
              {...register("transaction_date")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            />
            {errors.transaction_date && (
              <p className="mt-1 text-xs text-rose-600">{errors.transaction_date.message}</p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="tx-category" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Category
            </label>
            <select
              id="tx-category"
              {...register("category_id")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            >
              <option value="">Select category</option>
              {filteredCategories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            {errors.category_id && (
              <p className="mt-1 text-xs text-rose-600">{errors.category_id.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="tx-method" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
              Payment Method
            </label>
            <select
              id="tx-method"
              {...register("payment_method")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            >
              <option value="UPI">UPI</option>
              <option value="Bank Transfer">Bank Transfer</option>
              <option value="Credit Card">Credit Card</option>
              <option value="Debit Card">Debit Card</option>
              <option value="Cash">Cash</option>
              <option value="Auto-Debit">Auto-Debit</option>
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="tx-notes" className="mb-1 block text-sm font-medium text-slate-700 dark:text-slate-300">
            Notes (optional)
          </label>
          <textarea
            id="tx-notes"
            rows={2}
            {...register("notes")}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
            placeholder="Merchant, reference ID, or context..."
          />
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={mutation.isPending}>
            {editing ? "Save Changes" : "Save Transaction"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
