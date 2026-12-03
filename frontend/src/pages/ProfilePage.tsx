import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, Save, Trash2 } from "lucide-react";
import { mailmindApi } from "../services/api";
import type { UserSkillItem } from "../types/matching";

const WORK_MODE_OPTIONS = ["remote", "hybrid", "onsite"];
const EMPLOYMENT_OPTIONS = [
  { value: "full_time", label: "Full Time" },
  { value: "internship", label: "Internship" },
  { value: "contract", label: "Contract" },
  { value: "part_time", label: "Part Time" },
];

export const ProfilePage: React.FC = () => {
  const [fullName, setFullName] = useState("");
  const [headline, setHeadline] = useState("");
  const [bioSummary, setBioSummary] = useState("");
  const [experienceYears, setExperienceYears] = useState("1");
  const [experienceLevel, setExperienceLevel] = useState("entry");
  const [workHistorySummary, setWorkHistorySummary] = useState("");
  const [educationLevel, setEducationLevel] = useState("bachelor");
  const [educationField, setEducationField] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [competenciesText, setCompetenciesText] = useState("");
  const [certificationsText, setCertificationsText] = useState("");
  const [additionalQuals, setAdditionalQuals] = useState("");

  const [skills, setSkills] = useState<UserSkillItem[]>([]);
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillProf, setNewSkillProf] = useState("intermediate");
  const [newSkillYears, setNewSkillYears] = useState("");

  const [targetRolesText, setTargetRolesText] = useState("");
  const [preferredLocationsText, setPreferredLocationsText] = useState("");
  const [workModes, setWorkModes] = useState<string[]>([]);
  const [employmentTypes, setEmploymentTypes] = useState<string[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    mailmindApi
      .getProfile()
      .then((p) => {
        setFullName(p.full_name ?? "");
        setHeadline(p.headline);
        setBioSummary(p.bio_summary);
        setExperienceYears(String(p.experience_years));
        setExperienceLevel(p.experience_level);
        setWorkHistorySummary(p.work_history_summary);
        setEducationLevel(p.education_level);
        setEducationField(p.education_field);
        setGraduationYear(p.graduation_year ? String(p.graduation_year) : "");
        setCompetenciesText(p.competencies.join(", "));
        setCertificationsText(p.certifications.join(", "));
        setAdditionalQuals(p.additional_qualifications);
        setSkills(p.skills);
        setTargetRolesText(p.target_roles.join(", "));
        setPreferredLocationsText(p.preferred_locations.join(", "));
        setWorkModes(p.work_modes);
        setEmploymentTypes(p.employment_types);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load profile."))
      .finally(() => setLoading(false));
  }, []);

  const handleAddSkill = () => {
    const trimmed = newSkillName.trim();
    if (!trimmed) return;
    if (skills.some((s) => s.skill_name.toLowerCase() === trimmed.toLowerCase())) return;
    setSkills((prev) => [
      ...prev,
      {
        skill_name: trimmed,
        proficiency: newSkillProf,
        years_used: newSkillYears ? Number(newSkillYears) : null,
      },
    ]);
    setNewSkillName("");
    setNewSkillYears("");
  };

  const handleRemoveSkill = (name: string) => {
    setSkills((prev) => prev.filter((s) => s.skill_name !== name));
  };

  const toggleItem = (list: string[], value: string, setter: (v: string[]) => void) => {
    setter(list.includes(value) ? list.filter((x) => x !== value) : [...list, value]);
  };

  const splitCsv = (raw: string) =>
    raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      await mailmindApi.updateProfile({
        full_name: fullName.trim() || null,
        headline: headline.trim(),
        bio_summary: bioSummary.trim(),
        competencies: splitCsv(competenciesText),
        experience_years: Number(experienceYears) || 0,
        experience_level: experienceLevel,
        work_history_summary: workHistorySummary.trim(),
        education_level: educationLevel,
        education_field: educationField.trim(),
        graduation_year: graduationYear.trim() ? Number(graduationYear) : null,
        certifications: splitCsv(certificationsText),
        additional_qualifications: additionalQuals.trim(),
        skills,
        target_roles: splitCsv(targetRolesText),
        preferred_locations: splitCsv(preferredLocationsText),
        work_modes: workModes,
        employment_types: employmentTypes,
      });
      setSavedMsg("Profile saved and job recommendations recomputed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="text-sm text-slate-500">Loading candidate profile...</div>;
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-4xl space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Candidate Profile</h2>
          <p className="text-sm text-slate-500">
            Your skills, experience, education, and target roles power the explainable Job
            Matching engine.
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

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="e.g. Shreeram Kulkarni"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Professional Headline
            </label>
            <input
              type="text"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="e.g. Python Backend & Applied ML Engineer"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Profile Summary
          </label>
          <textarea
            rows={3}
            value={bioSummary}
            onChange={(e) => setBioSummary(e.target.value)}
            placeholder="Summarize your technical focus, projects, and domain strengths..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Experience (Years)
            </label>
            <input
              type="number"
              min={0}
              max={50}
              step={0.5}
              value={experienceYears}
              onChange={(e) => setExperienceYears(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Experience Level
            </label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="internship">Internship</option>
              <option value="entry">Entry / Junior</option>
              <option value="mid">Mid-Level</option>
              <option value="senior">Senior</option>
              <option value="lead">Lead / Principal</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Education Level
            </label>
            <select
              value={educationLevel}
              onChange={(e) => setEducationLevel(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="diploma">Diploma</option>
              <option value="bootcamp">Bootcamp</option>
              <option value="associate">Associate</option>
              <option value="bachelor">Bachelor&apos;s (B.Tech / B.E. / B.Sc)</option>
              <option value="master">Master&apos;s (M.Tech / M.S.)</option>
              <option value="phd">PhD</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Field of Study
            </label>
            <input
              type="text"
              value={educationField}
              onChange={(e) => setEducationField(e.target.value)}
              placeholder="Computer Science & Engineering"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Graduation Year
            </label>
            <input
              type="number"
              min={1960}
              max={2035}
              value={graduationYear}
              onChange={(e) => setGraduationYear(e.target.value)}
              placeholder="2026"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Work &amp; Project Experience Summary
          </label>
          <textarea
            rows={2}
            value={workHistorySummary}
            onChange={(e) => setWorkHistorySummary(e.target.value)}
            placeholder="Built FastAPI REST backends, PostgreSQL schemas, and Scikit-learn NLP classifiers..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </div>

      {/* Skills Editor */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
        <h3 className="text-base font-semibold text-slate-900">Technical Skills</h3>

        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={newSkillName}
            onChange={(e) => setNewSkillName(e.target.value)}
            placeholder="Skill name (e.g. Python, FastAPI, Docker)"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={newSkillProf}
            onChange={(e) => setNewSkillProf(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
            <option value="expert">Expert</option>
          </select>
          <input
            type="number"
            min={0}
            max={30}
            step={0.5}
            value={newSkillYears}
            onChange={(e) => setNewSkillYears(e.target.value)}
            placeholder="Yrs"
            className="w-24 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={handleAddSkill}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            <Plus className="h-4 w-4" />
            <span>Add</span>
          </button>
        </div>

        {skills.length === 0 ? (
          <p className="text-xs text-slate-500">
            No skills added yet. Add your core languages, frameworks, and tools above.
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {skills.map((sk) => (
              <span
                key={sk.skill_name}
                className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-800"
              >
                <span>
                  {sk.skill_name} ({sk.proficiency}
                  {sk.years_used ? `, ${sk.years_used}y` : ""})
                </span>
                <button
                  type="button"
                  onClick={() => handleRemoveSkill(sk.skill_name)}
                  className="text-indigo-500 hover:text-rose-600"
                  aria-label={`Remove ${sk.skill_name}`}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </span>
            ))}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 pt-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Technical Competencies (comma-separated)
            </label>
            <input
              type="text"
              value={competenciesText}
              onChange={(e) => setCompetenciesText(e.target.value)}
              placeholder="Backend Architecture, NLP Pipelines, REST APIs"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Certifications (comma-separated)
            </label>
            <input
              type="text"
              value={certificationsText}
              onChange={(e) => setCertificationsText(e.target.value)}
              placeholder="AWS Cloud Practitioner, DeepLearning.AI ML"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Additional Qualifications
          </label>
          <input
            type="text"
            value={additionalQuals}
            onChange={(e) => setAdditionalQuals(e.target.value)}
            placeholder="Open-source contributor, hackathon finalist"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </div>

      {/* Role & Location Alignment */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 space-y-4">
        <h3 className="text-base font-semibold text-slate-900">Target Roles &amp; Preferences</h3>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Target Roles (comma-separated)
            </label>
            <input
              type="text"
              value={targetRolesText}
              onChange={(e) => setTargetRolesText(e.target.value)}
              placeholder="Backend Engineer, Python Developer, ML Engineer"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Preferred Locations (comma-separated)
            </label>
            <input
              type="text"
              value={preferredLocationsText}
              onChange={(e) => setPreferredLocationsText(e.target.value)}
              placeholder="Bengaluru, Pune, India, Remote"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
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
              Employment Preferences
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

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            <span>{saving ? "Saving & Ranking..." : "Save Profile & Recompute Matches"}</span>
          </button>
        </div>
      </div>
    </form>
  );
};

