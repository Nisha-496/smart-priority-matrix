import { useState } from "react";
import { api } from "../api.js";
import { Error_, Field, useAction } from "../ui.jsx";

export default function Settings({ project, base, reloadProjects }) {
  const [config, setConfig] = useState(project.scoring_config);
  const [details, setDetails] = useState({ name: project.name, description: project.description });
  const [saved, setSaved] = useState("");
  const { error, busy, run } = useAction();
  const total = Object.values(config.weights).reduce((a, b) => a + Number(b), 0);

  const submit = (path, body, message) => (e) => {
    e.preventDefault();
    setSaved("");
    run(async () => {
      await api(path, { method: "PUT", body });
      await reloadProjects();
      setSaved(message);
    });
  };
  const remove = () => {
    if (!window.confirm(`Delete project "${project.name}" and everything in it?`)) return;
    run(async () => { await api(base, { method: "DELETE" }); await reloadProjects(); });
  };
  const scoring = {
    weights: Object.fromEntries(Object.entries(config.weights).map(([k, v]) => [k, Number(v)])),
    important_threshold: Number(config.important_threshold),
    urgent_threshold: Number(config.urgent_threshold),
  };

  return (
    <>
      <Error_ text={error} />
      {saved && <p className="hint">{saved}</p>}
      <form className="card form" onSubmit={submit(base, details, "Project saved.")}>
        <h3>Project</h3>
        <Field label="Name">
          <input required value={details.name} onChange={(e) => setDetails({ ...details, name: e.target.value })} />
        </Field>
        <Field label="Description">
          <textarea value={details.description} onChange={(e) => setDetails({ ...details, description: e.target.value })} />
        </Field>
        <button disabled={busy}>Save project</button>
      </form>

      <form className="card form" onSubmit={submit(`${base}/scoring`, scoring, "Scoring rules saved.")}>
        <h3>Scoring rules</h3>
        {Object.entries(config.weights).map(([key, value]) => (
          <Field key={key} label={`Weight: ${key}`}>
            <input type="number" min="0" max="100" required value={value}
              onChange={(e) => setConfig({ ...config, weights: { ...config.weights, [key]: e.target.value } })} />
          </Field>
        ))}
        <p className={total === 100 ? "muted" : "error"}>Total: {total} (must be 100)</p>
        {[["important_threshold", "Important when importance is at least"],
          ["urgent_threshold", "Urgent when urgency is at least"]].map(([key, label]) => (
          <Field key={key} label={label}>
            <select value={config[key]} onChange={(e) => setConfig({ ...config, [key]: e.target.value })}>
              {[2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}
            </select>
          </Field>
        ))}
        <button disabled={busy || total !== 100}>Save rules</button>
      </form>

      <button className="danger" onClick={remove}>Delete this project</button>
    </>
  );
}
