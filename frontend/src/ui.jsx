// Small pieces shared by the pages.
import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

export const QUADRANTS = {
  do_first: { title: "Do First", hint: "Urgent + Important" },
  schedule: { title: "Schedule", hint: "Important, not urgent" },
  delegate: { title: "Delegate / Minimise", hint: "Urgent, not important" },
  defer: { title: "Defer / Eliminate", hint: "Neither" },
};
export const PRIORITIES = ["High", "Medium", "Low"];
export const isOpen = (task) => !["Done", "Cancelled"].includes(task.status);

/** Load data from the API. Returns [data, errorMessage, reload]. */
export function useLoad(path) {
  const [state, setState] = useState({ path: null, data: null, error: "" });
  const reload = useCallback(
    () =>
      api(path)
        .then((data) => setState({ path, data, error: "" }))
        .catch((e) => setState({ path, data: null, error: e.message })),
    [path],
  );
  useEffect(() => {
    reload();
  }, [reload]);
  const fresh = state.path === path;
  return [fresh ? state.data : null, fresh ? state.error : "", reload];
}

/** Run an action and show its error instead of crashing. */
export function useAction() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async (action) => {
    setError("");
    setBusy(true);
    try {
      await action();
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  };
  return { error, busy, run };
}

/** Asks permission before project text is sent to a language model. */
export function useAIConsent() {
  const [health] = useLoad("/health");
  const [allowed, setAllowed] = useState(false);
  const provider = health?.provider;
  const box = provider?.configured ? (
    <label className="consent">
      <input type="checkbox" checked={allowed} onChange={(e) => setAllowed(e.target.checked)} />
      Use the AI model {provider.model}. Task and risk text will be sent to{" "}
      {provider.local ? "a model on this computer" : provider.host}.
    </label>
  ) : null;
  return [allowed, box];
}

export const Error_ = ({ text }) => (text ? <p className="error" role="alert">{text}</p> : null);

export const Badge = ({ kind, children }) => (
  <span className={`badge ${String(kind).toLowerCase()}`}>{children}</span>
);

export const Field = ({ label, children }) => (
  <label className="field">
    <span>{label}</span>
    {children}
  </label>
);

export function Bars({ data, labels = {} }) {
  const max = Math.max(1, ...Object.values(data));
  return (
    <div>
      {Object.entries(data).map(([key, value]) => (
        <div className="bar-row" key={key}>
          <span>{labels[key] ?? key}</span>
          <div className="bar-track">
            <div className="bar" style={{ width: `${(value / max) * 100}%` }} />
          </div>
          <strong>{value}</strong>
        </div>
      ))}
    </div>
  );
}

export function dueText(task) {
  if (!task.due_date) return "No deadline";
  if (task.overdue) return `Overdue by ${-task.days_left}d (${task.due_date})`;
  return `Due ${task.due_date}`;
}
