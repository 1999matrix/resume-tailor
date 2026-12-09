import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";

export default function Register() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/auth/register", { email, password });
      navigate("/login");
    } catch (err) {
      setError(err.response?.data?.detail || "Registration failed");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <form onSubmit={onSubmit} className="w-full max-w-sm bg-white border border-stone-200 rounded-lg p-6 shadow-sm">
        <h1 className="text-xl font-semibold text-stone-900 mb-4">Create account</h1>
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
          Password (min 8)
          <input
            type="password"
            minLength={8}
            className="mt-1 w-full border border-stone-300 rounded px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <button type="submit" className="w-full bg-stone-900 text-white py-2 rounded font-medium">
          Register
        </button>
        <p className="text-sm text-stone-600 mt-4">
          Have an account? <Link className="text-stone-900 underline" to="/login">Sign in</Link>
        </p>
      </form>
    </div>
  );
}