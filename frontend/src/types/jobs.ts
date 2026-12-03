export interface JobSource {
  id: number;
  slug: string;
  name: string;
  base_url: string;
  requires_api_key: boolean;
  is_enabled: boolean;
  availability_status: string;
  last_synced_at: string | null;
  last_error: string | null;
  consecutive_failures: number;
  attribution_text: string;
}

export interface JobListingSourceLink {
  source_slug: string;
  source_name: string;
  external_job_id: string;
  original_url: string;
  attribution_text: string;
  last_seen_at: string;
}

export interface JobListingSummary {
  id: string;
  title: string;
  company_name: string;
  location: string;
  work_mode: string;
  employment_type: string;
  experience_level: string | null;
  salary_text: string | null;
  original_url: string;
  primary_source_slug: string;
  primary_source_name: string;
  source_count: number;
  skills: string[];
  published_at: string | null;
  first_discovered_at: string;
  last_verified_at: string;
  availability_status: string;
}

export interface JobListingDetail extends JobListingSummary {
  description_text: string;
  description_html_sanitized: string;
  source_updated_at: string | null;
  expires_at: string | null;
  sources: JobListingSourceLink[];
}

export interface PaginatedJobs {
  items: JobListingSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface JobSyncLog {
  id: string;
  source_id: number | null;
  trigger_type: string;
  query_params_json: Record<string, unknown>;
  status: string;
  listings_fetched: number;
  listings_new: number;
  listings_deduplicated: number;
  error_summary: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface JobDiscoveryRun {
  status: string;
  listings_fetched: number;
  listings_new: number;
  listings_deduplicated: number;
  source_results: Array<{
    source: string;
    name: string;
    status: string;
    fetched: number;
    new: number;
    deduplicated: number;
    error?: string;
  }>;
  sync_log: JobSyncLog;
}

export interface UserJobPreference {
  target_roles: string[];
  preferred_skills: string[];
  experience_level: string;
  preferred_locations: string[];
  work_modes: string[];
  employment_types: string[];
  min_salary: number | null;
  salary_currency: string;
  auto_sync_enabled: boolean;
  updated_at: string | null;
}

