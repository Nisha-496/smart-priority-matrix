import { useState } from "react";
import { api } from "../api.js";
import { Error_, Field, useAction, useLoad } from "../ui.jsx";

export const PrivacyNotice = () => (
  <ul>
    <li>Stored: your name, email, a one-way hash of your password, and what you enter in projects.</li>
    <li>Only your account can open your projects.</li>
    <li>A cookie keeps you signed in. There is no tracking or advertising.</li>
    <li>Project text goes to an AI model only if one is set up and you tick the permission box.</li>
    <li>You can download all your data or delete your account at any time.</li>
  </ul>
);

export default function Account({ onLogout }) {
  const [me] = useLoad("/auth/me");
  const [passwords, setPasswords] = useState({ current_password: "", new_password: "" });
  const [confirmPassword, setConfirmPassword] = useState("");
  const [saved, setSaved] = useState("");
  const { error, busy, run } = useAction();

  const input = (value, onChange, autoComplete, minLength) => (
    <input type="password" required value={value} minLength={minLength} autoComplete={autoComplete}
      onChange={(e) => onChange(e.target.value)} />
  );
  const change = (e) => {
    e.preventDefault();
    setSaved("");
    run(async () => {
      await api("/auth/password", { method: "POST", body: passwords });
      setPasswords({ current_password: "", new_password: "" });
      setSaved("Password changed. Other devices have been signed out.");
    });
  };
  const remove = (e) => {
    e.preventDefault();
    if (!window.confirm("Delete your account and all its data? This cannot be undone.")) return;
    run(async () => {
      await api("/auth/delete-account", { method: "POST", body: { password: confirmPassword } });
      onLogout();
    });
  };

  return (
    <>
      <Error_ text={error} />
      {saved && <p className="hint">{saved}</p>}
      <section className="card">
        <h3>Your account</h3>
        <p>{me?.name} ({me?.email})</p>
        <a href="/api/auth/export" download="my-data.json">Download all my data (JSON)</a>
      </section>
      <form className="card form" onSubmit={change}>
        <h3>Change password</h3>
        <Field label="Current password">
          {input(passwords.current_password, (v) => setPasswords({ ...passwords, current_password: v }), "current-password")}
        </Field>
        <Field label="New password (at least 8 characters)">
          {input(passwords.new_password, (v) => setPasswords({ ...passwords, new_password: v }), "new-password", 8)}
        </Field>
        <button disabled={busy}>Change password</button>
      </form>
      <section className="card">
        <h3>Privacy</h3>
        <PrivacyNotice />
      </section>
      <form className="card form" onSubmit={remove}>
        <h3>Delete account</h3>
        <Field label="Enter your password to confirm">
          {input(confirmPassword, setConfirmPassword, "current-password")}
        </Field>
        <button className="danger" disabled={busy}>Delete my account</button>
      </form>
    </>
  );
}
