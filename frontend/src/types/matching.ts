export interface UserSkillItem {
  skill_name: string;
  proficiency: string;
  years_used?: number | null;
}

export interface UserProfile {
  user_id: string;
  email: string;
  full_name: string | null;
  headline: string;
  bio_summary: string;
  competencies: string[];
  experience_years: number;
  experience_level: string;
  work_history_summary: string;
  education_level: string;
  education_field: string;
  graduation_year: number | null;
  certifications: string[];
  additional_qualifications: string;
  skills: UserSkillItem[];
  target_roles: string[];
  preferred_locations: string[];
  work_modes: string[];
  employment_types: string[];
  updated_at: string | null;
}

export interface JobRecommendation {
  job_id: string;
  title: string;
  company_name: string;
  location: string;
  work_mode: string;
  employment_type: string;
  experience_level: string | null;
  salary_text: string | null;
  original_url: string;
  primary_source_name: string;
  published_at: string | null;
  availability_status: string;
  overall_score: number;
  skill_score: number;
  role_similarity_score: number;
  experience_score: number;
  location_score: number;
  qualification_score: number;
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  factor_breakdown: {
    weights?: Record<string, number>;
    factors?: Record<string, { score: number; weight: number; note?: string }>;
    scoring_disclaimer?: string;
  };
  explanation_text: string;
  computed_at: string;
}

export interface PaginatedRecommendations {
  items: JobRecommendation[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  scoring_disclaimer: string;
}

export interface JobAnalysis {
  job_id: string;
  title: string;
  required_skills: string[];
  preferred_skills: string[];
  min_experience_years: number | null;
  max_experience_years: number | null;
  experience_level: string | null;
  required_education: string | null;
  responsibilities: string[];
  has_explicit_mandatory_split: boolean;
}

