import React, { useEffect, useState } from "react";
import {
  Building2,
  Clock,
  ExternalLink,
  MapPin,
  RefreshCw,
  X,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type { JobListingDetail } from "../types/jobs";
import type { JobAnalysis } from "../types/matching";

interface JobDetailDrawerProps {
  jobId: string | null;
  onClose: () => void;
  onUpdated: () => void;
}

export const JobDetailDrawer: React.FC<JobDetailDrawerProps> = ({
  jobId,
  onClose,
  onUpdated,
}) => {
  const [detail, setDetail] = useState<JobListingDetail | null>(null);
  const [analysis, setAnalysis] = useState<JobAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [trackingMsg, setTrackingMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) {
      setDetail(null);
      setAnalysis(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    setTrackingMsg(null);
    Promise.all([mailmindApi.getJobDetail(jobId), mailmindApi.getJobAnalysis(jobId)])
      .then(([res, ana]) => {
        if (!cancelled) {
          setDetail(res);
          setAnalysis(ana);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load job details.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [jobId]);

  if (!jobId) return null;

  const handleTrackJob = async (status: "Saved" | "Applied") => {
    if (!detail) return;
    if (
      status === "Applied" &&
      !window.confirm(`Confirm you have applied to ${detail.title} at ${detail.company_name}?`)
    ) {
      return;
    }
    setError(null);
    setTrackingMsg(null);
    try {
      await mailmindApi.createApplication({
        job_listing_id: detail.id,
        status,
      });
      setTrackingMsg(`Job added to Applications with status "${status}".`);
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not track job.");
    }
  };

  const handleVerifyFreshness = async () => {
    if (!detail) return;
    setVerifying(true);
    setError(null);
    try {
      const updated = await mailmindApi.verifyJobFreshness(detail.id);
      setDetail(updated);
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification check failed.");
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Job Listing Details"
    >
      <div className="relative flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div className="min-w-0 pr-4">
            <h2 className="truncate text-lg font-semibold text-slate-900">
              {detail?.title || "Loading job..."}
            </h2>
            {detail && (
              <p className="mt-0.5 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                <span className="inline-flex items-center gap-1 font-medium text-slate-700">
                  <Building2 className="h-3.5 w-3.5" />
                  {detail.company_name}
                </span>
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  {detail.location || "Location unspecified"}
                </span>
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
            aria-label="Close job detail"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {loading && <p className="text-sm text-slate-500">Loading job details...</p>}
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {detail && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="rounded-full bg-white border border-slate-200 px-2.5 py-1 font-medium capitalize text-slate-700">
                    {detail.work_mode}
                  </span>
                  <span className="rounded-full bg-white border border-slate-200 px-2.5 py-1 font-medium capitalize text-slate-700">
                    {detail.employment_type.replace("_", " ")}
                  </span>
                  {detail.experience_level && (
                    <span className="rounded-full bg-white border border-slate-200 px-2.5 py-1 font-medium capitalize text-slate-700">
                      Level: {detail.experience_level}
                    </span>
                  )}
                  {detail.salary_text && (
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-1 font-medium text-emerald-800">
                      {detail.salary_text}
                    </span>
                  )}
                  <span
                    className={`rounded-full px-2.5 py-1 font-semibold capitalize ${
                      detail.availability_status === "active"
                        ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                        : detail.availability_status === "expired"
                        ? "bg-red-50 text-red-700 border border-red-200"
                        : "bg-amber-50 text-amber-800 border border-amber-200"
                    }`}
                  >
                    {detail.availability_status}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleTrackJob("Saved")}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    Save Job
                  </button>
                  <button
                    type="button"
                    onClick={() => handleTrackJob("Applied")}
                    className="rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                  >
                    Confirm Applied
                  </button>
                  <button
                    type="button"
                    onClick={handleVerifyFreshness}
                    disabled={verifying}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${verifying ? "animate-spin" : ""}`} />
                    <span>Verify Link</span>
                  </button>
                  <a
                    href={detail.original_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                  >
                    <span>Open Original Listing</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>

              {trackingMsg && (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                  {trackingMsg}
                </div>
              )}

              {/* Freshness & Provenance */}
              <div className="rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
                <div className="flex flex-wrap gap-4 text-slate-600">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" />
                    Discovered: {new Date(detail.first_discovered_at).toLocaleString()}
                  </span>
                  <span>
                    Last Verified: {new Date(detail.last_verified_at).toLocaleString()}
                  </span>
                  {detail.published_at && (
                    <span>Published: {new Date(detail.published_at).toLocaleDateString()}</span>
                  )}
                </div>

                <div>
                  <p className="font-semibold text-slate-800 mb-1.5">
                    Discovered Sources &amp; Attribution ({detail.sources.length})
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {detail.sources.map((src) => (
                      <a
                        key={`${src.source_slug}-${src.external_job_id}`}
                        href={src.original_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-slate-700 hover:border-brand-400 hover:text-brand-700"
                      >
                        <span>{src.attribution_text || src.source_name}</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                </div>
              </div>

              {/* Structured JD Analysis */}
              {analysis && (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-semibold uppercase tracking-wide text-slate-700">
                      Structured JD Requirements
                    </h3>
                    <span className="text-slate-500">
                      {analysis.min_experience_years !== null
                        ? `Min Exp: ${analysis.min_experience_years}+ yrs`
                        : "Experience: Unspecified"}{" "}
                      • Education:{" "}
                      {analysis.required_education ? analysis.required_education : "Unspecified"}
                    </span>
                  </div>
                  {analysis.required_skills.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-medium text-slate-700">Required:</span>
                      {analysis.required_skills.map((sk) => (
                        <span
                          key={`req-${sk}`}
                          className="rounded bg-white border border-slate-200 px-2 py-0.5 text-slate-800"
                        >
                          {sk}
                        </span>
                      ))}
                    </div>
                  )}
                  {analysis.preferred_skills.length > 0 && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-medium text-slate-700">Preferred:</span>
                      {analysis.preferred_skills.map((sk) => (
                        <span
                          key={`pref-${sk}`}
                          className="rounded bg-amber-50 border border-amber-200 px-2 py-0.5 text-amber-800"
                        >
                          {sk}
                        </span>
                      ))}
                    </div>
                  )}
                  {analysis.responsibilities.length > 0 && (
                    <div>
                      <span className="font-medium text-slate-700">Key Responsibilities:</span>
                      <ul className="mt-1 list-disc pl-4 text-slate-600 space-y-0.5">
                        {analysis.responsibilities.slice(0, 4).map((resp, idx) => (
                          <li key={idx}>{resp}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Skills */}
              {detail.skills.length > 0 && (
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                    Extracted Skills &amp; Tags
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {detail.skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-md bg-indigo-50 border border-indigo-100 px-2.5 py-1 text-xs font-medium text-indigo-800"
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Job Description */}
              <div className="rounded-xl border border-slate-200 bg-white">
                <div className="border-b border-slate-200 px-4 py-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Job Description
                </div>
                <div className="p-4 text-sm text-slate-800">
                  {detail.description_html_sanitized ? (
                    <div
                      className="email-html-frame overflow-x-auto leading-relaxed"
                      dangerouslySetInnerHTML={{ __html: detail.description_html_sanitized }}
                    />
                  ) : (
                    <pre className="whitespace-pre-wrap font-sans leading-relaxed text-slate-700">
                      {detail.description_text || "(No description provided by source)"}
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

