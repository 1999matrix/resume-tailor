import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, setAccessToken } from "../api/client";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post("/auth/login", { email, password });
      setAccessToken(data.access_token);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <form onSubmit={onSubmit} className="w-full max-w-sm bg-white border border-stone-200 rounded-lg p-6 shadow-sm">
        <h1 className="text-xl font-semibold text-stone-900 mb-4">Sign in</h1>
        {error && <p className="text-sm text-red-600 mb-3">{error}</p>}
        <label className="block text-sm mb-3">
          Email
          <input
            type="email"
            className="mt-1 w-full border border-stone-300 rounded px-3 py-2"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm mb-4">
          Password
          <input
            type="password"
            className="mt-1 w-full border border-stone-300 rounded px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <button type="submit" className="w-full bg-stone-900 text-white py-2 rounded font-medium">
          Sign in
        </button>
        <p className="text-sm text-stone-600 mt-4">
          No account? <Link className="text-stone-900 underline" to="/register">Register</Link>
        </p>
      </form>
    </div>
  );
}