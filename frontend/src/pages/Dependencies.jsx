import { useState } from "react";
import { api } from "../api.js";
import { Badge, Error_, useAction, useLoad } from "../ui.jsx";

export default function Dependencies({ base }) {
  const [tasks, tasksError] = useLoad(`${base}/tasks`);
  const [links, linksError, reload] = useLoad(`${base}/dependencies`);
  const [form, setForm] = useState({ predecessor_id: "", successor_id: "" });
  const [impact, setImpact] = useState(null);
  const { error, busy, run } = useAction();

  if (!tasks || !links) return <Error_ text={tasksError || linksError} />;
  const byId = Object.fromEntries(tasks.map((t) => [t.id, t]));
  const successors = (id) => links.filter((l) => l.predecessor_id === id);
  const roots = tasks.filter((t) => successors(t.id).length && !links.some((l) => l.successor_id === t.id));

  const add = (e) => {
    e.preventDefault();
    run(async () => {
      await api(`${base}/dependencies`, {
        method: "POST",
        body: { predecessor_id: Number(form.predecessor_id), successor_id: Number(form.successor_id) },
      });
      setImpact(null);
      await reload();
    });
  };
  const remove = (id) => run(async () => {
    await api(`${base}/dependencies/${id}`, { method: "DELETE" });
    setImpact(null);
    await reload();
  });
  const showImpact = (task) => run(async () =>
    setImpact({ task, affected: await api(`${base}/tasks/${task.id}/impact`) }));

  // The chain is drawn as a tree. Cycles are impossible, so the recursion always ends.
  const tree = (task) => (
    <li key={task.id}>
      <button className="link" onClick={() => showImpact(task)}>{task.title}</button>{" "}
      <Badge kind="plain">{task.status}</Badge> {task.blocked && <Badge kind="critical">Blocked</Badge>}
      <ul>{successors(task.id).map((l) => tree(byId[l.successor_id])).filter(Boolean)}</ul>
    </li>
  );

  const picker = (key, label) => (
    <select required aria-label={label} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}>
      <option value="">{label}</option>
      {tasks.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
    </select>
  );

  return (
    <>
      <form className="card row" onSubmit={add}>
        {picker("successor_id", "This task…")}
        <span>depends on</span>
        {picker("predecessor_id", "…this task")}
        <button disabled={busy}>Add dependency</button>
      </form>
      <Error_ text={error} />
      <section className="card">
        <h3>Dependency chains</h3>
        <p className="muted">Click a task to see what a delay would affect.</p>
        {roots.length === 0 ? <p className="muted">No dependencies yet.</p> : <ul className="tree">{roots.map(tree)}</ul>}
      </section>
      {impact && (
        <section className="card">
          <h3>If “{impact.task.title}” is delayed</h3>
          {impact.affected.length === 0 ? <p>No other open task is affected.</p> : (
            <ul>{impact.affected.map((t) => (
              <li key={t.id}>{t.title} ({t.priority}{t.due_date ? `, due ${t.due_date}` : ""})</li>
            ))}</ul>
          )}
        </section>
      )}
      {links.length > 0 && (
        <table>
          <thead><tr><th>First (predecessor)</th><th>Then (successor)</th><th>Check</th><th /></tr></thead>
          <tbody>
            {links.map((l) => (
              <tr key={l.id}>
                <td>{byId[l.predecessor_id]?.title}</td>
                <td>{byId[l.successor_id]?.title}</td>
                <td>{l.deadline_conflict ? <Badge kind="high">Deadline conflict</Badge> : "OK"}</td>
                <td><button className="danger" onClick={() => remove(l.id)}>Remove</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
