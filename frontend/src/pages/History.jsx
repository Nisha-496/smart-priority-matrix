import { Error_, QUADRANTS, useLoad } from "../ui.jsx";

const nice = (v) => (v ? QUADRANTS[v]?.title ?? v : "—");
const when = (v) => new Date(v).toLocaleString();
const words = (key) => key.replaceAll("_", " ");
const shortText = (v) => (v === "None" || v === "" ? "empty" : String(v).slice(0, 60));

// Turns {"title": ["Old", "New"]} into "title: Old -> New".
function describe(changes) {
  return Object.entries(changes).map(([key, value]) => {
    if (key === "scoring_config") return "scoring rules updated";
    if (Array.isArray(value)) return `${words(key)}: ${shortText(value[0])} \u2192 ${shortText(value[1])}`;
    return `${words(key)}: ${shortText(value)}`;
  }).join("; ");
}

export default function History({ base }) {
  const [decisions, e1] = useLoad(`${base}/decisions`);
  const [audit, e2] = useLoad(`${base}/audit`);
  return (
    <>
      <Error_ text={e1 || e2} />
      <h3>Decision log</h3>
      <p><a href={`/api${base}/reports/decisions.csv`}>Download CSV</a></p>
      {decisions?.length === 0 && <p className="muted">No decisions yet.</p>}
      {decisions?.length > 0 && (
        <div className="table-wrap"><table>
          <thead><tr><th>When</th><th>Task</th><th>What</th><th>Original</th><th>Suggested</th><th>Final</th><th>Action</th><th>Reason</th></tr></thead>
          <tbody>
            {decisions.map((d) => (
              <tr key={d.id}>
                <td>{when(d.created_at)}</td><td>{d.task_title}</td><td>{d.field}</td>
                <td>{nice(d.original_value)}</td><td>{nice(d.suggested_value)}</td><td>{nice(d.final_value)}</td>
                <td>{d.action}</td><td>{d.reason || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
      <h3>Audit trail (latest 200 changes)</h3>
      <div className="table-wrap"><table>
        <thead><tr><th>When</th><th>Item</th><th>Action</th><th>Changes</th></tr></thead>
        <tbody>
          {(audit ?? []).map((a) => (
            <tr key={a.id}>
              <td>{when(a.created_at)}</td><td>{a.entity} #{a.entity_id}</td><td>{a.action}</td>
              <td className="changes">{Object.keys(a.changes).length ? describe(a.changes) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table></div>
    </>
  );
}
