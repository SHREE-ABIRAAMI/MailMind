export type AssessmentStatus = "scheduled" | "completed" | "overdue" | "cancelled" | "skipped";

export type InterviewStatus =
  | "scheduled"
  | "rescheduled"
  | "completed"
  | "cancelled"
  | "overdue"
  | "no_show";

export type ReminderStatus = "pending" | "sent" | "dismissed" | "cancelled" | "failed";

export interface TimezoneSetting {
  timezone: string;
  current_local_time: string;
  supported_timezones: string[];
}

export interface AssessmentItem {
  id: string;
  application_id: string;
  company_name: string;
  role_title: string;
  source_email_id: string | null;
  extraction_record_id: string | null;
  title: string;
  assessment_type: string;
  platform: string | null;
  assessment_link: string | null;
  deadline_at: string | null;
  deadline_at_local: string | null;
  user_timezone: string;
  source_timezone: string | null;
  duration_minutes: number | null;
  status: AssessmentStatus;
  completed_at: string | null;
  notes: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface InterviewItem {
  id: string;
  application_id: string;
  company_name: string;
  role_title: string;
  source_email_id: string | null;
  extraction_record_id: string | null;
  round_number: number;
  interview_type: string;
  title: string;
  scheduled_at: string | null;
  end_at: string | null;
  scheduled_at_local: string | null;
  end_at_local: string | null;
  user_timezone: string;
  duration_minutes: number;
  source_timezone: string | null;
  meeting_link: string | null;
  location_or_mode: string;
  interviewer_name: string | null;
  interviewer_email: string | null;
  status: InterviewStatus;
  reschedule_count: number;
  previous_scheduled_at: string | null;
  cancellation_reason: string | null;
  notes: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ReminderItem {
  id: string;
  application_id: string | null;
  assessment_id: string | null;
  interview_id: string | null;
  company_name: string | null;
  role_title: string | null;
  reminder_type: string;
  title: string;
  message: string;
  trigger_at: string;
  trigger_at_local: string;
  user_timezone: string;
  offset_minutes: number | null;
  status: ReminderStatus;
  sent_at: string | null;
  dedupe_key: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  reminder_id: string | null;
  application_id: string | null;
  assessment_id: string | null;
  interview_id: string | null;
  notification_type: string;
  severity: "info" | "warning" | "urgent";
  title: string;
  message: string;
  is_read: boolean;
  read_at: string | null;
  action_url: string | null;
  created_at: string;
  created_at_local: string;
}

export interface NotificationFeed {
  unread_count: number;
  total: number;
  items: NotificationItem[];
}

export interface ScheduleOverview {
  user_timezone: string;
  current_local_time: string;
  upcoming_interviews: InterviewItem[];
  upcoming_assessments: AssessmentItem[];
  overdue_count: number;
  pending_reminders_count: number;
  unread_notifications_count: number;
}

export interface ScheduleSyncResult {
  extractions_scanned: number;
  assessments_created: number;
  interviews_created: number;
  interviews_rescheduled: number;
  interviews_cancelled: number;
  reminders_created: number;
}

export interface ReminderDispatchResult {
  overdue_assessments_marked: number;
  overdue_interviews_marked: number;
  reminders_dispatched: number;
  notifications_created: number;
}

