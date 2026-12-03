export interface EmailTimeSeriesPoint {
  date: string;
  total_emails: number;
  recruitment_emails: number;
}

export interface CategoryCountItem {
  slug: string;
  name: string;
  count: number;
}

export interface FunnelStageItem {
  stage: string;
  count: number;
  percentage_of_total: number;
}

export interface SourceEffectivenessItem {
  source_slug: string;
  source_name: string;
  total_listings: number;
  active_listings: number;
  avg_match_score: number | null;
  linked_applications: number;
}

export interface SkillGapItem {
  skill: string;
  missing_count: number;
  matched_count: number;
}

export interface ResponseLatencyMetrics {
  measured_applications: number;
  avg_first_response_hours: number | null;
  median_first_response_hours: number | null;
  min_first_response_hours: number | null;
  max_first_response_hours: number | null;
}

export interface ScheduleAdherenceMetrics {
  total_assessments: number;
  completed_assessments: number;
  overdue_assessments: number;
  total_interviews: number;
  completed_interviews: number;
  rescheduled_interviews: number;
  cancelled_interviews: number;
  overdue_interviews: number;
  pending_reminders: number;
  sent_reminders: number;
  unread_notifications: number;
}

export interface AnalyticsOverview {
  generated_at: string;
  user_timezone: string;
  email_summary: {
    total_emails: number;
    unread_emails: number;
    uncertain_emails: number;
    corrected_emails: number;
    recruitment_emails: number;
    uncertainty_rate_pct: number;
    correction_rate_pct: number;
  };
  email_time_series: EmailTimeSeriesPoint[];
  category_breakdown: CategoryCountItem[];
  application_total: number;
  application_status_counts: Record<string, number>;
  conversion_funnel: FunnelStageItem[];
  response_latency: ResponseLatencyMetrics;
  source_effectiveness: SourceEffectivenessItem[];
  top_skill_gaps: SkillGapItem[];
  schedule_metrics: ScheduleAdherenceMetrics;
}

export interface SystemReadiness {
  status: string;
  phase: number;
  app_env: string;
  database_ok: boolean;
  database_dialect: string;
  gmail_oauth_configured: boolean;
  gmail_connected: boolean;
  email_classifier_ready: boolean;
  recruitment_classifier_ready: boolean;
  enabled_job_sources: number;
  active_scheduler_jobs: string[];
  checked_at: string;
}

