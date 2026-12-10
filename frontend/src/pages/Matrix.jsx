import { useState } from "react";
import { api } from "../api.js";
import { Badge, dueText, Error_, isOpen, QUADRANTS, useAction, useLoad } from "../ui.jsx";

export default function Matrix({ base }) {
  const [tasks, loadError, reload] = useLoad(`${base}/tasks`);
  const [move, setMove] = useState(null); // { task, target }
  const [reason, setReason] = useState("");
  const { error, busy, run } = useAction();

  const startMove = (task, target) => {
    if (task && target !== task.quadrant) { setMove({ task, target }); setReason(""); }
  };

  const confirm = (e) => {
    e.preventDefault();
    run(async () => {
      // Moving back to the calculated quadrant removes the override.
      const value = move.target === move.task.calculated_quadrant ? null : move.target;
      await api(`${base}/tasks/${move.task.id}/override`,
        { method: "POST", body: { field: "quadrant", value, reason } });
      setMove(null);
      await reload();
    });
  };

  const open = (tasks ?? []).filter(isOpen);
  return (
    <>
      <p className="muted">Drag a card, or use its menu, to move it. Moves are recorded with your reason.</p>
      <Error_ text={error || loadError} />
      {move && (
        <form className="card row" onSubmit={confirm}>
          <span>Move <strong>{move.task.title}</strong> to <strong>{QUADRANTS[move.target].title}</strong></span>
          <input autoFocus required minLength={3} placeholder="Why?" value={reason}
            onChange={(e) => setReason(e.target.value)} />
          <button disabled={busy}>Confirm</button>
          <button type="button" className="link" onClick={() => setMove(null)}>Cancel</button>
        </form>
      )}
      <div className="matrix">
        {Object.entries(QUADRANTS).map(([key, q]) => (
          <section key={key} className={`quadrant ${key}`}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const id = Number(e.dataTransfer.getData("text/plain"));
              startMove(open.find((t) => t.id === id), key);
            }}>
            <h3>{q.title} <small>{q.hint}</small></h3>
            {open.filter((t) => t.quadrant === key).map((t) => (
              <div className="card task" key={t.id} draggable
                onDragStart={(e) => e.dataTransfer.setData("text/plain", String(t.id))}>
                <strong>{t.title}</strong>
                <div className="row">
                  <Badge kind="plain">Score {t.score}</Badge>
                  {t.blocked && <Badge kind="critical">Blocked</Badge>}
                  {t.quadrant_overridden && <Badge kind="medium">Moved manually</Badge>}
                </div>
                <small className="muted">{dueText(t)}</small>
                <select aria-label={`Move ${t.title}`} value={t.quadrant} onChange={(e) => startMove(t, e.target.value)}>
                  {Object.entries(QUADRANTS).map(([k, v]) => <option key={k} value={k}>{v.title}</option>)}
                </select>
              </div>
            ))}
          </section>
        ))}
      </div>
    </>
  );
}
