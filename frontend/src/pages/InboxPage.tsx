import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  Paperclip,
  Search,
  Star,
} from "lucide-react";
import { CategoryBadge } from "../components/CategoryBadge";
import { mailmindApi } from "../services/api";
import type { Category, PaginatedEmails } from "../types/email";

interface InboxPageProps {
  categories: Category[];
  refreshToken: number;
  onSelectEmail: (emailId: string) => void;
}

export const InboxPage: React.FC<InboxPageProps> = ({
  categories,
  refreshToken,
  onSelectEmail,
}) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [category, setCategory] = useState(searchParams.get("category") ?? "");
  const [searchInput, setSearchInput] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [importantOnly, setImportantOnly] = useState(false);
  const [uncertainOnly, setUncertainOnly] = useState(false);
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedEmails | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const paramCat = searchParams.get("category") ?? "";
    setCategory(paramCat);
    setPage(1);
  }, [searchParams]);

  const loadEmails = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await mailmindApi.getEmails({
        page,
        page_size: 20,
        category: category || undefined,
        search: appliedSearch || undefined,
        unread_only: unreadOnly,
        important_only: importantOnly,
        uncertain_only: uncertainOnly,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inbox.");
    } finally {
      setLoading(false);
    }
  }, [page, category, appliedSearch, unreadOnly, importantOnly, uncertainOnly, refreshToken]);

  useEffect(() => {
    void loadEmails();
  }, [loadEmails]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setAppliedSearch(searchInput.trim());
  };

  const handleCategoryChange = (slug: string) => {
    setCategory(slug);
    setPage(1);
    if (slug) {
      setSearchParams({ category: slug });
    } else {
      setSearchParams({});
    }
  };

  return (
    <div className="space-y-4">
      {/* Filter Bar */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
        <div className="flex flex-col gap-3 md:flex-row md:items-center">
          <form onSubmit={handleSearchSubmit} className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Search subject, sender, or email content..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-20 text-sm focus:border-brand-500 focus:outline-none"
            />
            <button
              type="submit"
              className="absolute right-1.5 top-1.5 rounded-md bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200"
            >
              Search
            </button>
          </form>

          <select
            value={category}
            onChange={(e) => handleCategoryChange(e.target.value)}
            aria-label="Filter by category"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-brand-500 focus:outline-none"
          >
            <option value="">All Categories</option>
            {categories.map((cat) => (
              <option key={cat.slug} value={cat.slug}>
                {cat.name}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setUnreadOnly((v) => !v);
              setPage(1);
            }}
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              unreadOnly
                ? "border-brand-500 bg-brand-50 text-brand-700"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            Unread Only
          </button>
          <button
            type="button"
            onClick={() => {
              setImportantOnly((v) => !v);
              setPage(1);
            }}
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              importantOnly
                ? "border-amber-500 bg-amber-50 text-amber-800"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            Important
          </button>
          <button
            type="button"
            onClick={() => {
              setUncertainOnly((v) => !v);
              setPage(1);
            }}
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              uncertainOnly
                ? "border-rose-500 bg-rose-50 text-rose-700"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            Low Confidence / Needs Review
          </button>
          {(category || appliedSearch || unreadOnly || importantOnly || uncertainOnly) && (
            <button
              type="button"
              onClick={() => {
                setCategory("");
                setSearchInput("");
                setAppliedSearch("");
                setUnreadOnly(false);
                setImportantOnly(false);
                setUncertainOnly(false);
                setSearchParams({});
                setPage(1);
              }}
              className="text-xs font-medium text-slate-500 hover:text-slate-800 ml-auto"
            >
              Reset filters
            </button>
          )}
        </div>
      </div>

      {/* Email List */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading emails...</div>
        ) : error ? (
          <div className="p-6 text-sm text-red-700 bg-red-50">{error}</div>
        ) : !data || data.items.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500">
            <p className="font-medium text-slate-700">No matching emails found.</p>
            <p className="mt-1 text-xs text-slate-400">
              Try adjusting your filters or synchronizing your Gmail inbox in Settings.
            </p>
          </div>
        ) : (
          <>
            <ul className="divide-y divide-slate-100">
              {data.items.map((email) => (
                <li key={email.id}>
                  <button
                    type="button"
                    onClick={() => onSelectEmail(email.id)}
                    className={`flex w-full flex-col gap-2 px-5 py-4 text-left transition hover:bg-slate-50 sm:flex-row sm:items-center sm:justify-between ${
                      !email.is_read ? "bg-indigo-50/30" : ""
                    }`}
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex items-center gap-2">
                        {!email.is_read && (
                          <span className="h-2 w-2 rounded-full bg-brand-600 shrink-0" />
                        )}
                        {email.is_important && (
                          <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-500 shrink-0" />
                        )}
                        <span
                          className={`truncate text-sm ${
                            !email.is_read ? "font-bold text-slate-900" : "font-medium text-slate-800"
                          }`}
                        >
                          {email.subject}
                        </span>
                        {email.has_attachments && (
                          <Paperclip className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                        )}
                      </div>
                      <p className="truncate text-xs text-slate-500">
                        <span className="font-medium text-slate-700">{email.sender}</span> —{" "}
                        {email.snippet}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <CategoryBadge
                        name={email.effective_category.name}
                        color={email.effective_category.color}
                      />
                      {email.has_correction ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 border border-emerald-200">
                          <CheckCircle2 className="h-3 w-3" />
                          Verified
                        </span>
                      ) : email.classification ? (
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium border ${
                            email.classification.is_uncertain
                              ? "bg-amber-50 text-amber-800 border-amber-200"
                              : "bg-slate-50 text-slate-600 border-slate-200"
                          }`}
                        >
                          {email.classification.is_uncertain && (
                            <AlertTriangle className="h-3 w-3" />
                          )}
                          {Math.round(email.classification.confidence_score * 100)}%
                        </span>
                      ) : null}
                      <span className="text-xs text-slate-400 min-w-[76px] text-right">
                        {new Date(email.received_at).toLocaleDateString()}
                      </span>
                    </div>
                  </button>
                </li>
              ))}
            </ul>

            <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-600">
              <span>
                Showing page {data.page} of {data.total_pages} ({data.total} total)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded-md border border-slate-300 bg-white px-3 py-1 font-medium disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-md border border-slate-300 bg-white px-3 py-1 font-medium disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

