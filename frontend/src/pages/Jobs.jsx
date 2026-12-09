import { useState } from "react";
import { Link } from "react-router-dom";
import {
  analyzeJob,
  approveBullet,
  createJobDescription,
  getResumeVersion,
  getScores,
  listRequirements,
  matchJob,
  optimizeJob,
} from "../api/jobs";

export default function Jobs() {
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [rawText, setRawText] = useState("");
  const [jdId, setJdId] = useState(null);
  const [requirements, setRequirements] = useState([]);
  const [scores, setScores] = useState(null);
  const [pendingBullets, setPendingBullets] = useState([]);
  const [resumeVersionId, setResumeVersionId] = useState(null);
  const [templateId, setTemplateId] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function runAnalyze() {
    setError("");
    setBusy(true);
    try {
      let id = jdId;
      if (!id) {
        const created = await createJobDescription({
          title: title || undefined,
          company: company || undefined,
          raw_text: rawText,
        });
        id = created.data.id;
        setJdId(id);
      }
      await analyzeJob(id, false);
      const reqs = await listRequirements(id);
      setRequirements(reqs.data.items || []);
      await matchJob(id);
      const sc = await getScores(id);
      setScores(sc.data);
    } catch (e) {
      const msg = e.response?.data?.detail || e.message || "Request failed";
      const code = e.response?.data?.code;
      setError(code ? `${code}: ${typeof msg === "string" ? msg : JSON.stringify(msg)}` : String(msg));
    } finally {
      setBusy(false);
    }
  }

  async function runOptimize() {
    if (!jdId) return;
    setError("");
    setBusy(true);
    try {
      if (!templateId.trim()) {
        setError("NO_TEMPLATE: enter a resume_template_id UUID (create one in the database).");
        return;
      }
      const opt = await optimizeJob(jdId, templateId.trim());
      const rvId = opt.data.resume_version_id;
      setResumeVersionId(rvId);
      const rv = await getResumeVersion(rvId);
      const pending = [];
      for (const sec of rv.data.sections || []) {
        for (const b of sec.bullets || []) {
          if (b.approval_status === "pending") pending.push({ ...b, sectionTitle: sec.title });
        }
      }
      setPendingBullets(pending);
    } catch (e) {
      const d = e.response?.data;
      const code = d?.code || "ERROR";
      const detail = typeof d?.detail === "string" ? d.detail : JSON.stringify(d?.detail || e.message);
      setError(`${code}: ${detail}`);
    } finally {
      setBusy(false);
    }
  }

  async function onApprove(bulletId) {
    if (!resumeVersionId) return;
    setBusy(true);
    try {
      await approveBullet(resumeVersionId, bulletId);
      setPendingBullets((prev) => prev.filter((b) => b.id !== bulletId));
    } catch (e) {
      setError(e.response?.data?.code || e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen p-8 max-w-3xl mx-auto bg-stone-50">
      <header className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-stone-900">Job descriptions</h1>
        <Link to="/" className="text-sm text-stone-600 underline">
          Dashboard
        </Link>
      </header>

      {error && (
        <div className="mb-4 rounded border border-red-200 bg-red-50 text-red-800 text-sm p-3">{error}</div>
      )}

      <div className="bg-white border border-stone-200 rounded-lg p-6 space-y-4">
        <input
          className="w-full border border-stone-300 rounded px-3 py-2 text-sm"
          placeholder="Job title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <input
          className="w-full border border-stone-300 rounded px-3 py-2 text-sm"
          placeholder="Company"
          value={company}
          onChange={(e) => setCompany(e.target.value)}
        />
        <textarea
          className="w-full border border-stone-300 rounded px-3 py-2 text-sm min-h-[160px]"
          placeholder="Paste job description"
          value={rawText}
          onChange={(e) => setRawText(e.target.value)}
        />
        <button
          type="button"
          disabled={busy || !rawText.trim()}
          onClick={runAnalyze}
          className="bg-stone-800 text-white text-sm rounded px-4 py-2 disabled:opacity-50"
        >
          Analyze
        </button>
      </div>

      {requirements.length > 0 && (
        <section className="mt-8">
          <h2 className="text-lg font-medium text-stone-900 mb-3">Requirements</h2>
          <ul className="space-y-2">
            {requirements.map((r) => (
              <li key={r.id} className="bg-white border border-stone-200 rounded p-3 text-sm text-stone-800">
                <span className="text-stone-500 uppercase text-xs mr-2">{r.importance}</span>
                {r.requirement_text}
              </li>
            ))}
          </ul>
        </section>
      )}

      {scores && (
        <section className="mt-8 bg-white border border-stone-200 rounded-lg p-6">
          <h2 className="text-lg font-medium text-stone-900 mb-2">Scores</h2>
          <p className="text-sm text-stone-600 mb-3">{scores.disclaimer}</p>
          <div className="grid grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-stone-500">Requirement match</p>
              <p className="text-xl font-semibold">{scores.scores.requirement_match.value}</p>
            </div>
            <div>
              <p className="text-stone-500">Evidence coverage</p>
              <p className="text-xl font-semibold">{scores.scores.evidence_coverage.value}</p>
            </div>
            <div>
              <p className="text-stone-500">ATS</p>
              <p className="text-xl font-semibold">
                {scores.scores.ats_compatibility.value ?? "—"}
              </p>
            </div>
          </div>
        </section>
      )}

      {requirements.length > 0 && (
        <section className="mt-8">
          <h2 className="text-lg font-medium text-stone-900 mb-3">Optimize</h2>
          <input
            className="w-full border border-stone-300 rounded px-3 py-2 text-sm mb-2"
            placeholder="resume_template_id (UUID)"
            value={templateId}
            onChange={(e) => setTemplateId(e.target.value)}
          />
          <button
            type="button"
            disabled={busy}
            onClick={runOptimize}
            className="border border-stone-300 bg-white text-sm rounded px-4 py-2"
          >
            Generate resume bullets
          </button>
        </section>
      )}

      {pendingBullets.length > 0 && (
        <section className="mt-8">
          <h2 className="text-lg font-medium text-stone-900 mb-3">Pending bullets</h2>
          <ul className="space-y-3">
            {pendingBullets.map((b) => (
              <li key={b.id} className="bg-white border border-stone-200 rounded p-4 text-sm">
                <p className="text-stone-800 mb-2">{b.content}</p>
                <p className="text-xs text-stone-500 mb-2">
                  validation: {b.validation_status} · {b.change_reason}
                </p>
                <button
                  type="button"
                  disabled={busy || b.validation_status === "failed"}
                  onClick={() => onApprove(b.id)}
                  className="bg-stone-800 text-white text-xs rounded px-3 py-1 disabled:opacity-50"
                >
                  Approve
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}