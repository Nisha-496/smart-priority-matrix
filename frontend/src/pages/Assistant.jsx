import { useState } from "react";
import { api } from "../api.js";
import { Badge, Error_, PRIORITIES, useAction, useAIConsent, useLoad } from "../ui.jsx";

function Suggestion({ item, onDecide, busy }) {
  const [priority, setPriority] = useState(item.suggested_priority);
  const [reason, setReason] = useState("");
  return (
    <li className="card">
      <div className="row spread">
        <strong>{item.title}</strong>
        <Badge kind={item.suggested_priority}>Suggested: {item.suggested_priority}</Badge>
      </div>
      {item.facts && <p className="muted">Verified from your data: {item.facts}</p>}
      <p>{item.reason}</p>
      {item.status !== "pending" ? <Badge kind="plain">You {item.status} this</Badge> : (
        <div className="row">
          <input placeholder="Your reason (needed to edit or reject)" value={reason}
            onChange={(e) => setReason(e.target.value)} />
          <button disabled={busy} onClick={() => onDecide({ action: "accepted", reason })}>Accept</button>
          <select aria-label="Your priority" value={priority} onChange={(e) => setPriority(e.target.value)}>
            {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
          </select>
          <button disabled={busy} onClick={() => onDecide({ action: "edited", final_priority: priority, reason })}>
            Use my priority
          </button>
          <button disabled={busy} className="danger" onClick={() => onDecide({ action: "rejected", reason })}>Reject</button>
        </div>
      )}
    </li>
  );
}

export default function Assistant({ base }) {
  const [history, loadError, reload] = useLoad(`${base}/recommendations`);
  const [question, setQuestion] = useState("");
  const { error, busy, run } = useAction();
  const [useAI, consentBox] = useAIConsent();
  const latest = history?.[0];

  const ask = (e) => {
    e.preventDefault();
    run(async () => {
      await api(`${base}/recommendations`, { method: "POST", body: { question, use_ai: useAI } });
      await reload();
    });
  };
  const decide = (taskId, body) => run(async () => {
    await api(`${base}/recommendations/${latest.id}/decide`,
      { method: "POST", body: { task_id: taskId, ...body } });
    await reload();
  });

  return (
    <>
      <form className="card row" onSubmit={ask}>
        <input className="grow" maxLength={1000} placeholder="What should I prioritise this week?"
          value={question} onChange={(e) => setQuestion(e.target.value)} />
        <button disabled={busy}>{busy ? "Working…" : "Get recommendations"}</button>
      </form>
      {consentBox}
      <p className="muted">Nothing changes until you accept or edit a suggestion. AI text can be wrong, so check it against the verified facts.</p>
      <Error_ text={error || loadError} />
      {latest && (
        <>
          <section className="card">
            <p className="muted">Source: {latest.source} · {new Date(latest.created_at).toLocaleString()}</p>
            {latest.notice && <p className="hint">{latest.notice}</p>}
            {latest.question && <p><em>“{latest.question}”</em></p>}
            <p>{latest.summary}</p>
          </section>
          <ol>
            {latest.items.map((item) => (
              <Suggestion key={`${latest.id}-${item.task_id}`} item={item} busy={busy}
                onDecide={(body) => decide(item.task_id, body)} />
            ))}
          </ol>
        </>
      )}
    </>
  );
}
