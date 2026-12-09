import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  createExperienceBullet,
  createSkill,
  createWorkExperience,
  getProfile,
  listSkills,
  listWorkExperiences,
  updateProfile,
  uploadDocument,
  verifyEntity,
} from "../api/profile";

function apiErrorMessage(err) {
  const d = err.response?.data;
  if (!d) return err.message || "Request failed";
  if (typeof d.detail === "string") return d.detail;
  return JSON.stringify(d.detail ?? d);
}

export default function Profile() {
  const [profile, setProfile] = useState(null);
  const [experiences, setExperiences] = useState([]);
  const [skills, setSkills] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [header, setHeader] = useState({
    full_name: "",
    headline: "",
    summary: "",
    location: "",
    phone: "",
    linkedin_url: "",
    website_url: "",
  });

  const [workForm, setWorkForm] = useState({
    company_name: "",
    title: "",
    start_date: "",
    experience_type: "full_time",
  });
  const [bulletText, setBulletText] = useState("");
  const [skillName, setSkillName] = useState("");
  const [uploadFile, setUploadFile] = useState(null);
  const [lastExpId, setLastExpId] = useState(null);

  async function refresh() {
    const [profRes, expRes, skillRes] = await Promise.all([
      getProfile(),
      listWorkExperiences(),
      listSkills(),
    ]);
    setProfile(profRes.data);
    setExperiences(expRes.data.items || []);
    setSkills(skillRes.data.items || []);
    setHeader({
      full_name: profRes.data.full_name || "",
      headline: profRes.data.headline || "",
      summary: profRes.data.summary || "",
      location: profRes.data.location || "",
      phone: profRes.data.phone || "",
      linkedin_url: profRes.data.linkedin_url || "",
      website_url: profRes.data.website_url || "",
    });
    if (expRes.data.items?.length) {
      setLastExpId(expRes.data.items[0].id);
    }
  }

  useEffect(() => {
    refresh().catch((err) => setError(apiErrorMessage(err)));
  }, []);

  async function saveHeader(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      const res = await updateProfile(header);
      setProfile(res.data);
      setNotice("Profile header saved.");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function addWork(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      const res = await createWorkExperience({
        ...workForm,
        is_current: true,
      });
      setLastExpId(res.data.id);
      setWorkForm({ company_name: "", title: "", start_date: "", experience_type: "full_time" });
      await refresh();
      setNotice("Work experience added (verification: pending).");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function addBullet(e) {
    e.preventDefault();
    if (!lastExpId) {
      setError("Add a work experience first.");
      return;
    }
    setError("");
    setNotice("");
    try {
      await createExperienceBullet(lastExpId, { content: bulletText, technologies: [] });
      setBulletText("");
      await refresh();
      setNotice("Bullet added.");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function addSkill(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await createSkill({ name: skillName });
      setSkillName("");
      await refresh();
      setNotice("Skill added.");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function doUpload(e) {
    e.preventDefault();
    if (!uploadFile) return;
    setError("");
    setNotice("");
    try {
      await uploadDocument(uploadFile);
      setUploadFile(null);
      setNotice("Document uploaded.");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function verifySkill(skill) {
    setError("");
    setNotice("");
    try {
      await verifyEntity({
        entity_type: "skill",
        entity_id: skill.id,
        verification_status: "verified",
      });
      await refresh();
      setNotice(`Marked ${skill.name} as verified.`);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function verifyWork(exp) {
    setError("");
    setNotice("");
    try {
      await verifyEntity({
        entity_type: "work_experience",
        entity_id: exp.id,
        verification_status: "verified",
      });
      await refresh();
      setNotice(`Marked ${exp.company_name} as verified.`);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  if (!profile && !error) {
    return <div className="p-8 text-stone-600">Loading profile…</div>;
  }

  // The editor writes a loaded profile. Without one, only show the failure.
  if (!profile) {
    return (
      <div className="p-8 max-w-3xl mx-auto">
        <p className="text-red-800 mb-3">{error}</p>
        <Link to="/login" className="underline">
          Sign in
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 text-stone-900 p-8 max-w-3xl mx-auto">
      <header className="flex items-center justify-between mb-8">
        <h1 className="text-2xl font-semibold tracking-tight">Master profile</h1>
        <Link to="/" className="text-sm text-stone-600 underline">
          Dashboard
        </Link>
      </header>

      {error && (
        <p className="mb-4 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </p>
      )}
      {notice && (
        <p className="mb-4 rounded border border-stone-200 bg-white px-3 py-2 text-sm text-stone-700">
          {notice}
        </p>
      )}

      <section className="mb-10 rounded-lg border border-stone-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-medium mb-4">Profile header</h2>
        <form onSubmit={saveHeader} className="grid gap-3">
          {[
            ["full_name", "Full name"],
            ["headline", "Headline"],
            ["location", "Location"],
            ["phone", "Phone"],
            ["linkedin_url", "LinkedIn URL"],
            ["website_url", "Website"],
          ].map(([key, label]) => (
            <label key={key} className="block text-sm">
              <span className="text-stone-600">{label}</span>
              <input
                className="mt-1 w-full rounded border border-stone-300 px-3 py-2"
                value={header[key]}
                onChange={(e) => setHeader({ ...header, [key]: e.target.value })}
              />
            </label>
          ))}
          <label className="block text-sm">
            <span className="text-stone-600">Summary</span>
            <textarea
              className="mt-1 w-full rounded border border-stone-300 px-3 py-2"
              rows={4}
              value={header.summary}
              onChange={(e) => setHeader({ ...header, summary: e.target.value })}
            />
          </label>
          <button
            type="submit"
            className="mt-2 w-fit rounded bg-stone-800 px-4 py-2 text-sm text-white hover:bg-stone-700"
          >
            Save header
          </button>
        </form>
      </section>

      <section className="mb-10 rounded-lg border border-stone-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-medium mb-4">Work experience</h2>
        <form onSubmit={addWork} className="grid gap-3 mb-6">
          <input
            placeholder="Company"
            className="rounded border border-stone-300 px-3 py-2"
            value={workForm.company_name}
            onChange={(e) => setWorkForm({ ...workForm, company_name: e.target.value })}
            required
          />
          <input
            placeholder="Title"
            className="rounded border border-stone-300 px-3 py-2"
            value={workForm.title}
            onChange={(e) => setWorkForm({ ...workForm, title: e.target.value })}
            required
          />
          <input
            type="date"
            className="rounded border border-stone-300 px-3 py-2"
            value={workForm.start_date}
            onChange={(e) => setWorkForm({ ...workForm, start_date: e.target.value })}
            required
          />
          <button type="submit" className="w-fit rounded bg-stone-800 px-4 py-2 text-sm text-white">
            Add experience
          </button>
        </form>

        <form onSubmit={addBullet} className="flex gap-2 mb-6">
          <input
            placeholder="Bullet content"
            className="flex-1 rounded border border-stone-300 px-3 py-2"
            value={bulletText}
            onChange={(e) => setBulletText(e.target.value)}
          />
          <button type="submit" className="rounded bg-stone-700 px-4 py-2 text-sm text-white">
            Add bullet
          </button>
        </form>

        <ul className="space-y-3 text-sm">
          {experiences.map((exp) => (
            <li key={exp.id} className="rounded border border-stone-100 bg-stone-50 p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-medium">
                    {exp.title} at {exp.company_name}
                  </p>
                  <p className="text-stone-500">verification: {exp.verification_status}</p>
                </div>
                <button
                  type="button"
                  onClick={() => verifyWork(exp)}
                  className="text-xs rounded border border-stone-300 px-2 py-1 hover:bg-stone-100"
                >
                  Verify
                </button>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className="mb-10 rounded-lg border border-stone-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-medium mb-4">Skills</h2>
        <form onSubmit={addSkill} className="flex gap-2 mb-4">
          <input
            placeholder="Skill name"
            className="flex-1 rounded border border-stone-300 px-3 py-2"
            value={skillName}
            onChange={(e) => setSkillName(e.target.value)}
            required
          />
          <button type="submit" className="rounded bg-stone-800 px-4 py-2 text-sm text-white">
            Add skill
          </button>
        </form>
        <ul className="text-sm space-y-2">
          {skills.map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-2">
              <span>
                {s.name}{" "}
                <span className="text-stone-500">(verification: {s.verification_status})</span>
              </span>
              <button
                type="button"
                onClick={() => verifySkill(s)}
                className="text-xs rounded border border-stone-300 px-2 py-1 hover:bg-stone-100"
              >
                Verify
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="rounded-lg border border-stone-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-medium mb-4">Import document</h2>
        <form onSubmit={doUpload} className="flex flex-wrap items-center gap-3">
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
          />
          <button type="submit" className="rounded bg-stone-800 px-4 py-2 text-sm text-white">
            Upload
          </button>
        </form>
      </section>
    </div>
  );
}