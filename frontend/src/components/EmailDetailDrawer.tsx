import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Paperclip,
  Sparkles,
  X,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { Category, EmailDetail } from "../types/email";
import { CategoryBadge } from "./CategoryBadge";

interface EmailDetailDrawerProps {
  emailId: string | null;
  categories: Category[];
  onClose: () => void;
  onUpdated: () => void;
}

export const EmailDetailDrawer: React.FC<EmailDetailDrawerProps> = ({
  emailId,
  categories,
  onClose,
  onUpdated,
}) => {
  const [detail, setDetail] = useState<EmailDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<"text" | "html">("text");

  const [selectedSlug, setSelectedSlug] = useState("");
  const [selectedLabels, setSelectedLabels] = useState<string[]>([]);
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!emailId) {
      setDetail(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    setSaveMessage(null);
    mailmindApi
      .getEmailDetail(emailId)
      .then((res) => {
        if (cancelled) return;
        setDetail(res);
        setSelectedSlug(res.effective_category.slug);
        setSelectedLabels(
          res.latest_correction?.corrected_labels.length
            ? res.latest_correction.corrected_labels
            : res.classification?.predicted_labels.map((l) => l.slug) ?? [
                res.effective_category.slug,
              ]
        );
        setReason(res.latest_correction?.reason ?? "");
        setViewMode(res.body_html_sanitized ? "html" : "text");
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load email.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [emailId]);

  if (!emailId) return null;

  const toggleExtraLabel = (slug: string) => {
    setSelectedLabels((prev) =>
      prev.includes(slug) ? prev.filter((item) => item !== slug) : [...prev, slug]
    );
  };

  const handleSaveCorrection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !selectedSlug) return;
    setSaving(true);
    setSaveMessage(null);
    setError(null);
    try {
      const normalizedLabels = Array.from(new Set([selectedSlug, ...selectedLabels]));
      const updated = await mailmindApi.correctEmailCategory(detail.id, {
        corrected_category_slug: selectedSlug,
        corrected_labels: normalizedLabels,
        reason: reason.trim() || undefined,
      });
      setDetail(updated);
      setSaveMessage("Category correction saved. Original ML prediction history preserved.");
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save correction.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Email Details"
    >
      <div className="relative flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="min-w-0 pr-4">
            <h2 className="truncate text-lg font-semibold text-slate-900">
              {detail?.subject || "Loading email..."}
            </h2>
            {detail && (
              <p className="mt-0.5 truncate text-xs text-slate-500">
                From: {detail.sender} • {new Date(detail.received_at).toLocaleString()}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close detail view"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading && (
            <div className="py-12 text-center text-sm text-slate-500">Loading email details...</div>
          )}
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {detail && (
            <>
              {/* Classification & Confidence Card */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-brand-600" />
                    <span className="text-sm font-semibold text-slate-800">
                      Classification Intelligence
                    </span>
                    <CategoryBadge
                      name={detail.effective_category.name}
                      color={detail.effective_category.color}
                      size="md"
                    />
                    {detail.has_correction && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700 border border-emerald-200">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        User Verified
                      </span>
                    )}
                  </div>

                  {detail.classification && (
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-medium text-slate-600">
                        Model Confidence:{" "}
                        <strong className="text-slate-900">
                          {Math.round(detail.classification.confidence_score * 100)}%
                        </strong>
                      </span>
                      {detail.classification.is_uncertain && !detail.has_correction && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 border border-amber-200">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Needs Review
                        </span>
                      )}
                    </div>
                  )}
                </div>

                {detail.classification && (
                  <div className="text-xs text-slate-600 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-medium text-slate-700">Original ML labels:</span>
                      {detail.classification.predicted_labels.map((lbl) => (
                        <span
                          key={lbl.slug}
                          className="rounded bg-white px-2 py-0.5 border border-slate-200 text-slate-700"
                        >
                          {lbl.category} ({Math.round(lbl.score * 100)}%)
                        </span>
                      ))}
                    </div>
                    <p className="text-slate-500">
                      Model: {detail.classification.model_version} (
                      {detail.classification.explanation?.model || "ML"})
                    </p>
                  </div>
                )}
              </div>

              {/* Manual Correction Form */}
              <form
                onSubmit={handleSaveCorrection}
                className="rounded-xl border border-slate-200 bg-white p-4 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-800">
                    Manual Category Correction
                  </h3>
                  <span className="text-xs text-slate-500">
                    Preserves original prediction for retraining
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">
                      Primary Category
                    </label>
                    <select
                      value={selectedSlug}
                      onChange={(e) => setSelectedSlug(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                    >
                      {categories.map((cat) => (
                        <option key={cat.slug} value={cat.slug}>
                          {cat.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">
                      Note / Reason (optional)
                    </label>
                    <input
                      type="text"
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder="e.g., Recruiter outreach from agency"
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <span className="block text-xs font-medium text-slate-600 mb-1.5">
                    Additional Multi-Label Tags
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {categories.map((cat) => {
                      const active = selectedLabels.includes(cat.slug) || selectedSlug === cat.slug;
                      return (
                        <button
                          key={cat.slug}
                          type="button"
                          onClick={() => toggleExtraLabel(cat.slug)}
                          className={`rounded-full px-2.5 py-0.5 text-xs font-medium border transition ${
                            active
                              ? "border-brand-500 bg-brand-50 text-brand-700"
                              : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
                          }`}
                        >
                          {cat.name}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {saveMessage && (
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
                    {saveMessage}
                  </div>
                )}

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
                  >
                    {saving ? "Saving..." : "Save Category Correction"}
                  </button>
                </div>
              </form>

              {/* Metadata & Attachments */}
              <div className="rounded-xl border border-slate-200 p-4 text-xs text-slate-600 space-y-1.5">
                {detail.recipients.length > 0 && (
                  <p>
                    <span className="font-medium text-slate-700">To:</span>{" "}
                    {detail.recipients.join(", ")}
                  </p>
                )}
                {detail.cc.length > 0 && (
                  <p>
                    <span className="font-medium text-slate-700">CC:</span> {detail.cc.join(", ")}
                  </p>
                )}
                {detail.attachments_meta.length > 0 && (
                  <div className="pt-1">
                    <span className="inline-flex items-center gap-1 font-medium text-slate-700">
                      <Paperclip className="h-3.5 w-3.5" />
                      Attachments ({detail.attachments_meta.length}):
                    </span>
                    <ul className="mt-1 flex flex-wrap gap-2">
                      {detail.attachments_meta.map((att, idx) => (
                        <li
                          key={`${att.filename}-${idx}`}
                          className="rounded-md bg-slate-100 px-2.5 py-1 text-slate-700"
                        >
                          {att.filename} ({Math.max(1, Math.round(att.size / 1024))} KB)
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {/* Email Body */}
              <div className="rounded-xl border border-slate-200 bg-white">
                <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Message Content
                  </span>
                  {detail.body_html_sanitized && (
                    <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
                      <button
                        type="button"
                        onClick={() => setViewMode("html")}
                        className={`rounded-md px-2.5 py-1 font-medium ${
                          viewMode === "html"
                            ? "bg-white text-slate-900 shadow-xs"
                            : "text-slate-600"
                        }`}
                      >
                        Sanitized HTML
                      </button>
                      <button
                        type="button"
                        onClick={() => setViewMode("text")}
                        className={`rounded-md px-2.5 py-1 font-medium ${
                          viewMode === "text"
                            ? "bg-white text-slate-900 shadow-xs"
                            : "text-slate-600"
                        }`}
                      >
                        Plain Text
                      </button>
                    </div>
                  )}
                </div>
                <div className="p-4 text-sm text-slate-800">
                  {viewMode === "html" && detail.body_html_sanitized ? (
                    <div
                      className="email-html-frame overflow-x-auto"
                      dangerouslySetInnerHTML={{ __html: detail.body_html_sanitized }}
                    />
                  ) : (
                    <pre className="whitespace-pre-wrap font-sans leading-relaxed text-slate-700">
                      {detail.body_text || detail.snippet || "(Empty message body)"}
                    </pre>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

