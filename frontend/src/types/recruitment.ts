export interface ExtractionRecord {
  id: string;
  email_id: string;
  source_email_subject: string;
  source_email_sender: string;
  source_email_received_at: string;
  model_version: string;
  intent_family: string;
  recruitment_intent: string;
  intent_confidence: number;
  recruitment_stage: string;
  extracted_fields: Record<string, unknown>;
  effective_fields: Record<string, unknown>;
  evidence_spans: Record<string, { snippet: string; source: string }>;
  field_confidence: Record<string, number>;
  thread_context_used: boolean;
  user_verified: boolean;
  corrected_fields: Record<string, unknown> | null;
  correction_notes: string | null;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedExtractions {
  items: ExtractionRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

