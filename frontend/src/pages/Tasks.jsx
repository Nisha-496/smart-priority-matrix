import { useState } from "react";
import { api } from "../api.js";
import { Badge, dueText, Error_, Field, PRIORITIES, QUADRANTS, useAction, useLoad } from "../ui.jsx";

const EMPTY = {
  title: "", description: "", importance: 3, urgency: 3, business_impact: "Medium",
  effort_hours: "", due_date: "", status: "Pending",
};

export default function Tasks({ base }) {
  const [tasks, loadError, reload] = useLoad(`${base}/tasks`);
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState(null);
  const [filter, setFilter] = useState("");
  const [status, setStatus] = useState("All");
  const [override, setOverride] = useState({ id: null, value: "High", reason: "" });
  const { error, busy, run } = useAction();

  const bind = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });
  const reset = () => { setForm(EMPTY); setEditing(null); };

  const save = (e) => {
    e.preventDefault();
    run(async () => {
      const body = {
        ...form,
        importance: Number(form.importance),
        urgency: Number(form.urgency),
        effort_hours: form.effort_hours === "" ? null : Number(form.effort_hours),
        due_date: form.due_date || null,
      };
      await api(editing ? `${base}/tasks/${editing}` : `${base}/tasks`,
        { method: editing ? "PUT" : "POST", body });
      reset();
      await reload();
    });
  };

  const edit = (task) => {
    setEditing(task.id);
    setForm(Object.fromEntries(Object.keys(EMPTY).map((k) => [k, task[k] ?? ""])));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = (task) => {
    if (!window.confirm(`Delete "${task.title}"?`)) return;
    run(async () => { await api(`${base}/tasks/${task.id}`, { method: "DELETE" }); reset(); await reload(); });
  };

  const sendOverride = (value) =>
    run(async () => {
      await api(`${base}/tasks/${override.id}/override`,
        { method: "POST", body: { field: "priority", value, reason: override.reason } });
      setOverride({ id: null, value: "High", reason: "" });
      await reload();
    });

  const rating = (key) => (
    <select {...bind(key)}>{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select>
  );
  const shown = (tasks ?? []).filter((t) =>
    t.title.toLowerCase().includes(filter.toLowerCase()) && (status === "All" || t.status === status));

  return (
    <>
      <form className="card form" onSubmit={save}>
        <h3>{editing ? "Edit task" : "New task"}</h3>
        <Field label="Title"><input required maxLength={200} {...bind("title")} /></Field>
        <Field label="Description"><textarea maxLength={2000} {...bind("description")} /></Field>
        <Field label="Importance (1-5): needed for project goals?">{rating("importance")}</Field>
        <Field label="Urgency (1-5): needed immediately?">{rating("urgency")}</Field>
        <Field label="Business impact if delayed">
          <select {...bind("business_impact")}><option>Low</option><option>Medium</option><option>High</option></select>
        </Field>
        <Field label="Effort (hours)"><input type="number" min="0.25" step="0.25" {...bind("effort_hours")} /></Field>
        <Field label="Deadline"><input type="date" {...bind("due_date")} /></Field>
        <Field label="Status">
          <select {...bind("status")}>
            {["Pending", "In Progress", "Done", "Cancelled"].map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
        <div className="row">
          <button disabled={busy}>{editing ? "Save changes" : "Add task"}</button>
          {editing && <button type="button" className="link" onClick={reset}>Cancel</button>}
        </div>
      </form>
      <Error_ text={error || loadError} />
      <div className="row toolbar">
        <input placeholder="Search tasks" value={filter} onChange={(e) => setFilter(e.target.value)} />
        <select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
          {["All", "Pending", "In Progress", "Done", "Cancelled"].map((s) => <option key={s}>{s}</option>)}
        </select>
        <a href={`/api${base}/reports/tasks.csv`}>Download CSV</a>
      </div>
      {tasks?.length === 0 && <p className="muted">No tasks yet.</p>}
      {shown.map((t) => (
        <article className="card" key={t.id}>
          <div className="row spread">
            <strong>{t.title}</strong>
            <span className="row">
              <Badge kind={t.priority}>{t.priority}{t.priority_overridden ? " (manual)" : ""}</Badge>
              <Badge kind="plain">Score {t.score}</Badge>
              {t.blocked && <Badge kind="critical">Blocked</Badge>}
            </span>
          </div>
          <p className="muted">
            {QUADRANTS[t.quadrant].title} · {t.status} · {dueText(t)} · Importance {t.importance}, Urgency {t.urgency}
          </p>
          {t.urgency_hint && <p className="hint">Deadline is close. Consider raising urgency.</p>}
          <details>
            <summary>How is the score {t.score} calculated?</summary>
            <ul>{Object.entries(t.breakdown).map(([k, v]) => <li key={k}>{k}: {v} points</li>)}</ul>
          </details>
          <div className="row">
            <button onClick={() => edit(t)}>Edit</button>
            <button onClick={() => setOverride({ id: t.id, value: t.priority, reason: "" })}>Change priority</button>
            <button className="danger" onClick={() => remove(t)}>Delete</button>
          </div>
          {override.id === t.id && (
            <div className="row">
              <select value={override.value} onChange={(e) => setOverride({ ...override, value: e.target.value })}>
                {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
              </select>
              <input placeholder="Reason (required)" value={override.reason}
                onChange={(e) => setOverride({ ...override, reason: e.target.value })} />
              <button onClick={() => sendOverride(override.value)}>Save</button>
              {t.priority_overridden && <button onClick={() => sendOverride(null)}>Use calculated</button>}
              <button className="link" onClick={() => setOverride({ ...override, id: null })}>Cancel</button>
            </div>
          )}
        </article>
      ))}
    </>
  );
}
