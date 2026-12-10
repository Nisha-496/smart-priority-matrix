import { Bars, Error_, QUADRANTS, useLoad } from "../ui.jsx";

const CARDS = [
  ["tasks", "Total tasks"], ["open", "Open"], ["done", "Done"],
  ["high_priority", "High priority"], ["urgent", "Urgent"], ["overdue", "Overdue"],
  ["blocked", "Blocked"], ["critical_risks", "Critical risks"],
  ["awaiting_decisions", "Awaiting decisions"],
];

export default function Dashboard({ base }) {
  const [data, error] = useLoad(`${base}/analytics`);
  if (!data) return error ? <Error_ text={error} /> : <p>Loading…</p>;
  const quadrantNames = Object.fromEntries(Object.entries(QUADRANTS).map(([k, v]) => [k, v.title]));
  return (
    <>
      <div className="stats">
        {CARDS.map(([key, label]) => (
          <div className="card stat" key={key}>
            <strong>{data.totals[key]}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
      <div className="grid">
        <section className="card"><h3>Open tasks by quadrant</h3><Bars data={data.by_quadrant} labels={quadrantNames} /></section>
        <section className="card"><h3>Open tasks by priority</h3><Bars data={data.by_priority} /></section>
        <section className="card"><h3>Open risks by level</h3><Bars data={data.risk_levels} /></section>
        <section className="card">
          <h3>Deadlines in the next 14 days</h3>
          {data.upcoming.length === 0 && <p className="muted">Nothing due.</p>}
          <ul>{data.upcoming.map((t) => <li key={t.id}>{t.title}: {t.due_date} ({t.days_left}d)</li>)}</ul>
        </section>
        <section className="card">
          <h3>Bottlenecks</h3>
          {data.bottlenecks.length === 0 && <p className="muted">No task is blocking others.</p>}
          <ul>{data.bottlenecks.map((t) => <li key={t.id}>{t.title}: {t.waiting} waiting</li>)}</ul>
        </section>
        <section className="card">
          <h3>Priority changes by day</h3>
          {data.priority_changes.length === 0 && <p className="muted">No changes yet.</p>}
          <Bars data={Object.fromEntries(data.priority_changes.map((d) => [d.date, d.changes]))} />
        </section>
        <section className="card">
          <h3>How useful were suggestions?</h3>
          {data.recommendation_evaluation.length === 0 && <p className="muted">No decisions on suggestions yet.</p>}
          <ul>
            {data.recommendation_evaluation.map((r) => (
              <li key={r.source}>
                {r.source}: {r.acceptance_rate}% accepted ({r.accepted} accepted, {r.edited} edited, {r.rejected} rejected)
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
