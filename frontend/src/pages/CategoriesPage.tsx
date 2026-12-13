import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Edit2, Lock, Plus, Tags, Trash2 } from "lucide-react";
import { categoryApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { Category, TransactionType } from "../types/api";
import { Badge, Button, Card, Modal } from "../components/ui/Primitives";

const categorySchema = z.object({
  name: z.string().min(1, "Name is required").max(60),
  type: z.enum(["expense", "income"]),
  color: z.string().regex(/^#[0-9A-Fa-f]{6}$/, "Valid hex color required"),
  icon: z.string().min(1),
});

type CategoryForm = z.infer<typeof categorySchema>;

export function CategoriesPage() {
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Category | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Category | null>(null);
  const [reassignId, setReassignId] = useState("");

  const { data: categories = [], isLoading } = useQuery({
    queryKey: ["categories"],
    queryFn: () => categoryApi.list(),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CategoryForm>({
    resolver: zodResolver(categorySchema),
    defaultValues: { name: "", type: "expense", color: "#0d9488", icon: "tag" },
  });

  const openCreate = () => {
    setEditing(null);
    reset({ name: "", type: "expense", color: "#0d9488", icon: "tag" });
    setFormOpen(true);
  };

  const openEdit = (cat: Category) => {
    setEditing(cat);
    reset({ name: cat.name, type: cat.type, color: cat.color, icon: cat.icon });
    setFormOpen(true);
  };

  const saveMutation = useMutation({
    mutationFn: (v: CategoryForm) =>
      editing
        ? categoryApi.update(editing.id, { name: v.name, color: v.color, icon: v.icon })
        : categoryApi.create(v),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["categories"] });
      showToast(editing ? "Category updated." : "Category created.");
      setFormOpen(false);
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to save category.", "error");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: ({ id, reassign }: { id: string; reassign?: string }) =>
      categoryApi.delete(id, reassign),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["categories"] });
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      showToast("Category deleted.");
      setDeleteTarget(null);
      setReassignId("");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Cannot delete category.", "error");
    },
  });

  const renderGroup = (title: string, type: TransactionType) => {
    const items = categories.filter((c) => c.type === type);
    return (
      <Card className="p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h2>
          <Badge variant={type === "income" ? "success" : "neutral"}>{items.length}</Badge>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((cat) => (
            <div
              key={cat.id}
              className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-3 dark:border-slate-800"
            >
              <div className="flex items-center gap-3">
                <span
                  className="h-3.5 w-3.5 rounded-full shrink-0"
                  style={{ backgroundColor: cat.color }}
                />
                <div>
                  <p className="text-sm font-medium text-slate-900 dark:text-white">{cat.name}</p>
                  <p className="text-xs text-slate-500">
                    {cat.transaction_count} tx • {cat.is_system_default ? "Default" : "Custom"}
                  </p>
                </div>
              </div>
              {cat.is_system_default ? (
                <Lock className="h-4 w-4 text-slate-400" aria-label="System default" />
              ) : (
                <div className="flex items-center gap-1">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => openEdit(cat)}
                    aria-label={`Edit ${cat.name}`}
                  >
                    <Edit2 className="h-3.5 w-3.5" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      const alternatives = categories.filter(
                        (c) => c.type === cat.type && c.id !== cat.id
                      );
                      setReassignId(alternatives[0]?.id || "");
                      setDeleteTarget(cat);
                    }}
                    aria-label={`Delete ${cat.name}`}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                  </Button>
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>
    );
  };

  const reassignChoices = deleteTarget
    ? categories.filter((c) => c.type === deleteTarget.type && c.id !== deleteTarget.id)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Use built-in system categories or create custom categories tailored to your spending.
        </p>
        <Button onClick={openCreate}>
          <Plus className="h-4 w-4" />
          New Category
        </Button>
      </div>

      {isLoading ? (
        <Card className="p-8 text-center text-sm text-slate-500">Loading categories...</Card>
      ) : (
        <div className="space-y-6">
          {renderGroup("Expense Categories", "expense")}
          {renderGroup("Income Categories", "income")}
        </div>
      )}

      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editing ? "Edit Custom Category" : "Create Custom Category"}
      >
        <form onSubmit={handleSubmit((v) => saveMutation.mutate(v))} className="space-y-4">
          <div>
            <label htmlFor="cat-name" className="mb-1 block text-sm font-medium">
              Category Name
            </label>
            <input
              id="cat-name"
              type="text"
              {...register("name")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              placeholder="e.g. Subscriptions"
            />
            {errors.name && <p className="mt-1 text-xs text-rose-600">{errors.name.message}</p>}
          </div>

          {!editing && (
            <div>
              <label htmlFor="cat-type" className="mb-1 block text-sm font-medium">
                Type
              </label>
              <select
                id="cat-type"
                {...register("type")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800 dark:text-white"
              >
                <option value="expense">Expense</option>
                <option value="income">Income</option>
              </select>
            </div>
          )}

          <div>
            <label htmlFor="cat-color" className="mb-1 block text-sm font-medium">
              Accent Color
            </label>
            <input
              id="cat-color"
              type="color"
              {...register("color")}
              className="h-10 w-20 cursor-pointer rounded border border-slate-300 bg-white p-1 dark:border-slate-700 dark:bg-navy-800"
            />
          </div>

          <div className="flex justify-end gap-3">
            <Button type="button" variant="secondary" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={saveMutation.isPending}>
              {editing ? "Save Changes" : "Create Category"}
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete Custom Category"
      >
        {deleteTarget && (
          <div className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-300">
              Delete category <strong>{deleteTarget.name}</strong>?
              {deleteTarget.transaction_count > 0 && (
                <>
                  {" "}
                  It currently has <strong>{deleteTarget.transaction_count}</strong> transaction(s).
                  Choose a category to safely reassign them to before deletion:
                </>
              )}
            </p>
            {deleteTarget.transaction_count > 0 && (
              <div>
                <label className="mb-1 block text-xs font-medium">Reassign transactions to</label>
                <select
                  value={reassignId}
                  onChange={(e) => setReassignId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-navy-800"
                >
                  {reassignChoices.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="flex justify-end gap-3">
              <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
                Cancel
              </Button>
              <Button
                variant="danger"
                loading={deleteMutation.isPending}
                onClick={() =>
                  deleteMutation.mutate({
                    id: deleteTarget.id,
                    reassign: deleteTarget.transaction_count > 0 ? reassignId : undefined,
                  })
                }
              >
                Confirm Delete
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
