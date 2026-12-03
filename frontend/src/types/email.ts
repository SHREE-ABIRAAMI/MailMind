export interface Category {
  id: number;
  slug: string;
  name: string;
  description: string;
  color: string;
  parent_category_id: number | null;
}

export interface PredictedLabel {
  category: string;
  slug: string;
  score: number;
}

export interface ClassificationResult {
  id: string;
  model_version: string;
  primary_category: Category;
  predicted_labels: PredictedLabel[];
  confidence_score: number;
  is_uncertain: boolean;
  explanation: {
    model?: string;
    top_candidates?: Array<{ slug: string; score: number }>;
    margin_over_second?: number;
    sender_signals?: string[];
    subject_tokens?: string[];
  };
  created_at: string;
}

export interface Correction {
  id: string;
  corrected_category: Category;
  corrected_labels: string[];
  reason: string | null;
  created_at: string;
}

export interface EmailSummary {
  id: string;
  gmail_message_id: string;
  thread_id: string | null;
  sender: string;
  sender_email: string | null;
  subject: string;
  snippet: string;
  received_at: string;
  is_read: boolean;
  is_important: boolean;
  has_attachments: boolean;
  labels: string[];
  effective_category: Category;
  classification: ClassificationResult | null;
  has_correction: boolean;
  latest_correction: Correction | null;
}

export interface AttachmentMeta {
  filename: string;
  mime_type: string;
  size: number;
  attachment_id: string | null;
}

export interface EmailDetail extends EmailSummary {
  recipients: string[];
  cc: string[];
  body_text: string;
  body_html_sanitized: string;
  attachments_meta: AttachmentMeta[];
}

export interface PaginatedEmails {
  items: EmailSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface GmailAccountStatus {
  connected: boolean;
  oauth_configured: boolean;
  account_id: string | null;
  email_address: string | null;
  status: string;
  last_synced_at: string | null;
  last_error: string | null;
  scopes: string[];
  total_emails: number;
}

export interface SyncLog {
  id: string;
  account_id: string;
  sync_type: string;
  status: string;
  messages_fetched: number;
  messages_new: number;
  messages_classified: number;
  error_summary: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface CategoryDistributionItem {
  slug: string;
  name: string;
  color: string;
  count: number;
  percentage: number;
}

export interface DashboardOverview {
  total_emails: number;
  unread_emails: number;
  important_emails: number;
  uncertain_emails: number;
  corrected_emails: number;
  connected_account: GmailAccountStatus;
  category_distribution: CategoryDistributionItem[];
  recent_emails: EmailSummary[];
  latest_sync: SyncLog | null;
}

export interface MlBaselineMetric {
  model_name: string;
  test_samples: number;
  primary_accuracy: number;
  primary_macro_precision: number;
  primary_macro_recall: number;
  primary_macro_f1: number;
  multilabel_micro_f1: number;
  multilabel_macro_f1: number;
  multilabel_hamming_loss: number;
  per_category_report: Record<
    string,
    { precision: number; recall: number; f1_score: number; support: number }
  >;
}

export interface MlEvaluationReport {
  model_version: string;
  total_samples: number;
  train_samples: number;
  test_samples: number;
  split_strategy: string;
  selected_model: string;
  classes: string[];
  baseline_comparison: MlBaselineMetric[];
  selected_model_metrics: MlBaselineMetric;
  limitations: string[];
}

