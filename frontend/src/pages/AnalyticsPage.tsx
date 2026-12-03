import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Clock,
  Download,
  Mail,
  ShieldCheck,
  Target,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { mailmindApi } from "../services/api";
import type { AnalyticsOverview, SystemReadiness } from "../types/analytics";

export const AnalyticsPage: React.FC = () => {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [readiness, setReadiness] = useState<SystemReadiness | null>(null);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, sys] = await Promise.all([
        mailmindApi.getAnalyticsOverview(days),
        mailmindApi.getSystemStatus(),
      ]);
      setOverview(ov);
      setReadiness(sys);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recruitment analytics.");
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  const handleDownload = (
    dataset: "applications" | "jobs" | "schedule" | "summary",
    format: "csv" | "json"
  ) => {
    window.open(mailmindApi.getAnalyticsExportUrl(dataset, format), "_blank", "noopener");
  };

  if (loading && !overview) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        Computing recruitment &amp; email analytics...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        {error}
      </div>
    );
  }

  if (!overview) return null;

  return (
    <div className="space-y-6">
      {/* Header & Export Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            Recruitment Analytics &amp; Data Insights
          </h2>
          <p className="text-sm text-slate-500">
            Live database metrics across email classification, job discovery sources, skill gaps, conversion funnel, and response latency.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Analytics lookback window"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>

          <button
            type="button"
            onClick={() => handleDownload("applications", "csv")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            Applications CSV
          </button>

          <button
            type="button"
            onClick={() => handleDownload("jobs", "csv")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            Job Matches CSV
          </button>

          <button
            type="button"
            onClick={() => handleDownload("summary", "json")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
          >
            <Download className="h-3.5 w-3.5" />
            Full JSON Report
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Synced Emails / Recruitment</span>
            <Mail className="h-4 w-4 text-brand-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview.email_summary.total_emails}{" "}
            <span className="text-sm font-medium text-slate-500">
              / {overview.email_summary.recruitment_emails} recruitment
            </span>
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Tracked Applications</span>
            <Target className="h-4 w-4 text-indigo-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">{overview.application_total}</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Avg First Response Latency</span>
            <Clock className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {overview.response_latency.avg_first_response_hours !== null
              ? `${overview.response_latency.avg_first_response_hours}h`
              : "N/A"}
          </p>
          <p className="text-[11px] text-slate-400">
            Across {overview.response_latency.measured_applications} responded applications
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Schedule Adherence</span>
            <Activity className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-lg font-bold text-slate-900">
            {overview.schedule_metrics.completed_interviews}/{overview.schedule_metrics.total_interviews} interviews
          </p>
          <p className="text-[11px] text-slate-500">
            {overview.schedule_metrics.completed_assessments}/{overview.schedule_metrics.total_assessments} assessments •{" "}
            {overview.schedule_metrics.overdue_assessments + overview.schedule_metrics.overdue_interviews} overdue
          </p>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Application Conversion Funnel */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-brand-600" />
            <h3 className="text-sm font-bold text-slate-900">Application Conversion Funnel</h3>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.conversion_funnel} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="stage"
                  width={145}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip />
                <Bar dataKey="count" name="Applications" radius={[0, 4, 4, 0]}>
                  {overview.conversion_funnel.map((_, idx) => (
                    <Cell
                      key={idx}
                      fill={["#4f46e5", "#6366f1", "#0ea5e9", "#8b5cf6", "#10b981", "#059669"][idx % 6]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Email & Recruitment Activity Time Series */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-bold text-slate-900">
            Synchronized Email &amp; Recruitment Trend
          </h3>
          {overview.email_time_series.length === 0 ? (
            <div className="flex h-64 items-center justify-center text-xs text-slate-400">
              No synchronized email volume yet.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.email_time_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="total_emails" name="Total Emails" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                  <Bar
                    dataKey="recruitment_emails"
                    name="Recruitment Emails"
                    fill="#6366f1"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Job Source Effectiveness */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-bold text-slate-900">
            External Job Source Effectiveness
          </h3>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left text-slate-600">
                <tr>
                  <th className="px-3 py-2 font-semibold">Provider</th>
                  <th className="px-3 py-2 font-semibold">Listings</th>
                  <th className="px-3 py-2 font-semibold">Active</th>
                  <th className="px-3 py-2 font-semibold">Avg Match</th>
                  <th className="px-3 py-2 font-semibold">Applied</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {overview.source_effectiveness.map((src) => (
                  <tr key={src.source_slug}>
                    <td className="px-3 py-2 font-medium text-slate-900">{src.source_name}</td>
                    <td className="px-3 py-2">{src.total_listings}</td>
                    <td className="px-3 py-2">{src.active_listings}</td>
                    <td className="px-3 py-2">
                      {src.avg_match_score !== null ? `${src.avg_match_score}%` : "—"}
                    </td>
                    <td className="px-3 py-2">{src.linked_applications}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Top Skill Gaps */}
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-bold text-slate-900">
            Top Candidate Skill Gaps vs. Matched Skills
          </h3>
          {overview.top_skill_gaps.length === 0 ? (
            <div className="flex h-48 items-center justify-center text-xs text-slate-400">
              Run job matching to surface required skill frequency and gaps.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.top_skill_gaps.slice(0, 8)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="skill" tick={{ fontSize: 10 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="matched_count" name="Matched Jobs" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="missing_count" name="Missing Required" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Production System Readiness Card */}
      {readiness && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              <h3 className="text-sm font-bold text-slate-900">
                Platform Readiness Diagnostics (Phase {readiness.phase})
              </h3>
            </div>
            <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-0.5 text-xs font-semibold text-emerald-700">
              {readiness.status.toUpperCase()} • {readiness.database_dialect}
            </span>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 p-3">
              <span className="text-slate-500">Email ML Model</span>
              <p className="mt-1 font-semibold text-slate-900">
                {readiness.email_classifier_ready ? "Artifact Ready" : "Not Trained"}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <span className="text-slate-500">Recruitment Intent Model</span>
              <p className="mt-1 font-semibold text-slate-900">
                {readiness.recruitment_classifier_ready ? "Artifact Ready" : "Not Trained"}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <span className="text-slate-500">Enabled Job Providers</span>
              <p className="mt-1 font-semibold text-slate-900">{readiness.enabled_job_sources}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <span className="text-slate-500">Gmail Connection</span>
              <p className="mt-1 font-semibold text-slate-900">
                {readiness.gmail_connected ? "Connected" : "Awaiting OAuth"}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

