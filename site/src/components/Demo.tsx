import { useEffect, useState } from "react";
import type { Sample } from "../data/types";
import type { Load } from "../useSamples";
import { SessionLog } from "./SessionLog";
import { SkillCard } from "./SkillCard";

function useNarrow(): boolean {
  const query = "(max-width: 819px)";
  const [narrow, setNarrow] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const list = window.matchMedia(query);
    const onChange = () => setNarrow(list.matches);
    list.addEventListener("change", onChange);
    return () => list.removeEventListener("change", onChange);
  }, []);
  return narrow;
}

export function Demo({ load, onRetry }: { load: Load; onRetry: () => void }) {
  const [active, setActive] = useState("clean");
  const [tab, setTab] = useState<"session" | "skill">("skill");
  const narrow = useNarrow();
  const sample = load.status === "ready" ? load.samples.find((s) => s.id === active) : undefined;

  return (
    <section className="demo" id="demo" aria-labelledby="demo-title">
      <div className="demo-intro">
        <h2 id="demo-title" className="eyebrow">
          A messy session, then the skill it becomes
        </h2>
        <p className="demo-note">
          Real output of <code>dsc</code> on three synthetic sessions. Nothing here comes from a real
          transcript.
        </p>
      </div>

      <div className="picker" role="group" aria-label="Sample session">
        {(load.status === "ready" ? load.samples : PLACEHOLDER).map((s) => (
          <button
            key={s.id}
            type="button"
            className="chip"
            aria-pressed={s.id === active}
            disabled={load.status !== "ready"}
            onClick={() => setActive(s.id)}
          >
            {s.label}
          </button>
        ))}
        <p className="picker-blurb" aria-live="polite">
          {sample ? sample.blurb : "\u00a0"}
        </p>
      </div>

      <p className="cmdline" aria-live="polite">
        <span className="prompt" aria-hidden="true">$</span>
        {sample ? sample.command : "dsc distill session.jsonl -o skills/\u2026"}
      </p>

      {narrow ? (
        <div className="tabs" role="tablist" aria-label="Session or skill">
          {(["skill", "session"] as const).map((name) => (
            <button
              key={name}
              role="tab"
              type="button"
              id={`tab-${name}`}
              aria-selected={tab === name}
              aria-controls="demo-panel"
              onClick={() => setTab(name)}
            >
              {name}
            </button>
          ))}
        </div>
      ) : null}

      <div
        className="columns"
        id="demo-panel"
        role={narrow ? "tabpanel" : undefined}
        aria-labelledby={narrow ? `tab-${tab}` : undefined}
      >
        {load.status === "loading" ? <Loading /> : null}
        {load.status === "error" ? <Failed onRetry={onRetry} /> : null}
        {sample && (!narrow || tab === "session") ? <SessionLog sample={sample} /> : null}
        {sample && (!narrow || tab === "skill") ? <SkillCard sample={sample} /> : null}
      </div>
    </section>
  );
}

const PLACEHOLDER = [
  { id: "clean", label: "clean" },
  { id: "retries", label: "retries" },
  { id: "correction", label: "correction" },
] as Pick<Sample, "id" | "label" | "blurb">[];

function Loading() {
  return (
    <div className="state" role="status">
      <span className="spinner" aria-hidden="true" />
      <p>Loading the sample sessions</p>
    </div>
  );
}

function Failed({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="state" role="alert">
      <p>The sample data did not load.</p>
      <button type="button" className="btn" onClick={onRetry}>
        retry
      </button>
    </div>
  );
}
