import React, { useState } from "react";
import { api } from "./api";

export function Brand() {
  return (
    <span className="brand">
      <span className="stamp" aria-hidden="true">
        t
      </span>
      Ticket Desk
    </span>
  );
}

export default function Account({ onSignIn, message }) {
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    const credentials = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true);
    setError("");
    try {
      if (register)
        await api("/auth/register", { method: "POST", data: credentials });
      const session = await api("/auth/login", {
        method: "POST",
        data: credentials,
      });
      onSignIn(session);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="access">
      <div className="access-art" aria-hidden="true">
        <div className="art-lines"></div>
        <div className="art-ticket">
          <span>Ticket Desk</span>
          <b>
            Admit
            <br />
            one.
          </b>
          <i></i>
        </div>
      </div>
      <section className="access-panel">
        <Brand />
        <div>
          <h1>{register ? "Create an account" : "Welcome back."}</h1>
          <p>
            {register
              ? "Create an account to reserve tickets."
              : "Sign in to book events and manage your tickets."}
          </p>
        </div>
        <form onSubmit={submit} className="grid gap-4">
          <label>
            Email
            <input
              name="email"
              type="email"
              autoComplete="email"
              required
              maxLength="254"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              minLength={register ? 10 : 1}
              maxLength="256"
              required
            />
          </label>
          {register && <small>Use at least 10 characters.</small>}
          {(error || message) && (
            <p role="alert" className="error">
              {error || message}
            </p>
          )}
          <button disabled={busy} className="primary">
            {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
          </button>
        </form>
        <div className="switch-account">
          <span>
            {register ? "Already registered?" : "New to Ticket Desk?"}
          </span>
          <button
            className="text-btn"
            disabled={busy}
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Sign in" : "Create account"}
          </button>
        </div>
      </section>
    </main>
  );
}
