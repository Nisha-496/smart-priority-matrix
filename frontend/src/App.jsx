import { useEffect, useState } from "react";
import { api } from "./api.js";
import { Error_, Field, useAction, useLoad } from "./ui.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Tasks from "./pages/Tasks.jsx";
import Matrix from "./pages/Matrix.jsx";
import Dependencies from "./pages/Dependencies.jsx";
import Risks from "./pages/Risks.jsx";
import Assistant from "./pages/Assistant.jsx";
import History from "./pages/History.jsx";
import Settings from "./pages/Settings.jsx";
import Account, { PrivacyNotice } from "./pages/Account.jsx";

const PAGES = {
  Dashboard, Tasks, Matrix, Dependencies, Risks,
  "AI Assistant": Assistant, History, Settings, Account,
};

function Login({ onLogin }) {
  const [isNew, setNew] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const { error, busy, run } = useAction();
  const input = (key, type = "text", extra = {}) => (
    <input type={type} required value={form[key]} {...extra}
      onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
  );
  const submit = (e) => {
    e.preventDefault();
    run(async () => {
      const { name, email, password } = form;
      await api(`/auth/${isNew ? "register" : "login"}`, {
        method: "POST",
        body: isNew ? { name, email, password } : { email, password },
      });
      onLogin();
    });
  };
  return (
    <form className="card login" onSubmit={submit}>
      <h1>Smart Priority Matrix</h1>
      <p className="muted">Decide what to do first.</p>
      {isNew && <Field label="Name">{input("name")}</Field>}
      <Field label="Email">{input("email", "email")}</Field>
      <Field label="Password">{input("password", "password", { minLength: isNew ? 8 : undefined })}</Field>
      <Error_ text={error} />
      <button disabled={busy}>{isNew ? "Create account" : "Log in"}</button>
      <button type="button" className="link" onClick={() => setNew(!isNew)}>
        {isNew ? "I already have an account" : "Create a new account"}
      </button>
      <details>
        <summary>Privacy</summary>
        <PrivacyNotice />
      </details>
    </form>
  );
}

function Workspace({ onLogout }) {
  const [projects, loadError, reload] = useLoad("/projects");
  const [selected, setSelected] = useState(null);
  const [page, setPage] = useState("Dashboard");
  const [name, setName] = useState("");
  const { error, run } = useAction();

  if (!projects) return <main>{loadError ? <Error_ text={loadError} /> : "Loading..."}</main>;
  const project = projects.find((p) => p.id === selected) ?? projects[0];
  const Page = PAGES[page];

  const create = (e) => {
    e.preventDefault();
    run(async () => {
      const created = await api("/projects", { method: "POST", body: { name } });
      await reload();
      setSelected(created.id);
      setName("");
    });
  };

  return (
    <>
      <header>
        <strong>Smart Priority Matrix</strong>
        {project && (
          <select aria-label="Project" value={project.id} onChange={(e) => setSelected(Number(e.target.value))}>
            {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        )}
        <form onSubmit={create} className="row">
          <input placeholder="New project name" required value={name} onChange={(e) => setName(e.target.value)} />
          <button>Add project</button>
        </form>
        <button className="link" onClick={onLogout}>Log out</button>
      </header>
      <Error_ text={error} />
      {!project && page === "Account" ? (
        <main>
          <button className="link" onClick={() => setPage("Dashboard")}>Back</button>
          <Account onLogout={onLogout} />
        </main>
      ) : project ? (
        <>
          <nav>
            {Object.keys(PAGES).map((key) => (
              <button key={key} className={key === page ? "active" : ""} onClick={() => setPage(key)}>{key}</button>
            ))}
          </nav>
          <main>
            <Page key={project.id} project={project} base={`/projects/${project.id}`}
              reloadProjects={reload} onLogout={onLogout} />
          </main>
        </>
      ) : (
        <main>
          <p>Create your first project using the box above.</p>
          <button className="link" onClick={() => setPage("Account")}>Account and privacy</button>
        </main>
      )}
    </>
  );
}

export default function App() {
  const [loggedIn, setLoggedIn] = useState(null); // null while checking

  useEffect(() => {
    api("/auth/me").then(() => setLoggedIn(true), () => setLoggedIn(false));
  }, []);

  const logout = () => api("/auth/logout", { method: "POST" }).finally(() => setLoggedIn(false));

  if (loggedIn === null) return <main>Loading...</main>;
  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />;
  return <Workspace onLogout={logout} />;
}
