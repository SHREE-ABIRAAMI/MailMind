import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { CategoriesPage } from "../pages/CategoriesPage";
import { JobDiscoveryPage } from "../pages/JobDiscoveryPage";
import { OverviewPage } from "../pages/OverviewPage";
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
});
