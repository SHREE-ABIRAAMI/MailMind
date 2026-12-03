import React, { useEffect, useState } from "react";
import { CheckCircle2, Save } from "lucide-react";
import { mailmindApi } from "../services/api";

const WORK_MODE_OPTIONS = ["remote", "hybrid", "onsite"];
const EMPLOYMENT_OPTIONS = [
  { value: "full_time", label: "Full Time" },
  { value: "internship", label: "Internship" },
  { value: "contract", label: "Contract" },
  { value: "part_time", label: "Part Time" },
];

export const JobPreferencesPage: React.FC = () => {
  const [rolesText, setRolesText] = useState("");
  const [skillsText, setSkillsText] = useState("");
  const [locationsText, setLocationsText] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("any");
  const [workModes, setWorkModes] = useState<string[]>([]);
  const [employmentTypes, setEmploymentTypes] = useState<string[]>([]);
  const [minSalary, setMinSalary] = useState("");
  const [salaryCurrency, setSalaryCurrency] = useState("INR");
  const [autoSyncEnabled, setAutoSyncEnabled] = useState(true);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    mailmindApi
      .getJobPreferences()
      .then((pref) => {
        setRolesText(pref.target_roles.join(", "));
        setSkillsText(pref.preferred_skills.join(", "));
        setLocationsText(pref.preferred_locations.join(", "));
        setExperienceLevel(pref.experience_level || "any");
        setWorkModes(pref.work_modes);
        setEmploymentTypes(pref.employment_types);
        setMinSalary(pref.min_salary !== null ? String(pref.min_salary) : "");
        setSalaryCurrency(pref.salary_currency || "INR");
        setAutoSyncEnabled(pref.auto_sync_enabled);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load preferences.")
      )
      .finally(() => setLoading(false));
  }, []);

  const toggleItem = (list: string[], value: string, setter: (v: string[]) => void) => {
    setter(list.includes(value) ? list.filter((i) => i !== value) : [...list, value]);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      const splitCsv = (raw: string) =>
        raw
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);

      await mailmindApi.updateJobPreferences({
        target_roles: splitCsv(rolesText),
        preferred_skills: splitCsv(skillsText),
        experience_level: experienceLevel,
        preferred_locations: splitCsv(locationsText),
        work_modes: workModes,
        employment_types: employmentTypes,
        min_salary: minSalary.trim() ? Number(minSalary) : null,
        salary_currency: salaryCurrency,
        auto_sync_enabled: autoSyncEnabled,
      });
      setSavedMsg("Job discovery preferences saved to database.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save preferences.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="text-sm text-slate-500">Loading job preferences...</div>;
  }

  return (
    <form
      onSubmit={handleSave}
      className="max-w-3xl rounded-xl border border-slate-200 bg-white p-6 space-y-5"
    >
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Job Discovery Preferences</h2>
        <p className="mt-1 text-sm text-slate-500">
          Configure target roles, skills, locations, and work preferences for scheduled discovery.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {savedMsg && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          <span>{savedMsg}</span>
        </div>
      )}

      <div className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Target Job Roles (comma-separated)
          </label>
          <input
            type="text"
            value={rolesText}
            onChange={(e) => setRolesText(e.target.value)}
            placeholder="Backend Engineer, Python Developer, ML Engineer"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Preferred Skills (comma-separated)
          </label>
          <input
            type="text"
            value={skillsText}
            onChange={(e) => setSkillsText(e.target.value)}
            placeholder="Python, FastAPI, PostgreSQL, React, Docker, Scikit-learn"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Preferred Locations (comma-separated)
            </label>
            <input
              type="text"
              value={locationsText}
              onChange={(e) => setLocationsText(e.target.value)}
              placeholder="Bengaluru, Pune, India, Remote"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Experience Level
            </label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            >
              <option value="any">Any</option>
              <option value="internship">Internship</option>
              <option value="entry">Entry / Junior</option>
              <option value="mid">Mid-Level</option>
              <option value="senior">Senior</option>
              <option value="lead">Lead / Principal</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <span className="block text-xs font-semibold text-slate-700 mb-1.5">Work Modes</span>
            <div className="flex flex-wrap gap-2">
              {WORK_MODE_OPTIONS.map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => toggleItem(workModes, mode, setWorkModes)}
                  className={`rounded-full px-3 py-1 text-xs font-medium capitalize border ${
                    workModes.includes(mode)
                      ? "border-brand-500 bg-brand-50 text-brand-700"
                      : "border-slate-200 bg-slate-50 text-slate-600"
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>

          <div>
            <span className="block text-xs font-semibold text-slate-700 mb-1.5">
              Employment Types
            </span>
            <div className="flex flex-wrap gap-2">
              {EMPLOYMENT_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => toggleItem(employmentTypes, opt.value, setEmploymentTypes)}
                  className={`rounded-full px-3 py-1 text-xs font-medium border ${
                    employmentTypes.includes(opt.value)
                      ? "border-brand-500 bg-brand-50 text-brand-700"
                      : "border-slate-200 bg-slate-50 text-slate-600"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Minimum Expected Salary (optional)
            </label>
            <input
              type="number"
              min={0}
              value={minSalary}
              onChange={(e) => setMinSalary(e.target.value)}
              placeholder="e.g. 1200000"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Currency</label>
            <select
              value={salaryCurrency}
              onChange={(e) => setSalaryCurrency(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            >
              <option value="INR">INR</option>
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
            </select>
          </div>
        </div>

        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={autoSyncEnabled}
            onChange={(e) => setAutoSyncEnabled(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-brand-600"
          />
          <span>Enable scheduled background job discovery using these preferences</span>
        </label>
      </div>

      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          <span>{saving ? "Saving..." : "Save Preferences"}</span>
        </button>
      </div>
    </form>
  );
};

