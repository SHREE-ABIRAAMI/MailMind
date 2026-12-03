import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AnalyticsPage } from "../pages/AnalyticsPage";
import { ApplicationsPage } from "../pages/ApplicationsPage";
import { CategoriesPage } from "../pages/CategoriesPage";
import { JobDiscoveryPage } from "../pages/JobDiscoveryPage";
import { OverviewPage } from "../pages/OverviewPage";
import { RecommendedJobsPage } from "../pages/RecommendedJobsPage";
import { RecruitmentIntelPage } from "../pages/RecruitmentIntelPage";
import { ScheduleRemindersPage } from "../pages/ScheduleRemindersPage";
import type { Category, DashboardOverview } from "../types/email";

const sampleCategories: Category[] = [
  {
    id: 1,
    slug: "recruitment",
    name: "Recruitment",
    description: "Interviews and applications",
    color: "#8b5cf6",
    parent_category_id: null,
  },
  {
    id: 2,
    slug: "security",
    name: "Security",
    description: "OTP and alerts",
    color: "#ef4444",
    parent_category_id: null,
  },
];

describe("MailMind Dashboard UI", () => {
  it("renders KPIs and empty connect banner when Gmail is disconnected", () => {
    const overview: DashboardOverview = {
      total_emails: 0,
      unread_emails: 0,
      important_emails: 0,
      uncertain_emails: 0,
      corrected_emails: 0,
      connected_account: {
        connected: false,
        oauth_configured: false,
        account_id: null,
        email_address: null,
        status: "disconnected",
        last_synced_at: null,
        last_error: null,
        scopes: [],
        total_emails: 0,
      },
      category_distribution: [],
      recent_emails: [],
      latest_sync: null,
    };

    render(
      <MemoryRouter>
        <OverviewPage
          overview={overview}
          loading={false}
          error={null}
          onSelectEmail={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.getByText(/Connect your Gmail account/i)).toBeInTheDocument();
    expect(screen.getByText("Synchronized Emails")).toBeInTheDocument();
  });

  it("renders category cards with email counts", () => {
    render(
      <MemoryRouter>
        <CategoriesPage
          categories={sampleCategories}
          distribution={[
            { slug: "recruitment", name: "Recruitment", color: "#8b5cf6", count: 5, percentage: 62.5 },
            { slug: "security", name: "Security", color: "#ef4444", count: 3, percentage: 37.5 },
          ]}
        />
      </MemoryRouter>
    );

    expect(screen.getByText("Recruitment")).toBeInTheDocument();
    expect(screen.getByText("5 (62.5%)")).toBeInTheDocument();
    expect(screen.getByText("Security")).toBeInTheDocument();
  });

  it("renders Job Discovery page controls", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          items: [],
          total: 0,
          page: 1,
          page_size: 20,
          total_pages: 1,
        }),
      })
    );
    render(
      <MemoryRouter>
        <JobDiscoveryPage onSelectJob={vi.fn()} refreshToken={0} />
      </MemoryRouter>
    );
    expect(screen.getByText("Dynamic Job Discovery")).toBeInTheDocument();
    expect(screen.getByText("Fetch Live Jobs")).toBeInTheDocument();
  });

  it("renders Recommended Jobs page with relevance disclaimer", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          items: [
            {
              job_id: "job-1",
              title: "Python Backend Engineer",
              company_name: "FinStack",
              location: "Remote",
              work_mode: "remote",
              employment_type: "full_time",
              experience_level: "entry",
              salary_text: null,
              original_url: "https://example.com/job-1",
              primary_source_name: "Remotive",
              published_at: null,
              availability_status: "active",
              overall_score: 86.5,
              skill_score: 90,
              role_similarity_score: 85,
              experience_score: 100,
              location_score: 100,
              qualification_score: 90,
              matched_skills: ["Python", "FastAPI"],
              missing_required_skills: ["Docker"],
              missing_preferred_skills: [],
              factor_breakdown: {},
              explanation_text: "Matched 2 skill(s): Python, FastAPI.",
              computed_at: new Date().toISOString(),
            },
          ],
          total: 1,
          page: 1,
          page_size: 15,
          total_pages: 1,
          scoring_disclaimer:
            "Relevance scores reflect profile-to-listing alignment, not hiring probability.",
        }),
      })
    );

    render(
      <MemoryRouter>
        <RecommendedJobsPage onSelectJob={vi.fn()} />
      </MemoryRouter>
    );

    expect(await screen.findByText("Python Backend Engineer")).toBeInTheDocument();
    expect(screen.getByText("86.5% Relevance")).toBeInTheDocument();
    expect(screen.getByText(/not hiring probability/i)).toBeInTheDocument();
  });

  it("renders Recruitment Intelligence page with extracted records", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          items: [
            {
              id: "ext-1",
              email_id: "email-1",
              source_email_subject: "Technical Interview Round 1 - Backend Engineer",
              source_email_sender: "Razorpay <anjali@razorpay.com>",
              source_email_received_at: new Date().toISOString(),
              model_version: "mailmind-recruit-clf-v1.0",
              intent_family: "interview",
              recruitment_intent: "technical_interview_invitation",
              intent_confidence: 0.91,
              recruitment_stage: "Technical Interview",
              extracted_fields: { company_name: "Razorpay", job_role: "Backend Engineer" },
              effective_fields: {
                company_name: "Razorpay",
                job_role: "Backend Engineer",
                interview_date: "2026-12-14",
                interview_time: "15:00",
                timezone: "IST",
                required_next_action: "Join Google Meet at scheduled time.",
              },
              evidence_spans: { company_name: { snippet: "Razorpay", source: "sender" } },
              field_confidence: { company_name: 0.9 },
              thread_context_used: false,
              user_verified: false,
              corrected_fields: null,
              correction_notes: null,
              verified_at: null,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          ],
          total: 1,
          page: 1,
          page_size: 15,
          total_pages: 1,
        }),
      })
    );

    render(
      <MemoryRouter>
        <RecruitmentIntelPage onSelectEmail={vi.fn()} />
      </MemoryRouter>
    );

    expect(await screen.findByText("Technical Interview")).toBeInTheDocument();
    expect(screen.getByText("Razorpay")).toBeInTheDocument();
    expect(screen.getByText("Backend Engineer")).toBeInTheDocument();
  });

  it("renders Applications tracker page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/associations/pending")) {
          return Promise.resolve({ ok: true, json: async () => [] });
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({
            items: [
              {
                id: "app-1",
                job_listing_id: null,
                company_name: "Stripe",
                role_title: "Backend Engineer",
                external_job_ref: "STR-12",
                application_reference: null,
                location: "Remote",
                job_url: null,
                source_type: "manual",
                status: "Interview Scheduled",
                current_round: 2,
                applied_at: new Date().toISOString(),
                notes: "",
                event_count: 3,
                linked_email_count: 2,
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
              },
            ],
            total: 1,
            page: 1,
            page_size: 20,
            total_pages: 1,
          }),
        });
      })
    );

    render(
      <MemoryRouter>
        <ApplicationsPage
          onSelectApplication={vi.fn()}
          onSelectEmail={vi.fn()}
          refreshToken={0}
        />
      </MemoryRouter>
    );

    expect(await screen.findByText("Backend Engineer")).toBeInTheDocument();
    expect(screen.getByText("Round 2")).toBeInTheDocument();
  });

  it("renders Schedule & Reminders page with timezone and interview controls", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/schedule/overview")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              user_timezone: "Asia/Kolkata",
              current_local_time: "2026-12-03T19:30:00+05:30",
              upcoming_interviews: [],
              upcoming_assessments: [],
              overdue_count: 1,
              pending_reminders_count: 2,
              unread_notifications_count: 1,
            }),
          });
        }
        if (url.includes("/schedule/timezone")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              timezone: "Asia/Kolkata",
              current_local_time: "2026-12-03T19:30:00+05:30",
              supported_timezones: ["UTC", "Asia/Kolkata", "America/New_York"],
            }),
          });
        }
        if (url.includes("/schedule/interviews")) {
          return Promise.resolve({
            ok: true,
            json: async () => [
              {
                id: "iv-1",
                application_id: "app-1",
                company_name: "Atlassian",
                role_title: "Backend Engineer",
                source_email_id: null,
                extraction_record_id: null,
                round_number: 2,
                interview_type: "system_design",
                title: "System Design Interview",
                scheduled_at: "2026-12-08T10:00:00Z",
                end_at: "2026-12-08T11:00:00Z",
                scheduled_at_local: "2026-12-08T15:30:00+05:30",
                end_at_local: "2026-12-08T16:30:00+05:30",
                user_timezone: "Asia/Kolkata",
                duration_minutes: 60,
                source_timezone: "UTC",
                meeting_link: "https://meet.google.com/atl-round2",
                location_or_mode: "video",
                interviewer_name: null,
                interviewer_email: null,
                status: "scheduled",
                reschedule_count: 0,
                previous_scheduled_at: null,
                cancellation_reason: null,
                notes: "",
                metadata: {},
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
              },
            ],
          });
        }
        if (url.includes("/schedule/notifications")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({ unread_count: 1, total: 1, items: [] }),
          });
        }
        if (url.includes("/applications")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({ items: [], total: 0, page: 1, page_size: 100, total_pages: 1 }),
          });
        }
        return Promise.resolve({ ok: true, json: async () => [] });
      })
    );

    render(
      <MemoryRouter>
        <ScheduleRemindersPage onSelectApplication={vi.fn()} />
      </MemoryRouter>
    );

    expect(await screen.findByText("System Design Interview")).toBeInTheDocument();
    expect(screen.getByText(/Atlassian — Backend Engineer/)).toBeInTheDocument();
    expect(screen.getByText(/Assessments, Interviews & Reminders/i)).toBeInTheDocument();
  });

  it("renders Analytics dashboard page with readiness and source metrics", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/system/status")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              status: "ok",
              phase: 7,
              app_env: "development",
              database_ok: true,
              database_dialect: "sqlite",
              gmail_oauth_configured: false,
              gmail_connected: false,
              email_classifier_ready: true,
              recruitment_classifier_ready: true,
              enabled_job_sources: 5,
              active_scheduler_jobs: ["scheduled_job_discovery_sync", "scheduled_reminder_dispatch"],
              checked_at: new Date().toISOString(),
            }),
          });
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({
            generated_at: new Date().toISOString(),
            user_timezone: "UTC",
            email_summary: {
              total_emails: 12,
              unread_emails: 3,
              uncertain_emails: 1,
              corrected_emails: 1,
              recruitment_emails: 4,
              uncertainty_rate_pct: 8.3,
              correction_rate_pct: 8.3,
            },
            email_time_series: [{ date: "2026-12-03", total_emails: 12, recruitment_emails: 4 }],
            category_breakdown: [{ slug: "recruitment", name: "Recruitment", count: 4 }],
            application_total: 3,
            application_status_counts: { Applied: 2, "Interview Scheduled": 1 },
            conversion_funnel: [
              { stage: "Tracked", count: 3, percentage_of_total: 100 },
              { stage: "Applied", count: 3, percentage_of_total: 100 },
            ],
            response_latency: {
              measured_applications: 2,
              avg_first_response_hours: 14.5,
              median_first_response_hours: 14.5,
              min_first_response_hours: 10.0,
              max_first_response_hours: 19.0,
            },
            source_effectiveness: [
              {
                source_slug: "remotive",
                source_name: "Remotive",
                total_listings: 10,
                active_listings: 10,
                avg_match_score: 82.0,
                linked_applications: 2,
              },
            ],
            top_skill_gaps: [{ skill: "Kubernetes", missing_count: 5, matched_count: 1 }],
            schedule_metrics: {
              total_assessments: 1,
              completed_assessments: 1,
              overdue_assessments: 0,
              total_interviews: 2,
              completed_interviews: 1,
              rescheduled_interviews: 0,
              cancelled_interviews: 0,
              overdue_interviews: 0,
              pending_reminders: 1,
              sent_reminders: 1,
              unread_notifications: 0,
            },
          }),
        });
      })
    );

    render(
      <MemoryRouter>
        <AnalyticsPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Recruitment Analytics & Data Insights/i)).toBeInTheDocument();
    expect(screen.getByText("14.5h")).toBeInTheDocument();
    expect(screen.getByText("Remotive")).toBeInTheDocument();
    expect(screen.getByText(/Platform Readiness Diagnostics \(Phase 7\)/i)).toBeInTheDocument();
  });
});
