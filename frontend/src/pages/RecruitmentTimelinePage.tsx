import React, { useEffect, useState } from "react";
import { Calendar, GitCommitHorizontal, Mail } from "lucide-react";
import { mailmindApi } from "../services/api";
import type { UnifiedTimelineItem } from "../types/applications";

interface RecruitmentTimelinePageProps {
  onSelectApplication: (applicationId: string) => void;
  onSelectEmail: (emailId: string) => void;
}

export const RecruitmentTimelinePage: React.FC<RecruitmentTimelinePageProps> = ({
  onSelectApplication,
  onSelectEmail,
}) => {
  const [items, setItems] = useState<UnifiedTimelineItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    mailmindApi
      .getUnifiedTimeline(100)
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load timeline."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500">Loading recruitment timeline...</div>;
  }
  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Unified Recruitment Timeline</h2>
        <p className="text-sm text-slate-500">
          Chronological audit trail of every application milestone, interview round, and assessment.
        </p>
      </div>

      {items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
          <GitCommitHorizontal className="mx-auto h-8 w-8 text-slate-300 mb-2" />
          No recruitment timeline events recorded yet.
        </div>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-6">
          <ol className="relative border-l border-slate-200 ml-3 space-y-6 pl-6">
            {items.map((ev) => (
              <li key={ev.event_id} className="relative">
                <span className="absolute -left-[31px] top-1 h-3 w-3 rounded-full bg-brand-600 ring-4 ring-white" />
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-slate-900">{ev.title}</span>
                    {ev.round_number && (
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                        Round {ev.round_number}
                      </span>
                    )}
                    <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
                      {ev.application_status}
                    </span>
                  </div>
                  <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                    <Calendar className="h-3.5 w-3.5" />
                    {new Date(ev.event_at).toLocaleString()}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  <button
                    type="button"
                    onClick={() => onSelectApplication(ev.application_id)}
                    className="font-semibold text-brand-600 hover:underline"
                  >
                    {ev.role_title} at {ev.company_name}
                  </button>
                </p>
                {ev.notes && <p className="mt-1 text-xs text-slate-600">{ev.notes}</p>}
                {ev.source_email_id && (
                  <button
                    type="button"
                    onClick={() => onSelectEmail(ev.source_email_id!)}
                    className="mt-1.5 inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-brand-600"
                  >
                    <Mail className="h-3.5 w-3.5" />
                    <span>View Source Email</span>
                  </button>
                )}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
};

