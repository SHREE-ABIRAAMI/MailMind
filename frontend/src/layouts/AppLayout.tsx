import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Briefcase,
  CalendarClock,
  ClipboardList,
  FileSearch,
  GitCommitHorizontal,
  Inbox,
  LayoutDashboard,
  LineChart,
  MailCheck,
  Menu,
  RefreshCw,
  Settings,
  SlidersHorizontal,
  Sparkles,
  Tags,
  UserCheck,
  X,
} from "lucide-react";
import type { GmailAccountStatus } from "../types/email";
import type { NotificationFeed } from "../types/schedule";

interface AppLayoutProps {
  gmailStatus: GmailAccountStatus | null;
  syncing: boolean;
  onTriggerSync: () => void;
  notificationFeed?: NotificationFeed | null;
  onMarkNotificationRead?: (id: string) => void;
  onMarkAllNotificationsRead?: () => void;
  children: React.ReactNode;
}

const navItems = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/inbox", label: "Email Inbox", icon: Inbox },
  { to: "/categories", label: "Email Categories", icon: Tags },
  { to: "/recruitment", label: "Recruitment Intel", icon: FileSearch },
  { to: "/applications", label: "Applications", icon: ClipboardList },
  { to: "/timeline", label: "Recruitment Timeline", icon: GitCommitHorizontal },
  { to: "/schedule", label: "Schedule & Reminders", icon: CalendarClock },
  { to: "/analytics", label: "Analytics", icon: LineChart },
  { to: "/jobs", label: "Job Discovery", icon: Briefcase },
  { to: "/recommended", label: "Recommended Jobs", icon: Sparkles },
  { to: "/profile", label: "Candidate Profile", icon: UserCheck },
  { to: "/preferences", label: "Job Preferences", icon: SlidersHorizontal },
  { to: "/ml-insights", label: "ML Evaluation", icon: BarChart3 },
  { to: "/settings", label: "Settings", icon: Settings },
];

export const AppLayout: React.FC<AppLayoutProps> = ({
  gmailStatus,
  syncing,
  onTriggerSync,
  notificationFeed,
  onMarkNotificationRead,
  onMarkAllNotificationsRead,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const navigate = useNavigate();
  const unreadCount = notificationFeed?.unread_count ?? 0;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-slate-900 text-slate-100">
      <div className="flex items-center gap-2.5 px-6 py-5 border-b border-slate-800">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
          <MailCheck className="h-5 w-5" />
        </div>
        <div>
          <span className="block text-base font-bold tracking-tight text-white">MailMind</span>
          <span className="block text-[11px] text-slate-400">Phase 7 • Full Intelligence Platform</span>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-brand-600 text-white"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${
              gmailStatus?.status === "connected"
                ? "bg-emerald-400"
                : gmailStatus?.status === "reauth_required"
                ? "bg-amber-400"
                : "bg-slate-500"
            }`}
          />
          <span className="truncate font-medium text-slate-200">
            {gmailStatus?.email_address || "Gmail not connected"}
          </span>
        </div>
        <p className="mt-1 text-[11px] text-slate-500">
          {gmailStatus?.last_synced_at
            ? `Last sync: ${new Date(gmailStatus.last_synced_at).toLocaleString()}`
            : "Connect Gmail in Settings"}
        </p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative w-64 max-w-xs flex-1">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-300 hover:bg-slate-800"
              aria-label="Close menu"
            >
              <X className="h-5 w-5" />
            </button>
            {sidebarContent}
          </div>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur-xs sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-sm font-semibold text-slate-800 sm:text-base">
              Intelligent Email Classification &amp; Recruitment Intelligence
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <div className="relative">
              <button
                type="button"
                aria-label="Notifications"
                onClick={() => setBellOpen((o) => !o)}
                className="relative rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {bellOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white shadow-lg z-30">
                  <div className="flex items-center justify-between border-b border-slate-100 px-3.5 py-2.5">
                    <span className="text-xs font-bold text-slate-900">
                      Notifications ({unreadCount} unread)
                    </span>
                    {unreadCount > 0 && onMarkAllNotificationsRead && (
                      <button
                        type="button"
                        onClick={onMarkAllNotificationsRead}
                        className="text-[11px] font-semibold text-brand-600 hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-64 overflow-y-auto divide-y divide-slate-100">
                    {(notificationFeed?.items ?? []).slice(0, 6).map((n) => (
                      <div
                        key={n.id}
                        className={`px-3.5 py-2.5 text-xs ${n.is_read ? "bg-white" : "bg-brand-50/40"}`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <span className="font-semibold text-slate-800">{n.title}</span>
                          {!n.is_read && onMarkNotificationRead && (
                            <button
                              type="button"
                              onClick={() => onMarkNotificationRead(n.id)}
                              className="shrink-0 text-[10px] font-semibold text-brand-600 hover:underline"
                            >
                              Read
                            </button>
                          )}
                        </div>
                        <p className="mt-0.5 text-[11px] text-slate-500 line-clamp-2">{n.message}</p>
                      </div>
                    ))}
                    {(notificationFeed?.items ?? []).length === 0 && (
                      <p className="px-3.5 py-5 text-center text-xs text-slate-400">
                        No alerts yet.
                      </p>
                    )}
                  </div>
                  <div className="border-t border-slate-100 px-3.5 py-2 text-right">
                    <button
                      type="button"
                      onClick={() => {
                        setBellOpen(false);
                        navigate("/schedule");
                      }}
                      className="text-xs font-semibold text-brand-600 hover:underline"
                    >
                      Open Schedule &amp; Reminders
                    </button>
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={onTriggerSync}
              disabled={syncing || !gmailStatus?.connected}
              className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
            >
              <RefreshCw className={`h-4 w-4 ${syncing ? "animate-spin" : ""}`} />
              <span>{syncing ? "Syncing..." : "Sync Gmail"}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
};

