import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  createApplication,
  deleteApplication,
  listApplications,
  updateApplication,
} from "../api/applications";

const STATUSES = ["saved", "applied", "interview", "offer", "rejected", "withdrawn"];

function apiErrorMessage(err) {
  const data = err?.response?.data;
  if (!data) return err?.message || "Request failed";
  if (typeof data.detail === "string") return data.detail;
  if (data.code) return `${data.code}`;
  return "Request failed";
}

export default function Applications() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [ready, setReady] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    job_description_id: "",
    resume_version_id: "",
    status: "saved",
    notes: "",
  });

  async function load() {
    setLoading(true);
    setLoadError("");
    try {
      const res = await listApplications();
      setItems(res.data.items || []);
      setTotal(res.data.total ?? 0);
      setReady(true);
    } catch (err) {
      setLoadError(apiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    if (!form.job_description_id.trim()) {
      setError("Job description id is required");
      return;
    }
    const payload = {
      job_description_id: form.job_description_id.trim(),
      status: form.status,
      notes: form.notes.trim() || null,
    };
    if (form.resume_version_id.trim()) {
      payload.resume_version_id = form.resume_version_id.trim();
    }
    try {
      await createApplication(payload);
      setForm({ job_description_id: "", resume_version_id: "", status: "saved", notes: "" });
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function changeStatus(id, status) {
    setError("");
    try {
      await updateApplication(id, { status });
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function remove(id) {
    setError("");
    try {
      await deleteApplication(id);
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  return (
    <div className="min-h-screen p-8 max-w-3xl mx-auto">
      <header className="mb-8 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-stone-900">Applications</h1>
        <Link to="/" className="text-sm text-stone-600 underline">
          Dashboard
        </Link>
      </header>

      {loadError && (
        <p className="mb-4 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
          {loadError}{" "}
          <Link to="/login" className="underline">
            Sign in
          </Link>
        </p>
      )}
      {error && (
        <p className="mb-4 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      <form
        onSubmit={handleCreate}
        className="mb-8 rounded-lg border border-stone-200 bg-white p-6 space-y-4"
      >
        <h2 className="text-lg font-medium text-stone-800">Add application</h2>
        <label className="block text-sm text-stone-600">
          Job description id
          <input
            className="mt-1 w-full rounded border border-stone-300 px-3 py-2 text-stone-900"
            value={form.job_description_id}
            onChange={(e) => setForm({ ...form, job_description_id: e.target.value })}
            placeholder="uuid"
          />
        </label>
        <label className="block text-sm text-stone-600">
          Resume version id (optional)
          <input
            className="mt-1 w-full rounded border border-stone-300 px-3 py-2 text-stone-900"
            value={form.resume_version_id}
            onChange={(e) => setForm({ ...form, resume_version_id: e.target.value })}
            placeholder="uuid"
          />
        </label>
        <label className="block text-sm text-stone-600">
          Status
          <select
            className="mt-1 w-full rounded border border-stone-300 px-3 py-2 text-stone-900"
            value={form.status}
            onChange={(e) => setForm({ ...form, status: e.target.value })}
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-stone-600">
          Notes
          <textarea
            className="mt-1 w-full rounded border border-stone-300 px-3 py-2 text-stone-900"
            rows={3}
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
          />
        </label>
        <button
          type="submit"
          className="rounded bg-stone-900 px-4 py-2 text-sm font-medium text-white hover:bg-stone-800"
        >
          Save application
        </button>
      </form>

      <section className="rounded-lg border border-stone-200 bg-white p-6">
        <h2 className="text-lg font-medium text-stone-800 mb-4">
          Tracker {ready ? `(${total})` : ""}
        </h2>
        {loading ? (
          <p className="text-stone-600 text-sm">Loading…</p>
        ) : !ready ? null : items.length === 0 ? (
          <p className="text-stone-600 text-sm">No applications yet.</p>
        ) : (
          <ul className="divide-y divide-stone-100">
            {items.map((row) => (
              <li key={row.id} className="py-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-medium text-stone-900">Job {row.job_description_id}</p>
                  {row.resume_version_id && (
                    <p className="text-xs text-stone-500">Resume {row.resume_version_id}</p>
                  )}
                  {row.notes && <p className="text-sm text-stone-700 mt-1">{row.notes}</p>}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    className="rounded border border-stone-300 px-2 py-1 text-sm"
                    value={row.status}
                    onChange={(e) => changeStatus(row.id, e.target.value)}
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => remove(row.id)}
                    className="text-sm text-red-700 underline"
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}