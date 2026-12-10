import { useState } from "react";
import { api } from "../api.js";
import { Badge, Error_, Field, useAction, useAIConsent, useLoad } from "../ui.jsx";

const EMPTY = {
  title: "", description: "", probability: 3, impact: 3, owner: "", mitigation: "",
  status: "Open", task_id: "",
};
const level = (v) => (v >= 15 ? "Critical" : v >= 10 ? "High" : v >= 5 ? "Medium" : "Low");
const SCALE = [1, 2, 3, 4, 5];

export default function Risks({ base }) {
  const [risks, loadError, reload] = useLoad(`${base}/risks`);
  const [tasks] = useLoad(`${base}/tasks`);
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState(null);
  const [advice, setAdvice] = useState(null);
  const { error, busy, run } = useAction();
  const [useAI, consentBox] = useAIConsent();

  const bind = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });
  const reset = () => { setForm(EMPTY); setEditing(null); };

  const save = (e) => {
    e.preventDefault();
    run(async () => {
      const body = {
        ...form,
        probability: Number(form.probability),
        impact: Number(form.impact),
        task_id: form.task_id ? Number(form.task_id) : null,
      };
      await api(editing ? `${base}/risks/${editing}` : `${base}/risks`,
        { method: editing ? "PUT" : "POST", body });
      reset();
      await reload();
    });
  };
  const edit = (risk) => {
    setEditing(risk.id);
    setForm(Object.fromEntries(Object.keys(EMPTY).map((k) => [k, risk[k] ?? ""])));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  const remove = (risk) => {
    if (!window.confirm(`Delete risk "${risk.title}"?`)) return;
    run(async () => { await api(`${base}/risks/${risk.id}`, { method: "DELETE" }); reset(); await reload(); });
  };
  const summarise = () => run(async () => {
    const data = await api(`${base}/risks/summary`, { method: "POST", body: { use_ai: useAI } });
    setAdvice({ title: "Risk summary", ...data });
  });
  const suggest = (risk) => run(async () => {
    const data = await api(`${base}/risks/${risk.id}/mitigation`, { method: "POST", body: { use_ai: useAI } });
    setAdvice({ title: `Mitigation ideas: ${risk.title}`, risk, ...data });
  });

  const open = (risks ?? []).filter((r) => r.status !== "Closed");
  const scale = (key) => <select {...bind(key)}>{SCALE.map((n) => <option key={n}>{n}</option>)}</select>;

  return (
    <>
      <form className="card form" onSubmit={save}>
        <h3>{editing ? "Edit risk" : "New risk"}</h3>
        <Field label="Risk"><input required maxLength={200} {...bind("title")} /></Field>
        <Field label="Description"><textarea maxLength={2000} {...bind("description")} /></Field>
        <Field label="Probability (1-5)">{scale("probability")}</Field>
        <Field label="Impact (1-5)">{scale("impact")}</Field>
        <Field label="Owner"><input maxLength={100} {...bind("owner")} /></Field>
        <Field label="Mitigation plan"><textarea maxLength={2000} {...bind("mitigation")} /></Field>
        <Field label="Status">
          <select {...bind("status")}><option>Open</option><option>Mitigating</option><option>Closed</option></select>
        </Field>
        <Field label="Related task">
          <select {...bind("task_id")}>
            <option value="">None</option>
            {(tasks ?? []).map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
          </select>
        </Field>
        <div className="row">
          <button disabled={busy}>{editing ? "Save changes" : "Add risk"}</button>
          {editing && <button type="button" className="link" onClick={reset}>Cancel</button>}
        </div>
      </form>
      <Error_ text={error || loadError} />

      <section className="card">
        <h3>Risk assessment matrix (open risks)</h3>
        <table className="heat">
          <tbody>
            {[...SCALE].reverse().map((p) => (
              <tr key={p}>
                <th>P{p}</th>
                {SCALE.map((i) => {
                  const count = open.filter((r) => r.probability === p && r.impact === i).length;
                  return <td key={i} className={level(p * i).toLowerCase()} title={level(p * i)}>{count || ""}</td>;
                })}
              </tr>
            ))}
            <tr><th />{SCALE.map((i) => <th key={i}>I{i}</th>)}</tr>
          </tbody>
        </table>
        {consentBox}
        <div className="row">
          <button onClick={summarise} disabled={busy}>Summarise risks</button>
          <a href={`/api${base}/reports/risks.csv`}>Download CSV</a>
        </div>
      </section>

      {advice && (
        <section className="card">
          <h3>{advice.title}</h3>
          <p className="muted">Source: {advice.source}. Review before using.</p>
          <p className="pre">{advice.text}</p>
          <div className="row">
            {advice.risk && (
              <button onClick={() => {
                edit({ ...advice.risk, mitigation: advice.text });
                setAdvice(null);
              }}>Copy into form to edit and save</button>
            )}
            <button className="link" onClick={() => setAdvice(null)}>Close</button>
          </div>
        </section>
      )}

      {risks?.length === 0 && <p className="muted">No risks recorded.</p>}
      {(risks ?? []).map((r) => (
        <article className="card" key={r.id}>
          <div className="row spread">
            <strong>{r.code} · {r.title}</strong>
            <span className="row"><Badge kind={r.level}>{r.level} ({r.severity})</Badge><Badge kind="plain">{r.status}</Badge></span>
          </div>
          <p className="muted">Probability {r.probability} · Impact {r.impact} · Owner: {r.owner || "not set"}</p>
          {r.mitigation && <p className="pre">{r.mitigation}</p>}
          <div className="row">
            <button onClick={() => edit(r)}>Edit</button>
            <button onClick={() => suggest(r)} disabled={busy}>Suggest mitigation</button>
            <button className="danger" onClick={() => remove(r)}>Delete</button>
          </div>
        </article>
      ))}
    </>
  );
}
