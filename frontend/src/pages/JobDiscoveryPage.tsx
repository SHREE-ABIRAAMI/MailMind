import React, { useCallback, useEffect, useState } from "react";
import {
  Briefcase,
  Building2,
  ExternalLink,
  Globe,
  Layers,
  MapPin,
  RefreshCw,
  Search,
} from "lucide-react";
import { mailmindApi } from "../services/api";
import type {
  JobDiscoveryRun,
  JobSource,
  PaginatedJobs,
} from "../types/jobs";

interface JobDiscoveryPageProps {
  onSelectJob: (jobId: string) => void;
  refreshToken: number;
}

export const JobDiscoveryPage: React.FC<JobDiscoveryPageProps> = ({
  onSelectJob,
  refreshToken,
}) => {
  const [keywords, setKeywords] = useState("");
  const [location, setLocation] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [page, setPage] = useState(1);

  const [jobsData, setJobsData] = useState<PaginatedJobs | null>(null);
  const [sources, setSources] = useState<JobSource[]>([]);
  const [loading, setLoading] = useState(true);
  const [discovering, setDiscovering] = useState(false);
  const [lastRun, setLastRun] = useState<JobDiscoveryRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [jobsRes, srcRes] = await Promise.all([
        mailmindApi.getJobs({
          page,
          page_size: 20,
          search: keywords.trim() || undefined,
          location: location.trim() || undefined,
          work_mode: workMode || undefined,
          employment_type: employmentType || undefined,
          source: sourceFilter || undefined,
        }),
        mailmindApi.getJobSources(),
      ]);
      setJobsData(jobsRes);
      setSources(srcRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load discovered jobs.");
    } finally {
      setLoading(false);
    }
  }, [page, keywords, location, workMode, employmentType, sourceFilter, refreshToken]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleDiscoverLive = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setDiscovering(true);
    setError(null);
    try {
      const res = await mailmindApi.discoverJobs({
        keywords: keywords.trim(),
        location: location.trim(),
        work_mode: workMode,
        employment_type: employmentType,
        limit_per_source: 20,
      });
      setLastRun(res);
      setPage(1);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Live job discovery failed.");
    } finally {
      setDiscovering(false);
    }
  };

  const handleToggleSource = async (src: JobSource) => {
    try {
      await mailmindApi.toggleJobSource(src.slug, !src.is_enabled);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update source status.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Live Discovery & Filter Controls */}
      <form
        onSubmit={handleDiscoverLive}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Dynamic Job Discovery</h2>
            <p className="text-xs text-slate-500">
              Search and ingest live listings from configured external job APIs with cross-source
              deduplication.
            </p>
          </div>
          <button
            type="submit"
            disabled={discovering}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${discovering ? "animate-spin" : ""}`} />
            <span>{discovering ? "Fetching Live Jobs..." : "Fetch Live Jobs"}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={keywords}
              onChange={(e) => {
                setKeywords(e.target.value);
                setPage(1);
              }}
              placeholder="Role, skill, or company (e.g. Python, Backend)"
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>
          <input
            type="text"
            value={location}
            onChange={(e) => {
              setLocation(e.target.value);
              setPage(1);
            }}
            placeholder="Location (e.g. India, Remote)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
          />
          <select
            value={workMode}
            onChange={(e) => {
              setWorkMode(e.target.value);
              setPage(1);
            }}
            aria-label="Work Mode"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
          >
            <option value="">All Work Modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
          </select>
          <select
            value={employmentType}
            onChange={(e) => {
              setEmploymentType(e.target.value);
              setPage(1);
            }}
            aria-label="Employment Type"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
          >
            <option value="">All Types</option>
            <option value="full_time">Full Time</option>
            <option value="internship">Internship</option>
            <option value="contract">Contract</option>
            <option value="part_time">Part Time</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
          <span className="font-medium text-slate-600">Sources:</span>
          <button
            type="button"
            onClick={() => {
              setSourceFilter("");
              setPage(1);
            }}
            className={`rounded-full px-3 py-1 border ${
              !sourceFilter
                ? "border-brand-500 bg-brand-50 text-brand-700 font-semibold"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            All
          </button>
          {sources.map((src) => (
            <button
              key={src.slug}
              type="button"
              onClick={() => {
                setSourceFilter(src.slug === sourceFilter ? "" : src.slug);
                setPage(1);
              }}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 border ${
                sourceFilter === src.slug
                  ? "border-brand-500 bg-brand-50 text-brand-700 font-semibold"
                  : "border-slate-200 bg-slate-50 text-slate-600"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  src.availability_status === "available"
                    ? "bg-emerald-500"
                    : src.availability_status === "unconfigured"
                    ? "bg-slate-400"
                    : "bg-amber-500"
                }`}
              />
              <span>{src.name}</span>
            </button>
          ))}
        </div>
      </form>

      {lastRun && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-4 text-xs text-indigo-950 space-y-2">
          <p className="font-semibold">
            Discovery Run ({lastRun.status.toUpperCase()}): {lastRun.listings_fetched} fetched •{" "}
            {lastRun.listings_new} new • {lastRun.listings_deduplicated} cross-source deduplicated
          </p>
          <div className="flex flex-wrap gap-2">
            {lastRun.source_results.map((sr) => (
              <span
                key={sr.source}
                className="rounded-md bg-white px-2.5 py-1 border border-indigo-100 text-slate-700"
              >
                {sr.name}: <strong>{sr.status}</strong> ({sr.fetched} fetched, {sr.new} new)
              </span>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Results List */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading job listings...</div>
        ) : !jobsData || jobsData.items.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500 space-y-2">
            <Briefcase className="mx-auto h-8 w-8 text-slate-300" />
            <p className="font-medium text-slate-700">No job listings stored matching filters.</p>
            <p className="text-xs text-slate-400">
              Click <strong>Fetch Live Jobs</strong> above to retrieve real opportunities from
              Remotive, Arbeitnow, Jobicy, and configured India providers.
            </p>
          </div>
        ) : (
          <>
            <ul className="divide-y divide-slate-100">
              {jobsData.items.map((job) => (
                <li
                  key={job.id}
                  className="flex flex-col gap-3 p-5 hover:bg-slate-50 transition sm:flex-row sm:items-center sm:justify-between"
                >
                  <button
                    type="button"
                    onClick={() => onSelectJob(job.id)}
                    className="min-w-0 flex-1 text-left space-y-1.5"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-base font-semibold text-slate-900">{job.title}</span>
                      {job.source_count > 1 && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 border border-indigo-200">
                          <Layers className="h-3 w-3" />
                          {job.source_count} sources
                        </span>
                      )}
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-medium capitalize ${
                          job.availability_status === "active"
                            ? "bg-emerald-50 text-emerald-700"
                            : job.availability_status === "expired"
                            ? "bg-red-50 text-red-700"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {job.availability_status}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
                      <span className="inline-flex items-center gap-1 font-medium text-slate-800">
                        <Building2 className="h-3.5 w-3.5 text-slate-400" />
                        {job.company_name}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5 text-slate-400" />
                        {job.location || "Unspecified"}
                      </span>
                      <span className="inline-flex items-center gap-1 capitalize">
                        <Globe className="h-3.5 w-3.5 text-slate-400" />
                        {job.work_mode} • {job.employment_type.replace("_", " ")}
                      </span>
                      <span>Source: {job.primary_source_name}</span>
                    </div>

                    {job.skills.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {job.skills.slice(0, 8).map((skill) => (
                          <span
                            key={skill}
                            className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    )}
                  </button>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onSelectJob(job.id)}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      Details
                    </button>
                    <a
                      href={job.original_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                    >
                      <span>Apply</span>
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </li>
              ))}
            </ul>

            <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-600">
              <span>
                Page {jobsData.page} of {jobsData.total_pages} ({jobsData.total} listings)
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
                  disabled={page >= jobsData.total_pages}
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

      {/* External Source Health Panel */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          External Job Source Availability
        </h3>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {sources.map((src) => (
            <div
              key={src.slug}
              className="flex items-start justify-between rounded-lg border border-slate-200 p-3 text-xs"
            >
              <div className="min-w-0 pr-2 space-y-1">
                <p className="font-semibold text-slate-900">{src.name}</p>
                <p className="text-slate-500">
                  Status:{" "}
                  <strong className="capitalize">{src.availability_status}</strong>
                  {src.requires_api_key ? " (API key)" : " (Public)"}
                </p>
                {src.last_error && (
                  <p className="text-rose-600 truncate" title={src.last_error}>
                    {src.last_error}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => handleToggleSource(src)}
                className={`rounded-md px-2.5 py-1 font-medium border ${
                  src.is_enabled
                    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                    : "border-slate-200 bg-slate-100 text-slate-600"
                }`}
              >
                {src.is_enabled ? "Enabled" : "Disabled"}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

