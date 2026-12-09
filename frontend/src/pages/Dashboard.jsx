import { useEffect, useState } from "react";
import { LogOut } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { api, clearAccessToken } from "../api/client";

export default function Dashboard() {
  const [me, setMe] = useState(null);
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([api.get("/auth/me"), api.get("/profile")])
      .then(([meRes, profRes]) => {
        setMe(meRes.data);
        setProfile(profRes.data);
      })
      .catch((err) => {
        if (err.response?.status === 401) {
          navigate("/login", { replace: true });
          return;
        }
        setError("Could not load account");
      });
  }, [navigate]);

  async function logout() {
    await api.post("/auth/logout");
    clearAccessToken();
    navigate("/login");
  }

  if (error) {
    return (
      <div className="p-8">
        <p className="text-red-600">{error}</p>
        <Link to="/login" className="underline">
          Sign in
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 max-w-2xl mx-auto">
      <header className="flex items-center justify-between mb-8">
        <h1 className="text-2xl font-semibold text-stone-900">Resume Tailor</h1>
        <button
          type="button"
          onClick={logout}
          className="inline-flex items-center gap-2 text-sm border border-stone-300 rounded px-3 py-1.5"
        >
          <LogOut size={16} /> Log out
        </button>
      </header>
      <div className="bg-white border border-stone-200 rounded-lg p-6">
        {!me ? (
          <p className="text-stone-600">Loading…</p>
        ) : (
          <>
            <p className="text-sm text-stone-500">Signed in as</p>
            <p className="text-lg font-medium">{me.email}</p>
            {profile && (
              <p className="mt-2 text-stone-700">
                Profile name: <span className="font-medium">{profile.full_name}</span>
              </p>
            )}
            <nav className="mt-6 flex flex-col gap-2 text-sm">
              <Link className="underline" to="/profile">Master profile</Link>
              <Link className="underline" to="/jobs">Job descriptions</Link>
              <Link className="underline" to="/applications">Applications</Link>
            </nav>
          </>
        )}
      </div>
    </div>
  );
}