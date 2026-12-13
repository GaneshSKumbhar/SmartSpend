import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Eye, FileText, Trash2, Upload } from "lucide-react";
import { receiptApi } from "../../api/endpoints";
import { ApiError } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import type { ReceiptDetail, Transaction } from "../../types/api";
import { formatBytes, formatCurrency, formatDate } from "../../utils/format";
import { Badge, Button, Modal } from "../ui/Primitives";

export function TransactionDetailModal({
  transaction,
  onClose,
}: {
  transaction: Transaction | null;
  onClose: () => void;
}) {
  const { user } = useAuth();
  const { showToast } = useToast();
  const queryClient = useQueryClient();
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewTitle, setPreviewTitle] = useState<string>("");

  const { data: receipts = [] } = useQuery({
    queryKey: ["receipts", transaction?.id],
    queryFn: () => receiptApi.list(transaction!.id),
    enabled: Boolean(transaction),
  });

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const uploadMutation = useMutation({
    mutationFn: (file: File) => receiptApi.upload(transaction!.id, file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["receipts", transaction?.id] });
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      showToast("Receipt uploaded securely.");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to upload receipt.", "error");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (receiptId: string) => receiptApi.delete(receiptId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["receipts", transaction?.id] });
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      showToast("Receipt removed.");
    },
    onError: (err) => {
      showToast(err instanceof ApiError ? err.message : "Failed to delete receipt.", "error");
    },
  });

  const handleDownload = async (receipt: ReceiptDetail) => {
    try {
      const blob = await receiptApi.downloadBlob(receipt.id, false);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = receipt.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      showToast("Could not download receipt.", "error");
    }
  };

  const handlePreview = async (receipt: ReceiptDetail) => {
    if (!receipt.mime_type.startsWith("image/")) {
      await handleDownload(receipt);
      return;
    }
    try {
      const blob = await receiptApi.downloadBlob(receipt.id, true);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(URL.createObjectURL(blob));
      setPreviewTitle(receipt.original_filename);
    } catch {
      showToast("Could not preview receipt image.", "error");
    }
  };

  if (!transaction) return null;

  return (
    <Modal open={Boolean(transaction)} onClose={onClose} title="Transaction Details" maxWidth="max-w-xl">
      <div className="space-y-5">
        <div className="flex items-start justify-between gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-navy-800">
          <div>
            <Badge variant={transaction.type === "income" ? "success" : "neutral"}>
              {transaction.type}
            </Badge>
            <h3 className="mt-2 text-lg font-semibold text-slate-900 dark:text-white">
              {transaction.title}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {transaction.category_name} • {transaction.payment_method} •{" "}
              {formatDate(transaction.transaction_date)}
            </p>
          </div>
          <p
            className={`text-xl font-bold tabular-nums ${
              transaction.type === "income" ? "text-emerald-600" : "text-slate-900 dark:text-white"
            }`}
          >
            {transaction.type === "income" ? "+" : "-"}
            {formatCurrency(transaction.amount, user?.default_currency)}
          </p>
        </div>

        {transaction.notes && (
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Notes</p>
            <p className="mt-1 text-sm text-slate-700 dark:text-slate-300">{transaction.notes}</p>
          </div>
        )}

        <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
          <div className="mb-3 flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
              Receipt Attachments ({receipts.length})
            </h4>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-700">
              <Upload className="h-3.5 w-3.5" />
              {uploadMutation.isPending ? "Uploading..." : "Attach Receipt"}
              <input
                type="file"
                className="hidden"
                accept="image/jpeg,image/png,image/webp,application/pdf"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) uploadMutation.mutate(file);
                  e.target.value = "";
                }}
              />
            </label>
          </div>

          {receipts.length === 0 ? (
            <p className="rounded-lg border border-dashed border-slate-300 p-4 text-center text-xs text-slate-500 dark:border-slate-700">
              No receipts attached yet. Accepted: JPEG, PNG, WEBP, PDF (max 5 MB).
            </p>
          ) : (
            <ul className="space-y-2">
              {receipts.map((r) => (
                <li
                  key={r.id}
                  className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-sm dark:border-slate-800"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <FileText className="h-4 w-4 shrink-0 text-teal-600" />
                    <div className="min-w-0">
                      <p className="truncate font-medium text-slate-800 dark:text-slate-200">
                        {r.original_filename}
                      </p>
                      <p className="text-xs text-slate-500">
                        {formatBytes(r.file_size_bytes)} • {r.storage_backend.toUpperCase()}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    {r.mime_type.startsWith("image/") && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => handlePreview(r)}
                        aria-label={`Preview ${r.original_filename}`}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                    )}
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDownload(r)}
                      aria-label={`Download ${r.original_filename}`}
                    >
                      <Download className="h-4 w-4" />
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => deleteMutation.mutate(r.id)}
                      aria-label={`Delete ${r.original_filename}`}
                    >
                      <Trash2 className="h-4 w-4 text-rose-500" />
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {previewUrl && (
            <div className="mt-4 rounded-xl border border-slate-200 p-3 dark:border-slate-700">
              <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-500">
                <span>Preview: {previewTitle}</span>
                <button
                  type="button"
                  className="text-teal-600 hover:underline"
                  onClick={() => {
                    URL.revokeObjectURL(previewUrl);
                    setPreviewUrl(null);
                  }}
                >
                  Close preview
                </button>
              </div>
              <img
                src={previewUrl}
                alt={previewTitle}
                className="max-h-72 w-full rounded-lg object-contain bg-slate-100 dark:bg-navy-950"
              />
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
