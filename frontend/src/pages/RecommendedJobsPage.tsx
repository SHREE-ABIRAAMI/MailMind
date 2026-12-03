import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Building2,
  CheckCircle2,
  ExternalLink,
  Info,
  MapPin,
  RefreshCw,
  Sparkles,
  XCircle,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { PaginatedRecommendations } from "../types/matching";

interface RecommendedJobsPageProps {
  onSelectJob: (jobId: string) => void;
}

export const RecommendedJobsPage: React.FC<RecommendedJobsPageProps> = ({
  onSelectJob,
}) => {
  const [search, setSearch] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedRecommendations | null>(null);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await mailmindApi.getRecommendedJobs({
        page,
        page_size: 15,
        min_score: minScore,
        work_mode: workMode || undefined,
        search: search.trim() || undefined,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recommendations.");
    } finally {
      setLoading(false);
    }
  }, [page, minScore, workMode, search]);

  useEffect(() => {
    void loadRecommendations();
  }, [loadRecommendations]);

  const handleRecompute = async () => {
    setRecomputing(true);
    setError(null);
    try {
      await mailmindApi.recomputeMatches();
      await loadRecommendations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to recompute rankings.");
    } finally {
      setRecomputing(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Recommended Jobs &amp; Relevance Ranking
          </h2>
          <p className="text-xs text-slate-500">
            Explainable alignment scores comparing your{" "}
            <Link to="/profile" className="font-medium text-brand-600 hover:underline">
              Candidate Profile
            </Link>{" "}
            against discovered jobs.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRecompute}
          disabled={recomputing}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${recomputing ? "animate-spin" : ""}`} />
          <span>{recomputing ? "Scoring Jobs..." : "Recompute Rankings"}</span>
        </button>
      </div>

      {/* Explicit Disclaimer (Section 3.4) */}
      <div className="flex items-start gap-2.5 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900">
        <Info className="h-4 w-4 shrink-0 mt-0.5 text-sky-600" />
        <span>
          {data?.scoring_disclaimer ||
            "Relevance scores quantify profile-to-listing alignment based on skills, role similarity, experience, location, and qualifications. They do not represent hiring probability."}
        </span>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-3">
        <input
          type="text"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Filter recommendations by role, company, or keyword..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={workMode}
          onChange={(e) => {
            setWorkMode(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Work Modes</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">Onsite</option>
        </select>
        <div className="flex items-center gap-3">
          <label className="text-xs font-medium text-slate-600 whitespace-nowrap">
            Min Score: <strong>{minScore}%</strong>
          </label>
          <input
            type="range"
            min={0}
            max={90}
            step={5}
            value={minScore}
            onChange={(e) => {
              setMinScore(Number(e.target.value));
              setPage(1);
            }}
            className="w-full"
          />
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          Computing and loading ranked recommendations...
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500 space-y-2">
          <Sparkles className="mx-auto h-8 w-8 text-slate-300" />
          <p className="font-medium text-slate-700">No job recommendations available yet.</p>
          <p className="text-xs text-slate-400">
            Update your <Link to="/profile" className="text-brand-600 underline">Candidate Profile</Link>{" "}
            and fetch jobs in{" "}
            <Link to="/jobs" className="text-brand-600 underline">Job Discovery</Link>.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {data.items.map((rec) => (
            <div
              key={rec.job_id}
              className="rounded-xl border border-slate-200 bg-white p-5 space-y-4 shadow-2xs"
            >
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onSelectJob(rec.job_id)}
                      className="text-left text-base font-semibold text-slate-900 hover:text-brand-600"
                    >
                      {rec.title}
                    </button>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                        rec.overall_score >= 70
                          ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                          : rec.overall_score >= 45
                          ? "bg-amber-50 text-amber-800 border border-amber-200"
                          : "bg-slate-100 text-slate-700 border border-slate-200"
                      }`}
                    >
                      {rec.overall_score.toFixed(1)}% Relevance
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1 font-medium text-slate-800">
                      <Building2 className="h-3.5 w-3.5 text-slate-400" />
                      {rec.company_name}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" />
                      {rec.location || "Unspecified"}
                    </span>
                    <span className="capitalize">
                      {rec.work_mode} • {rec.employment_type.replace("_", " ")}
                    </span>
                    <span>via {rec.primary_source_name}</span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={() => onSelectJob(rec.job_id)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                  >
                    Inspect JD
                  </button>
                  <a
                    href={rec.original_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                  >
                    <span>Apply</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>

              {/* Factor Breakdown */}
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-5 text-xs">
                {[
                  { label: "Skills (40%)", val: rec.skill_score },
                  { label: "Role Fit (25%)", val: rec.role_similarity_score },
                  { label: "Experience (15%)", val: rec.experience_score },
                  { label: "Location (10%)", val: rec.location_score },
                  { label: "Quals (10%)", val: rec.qualification_score },
                ].map((f) => (
                  <div key={f.label} className="rounded-lg bg-slate-50 p-2 border border-slate-100">
                    <div className="flex justify-between text-[11px] text-slate-500">
                      <span>{f.label}</span>
                      <strong className="text-slate-800">{f.val.toFixed(0)}%</strong>
                    </div>
                    <div className="mt-1 h-1.5 w-full rounded-full bg-slate-200 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-brand-600"
                        style={{ width: `${Math.min(100, Math.max(0, f.val))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              {/* Skill Gaps & Explanation */}
              <div className="space-y-2 text-xs">
                <p className="text-slate-700 leading-relaxed">{rec.explanation_text}</p>

                <div className="flex flex-wrap gap-1.5">
                  {rec.matched_skills.map((sk) => (
                    <span
                      key={`m-${sk}`}
                      className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-emerald-800 font-medium"
                    >
                      <CheckCircle2 className="h-3 w-3" />
                      {sk}
                    </span>
                  ))}
                  {rec.missing_required_skills.map((sk) => (
                    <span
                      key={`mr-${sk}`}
                      className="inline-flex items-center gap-1 rounded-full bg-rose-50 border border-rose-200 px-2.5 py-0.5 text-rose-800 font-medium"
                    >
                      <XCircle className="h-3 w-3" />
                      Missing (Req): {sk}
                    </span>
                  ))}
                  {rec.missing_preferred_skills.map((sk) => (
                    <span
                      key={`mp-${sk}`}
                      className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-amber-800 font-medium"
                    >
                      Missing (Pref): {sk}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          ))}

          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-5 py-3 text-xs text-slate-600">
            <span>
              Page {data.page} of {data.total_pages} ({data.total} ranked jobs)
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
        </div>
      )}
    </div>
  );
};

