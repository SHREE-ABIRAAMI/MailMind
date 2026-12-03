export const APPLICATION_STATUSES = [
  "Saved",
  "Applied",
  "Application Acknowledged",
  "Shortlisted",
  "Assessment Pending",
  "Assessment Completed",
  "Interview Scheduled",
  "Interview Completed",
  "Offer Received",
  "Rejected",
  "Withdrawn",
  "On Hold",
] as const;

export type ApplicationStatus = (typeof APPLICATION_STATUSES)[number];

export interface RecruitmentEvent {
  id: string;
  application_id: string;
  event_type: string;
  title: string;
  event_at: string;
  round_number: number | null;
  source_email_id: string | null;
  extraction_record_id: string | null;
  notes: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface LinkedEmailBrief {
  association_id: string;
  email_id: string;
  subject: string;
  sender: string;
  received_at: string;
  confidence_score: number;
  confirmation_status: string;
  match_reasons: string[];
}

export interface ApplicationSummary {
  id: string;
  job_listing_id: string | null;
  company_name: string;
  role_title: string;
  external_job_ref: string | null;
  application_reference: string | null;
  location: string | null;
  job_url: string | null;
  source_type: string;
  status: ApplicationStatus;
  current_round: number;
  applied_at: string | null;
  notes: string;
  event_count: number;
  linked_email_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicationDetail extends ApplicationSummary {
  events: RecruitmentEvent[];
  linked_emails: LinkedEmailBrief[];
}

export interface PaginatedApplications {
  items: ApplicationSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PendingAssociation {
  association_id: string;
  email_id: string;
  email_subject: string;
  email_sender: string;
  email_received_at: string;
  recruitment_intent: string | null;
  recruitment_stage: string | null;
  extracted_company: string | null;
  extracted_role: string | null;
  extracted_job_id: string | null;
  confirmation_status: string;
  confidence_score: number;
  match_reasons: string[];
  candidates: Array<{
    application_id: string;
    company_name: string;
    role_title: string;
    score: number;
    reasons: string[];
  }>;
}

export interface UnifiedTimelineItem {
  event_id: string;
  application_id: string;
  company_name: string;
  role_title: string;
  application_status: string;
  event_type: string;
  title: string;
  event_at: string;
  round_number: number | null;
  source_email_id: string | null;
  notes: string | null;
}

