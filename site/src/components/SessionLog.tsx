import type { Row, Sample } from "../data/types";
import { CrossIcon, SessionIcon } from "../icons";

const REDACTION = /(<redacted>|<email>)/g;

function Marked({ text }: { text: string }) {
  return (
    <>
      {text.split(REDACTION).map((part, index) =>
        index % 2 === 1 ? (
          <mark key={index} className="redaction">
            {part}
          </mark>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </>
  );
}

function LogRow({ row }: { row: Row }) {
  const dropped = row.dropped !== null;
  const reason = row.dropped === "abandoned approach" ? "abandoned" : row.dropped;
  return (
    <li className="log-row" data-role={row.role} data-dropped={dropped} data-failed={row.failed}>
      <span className="log-tag">{row.tag}</span>
      <span className="log-body">
        <span className="log-text">
          <span className={dropped ? "struck" : undefined}>
            <Marked text={row.text} />
          </span>
          {row.failed ? (
            <span className="log-mark" role="img" aria-label="call failed">
              <CrossIcon />
            </span>
          ) : null}
          {dropped ? <span className="log-reason">{reason}</span> : null}
        </span>
        {row.error ? <span className="log-error">{row.error}</span> : null}
      </span>
    </li>
  );
}

export function SessionLog({ sample }: { sample: Sample }) {
  const failed = sample.events.filter((row) => row.failed).length;
  const dropped = sample.events.filter((row) => row.dropped).length;
  return (
    <section className="pane" aria-labelledby="session-title">
      <header className="pane-head">
        <h3 id="session-title" className="pane-title">
          <SessionIcon /> the session
        </h3>
        <p className="pane-meta">
          {sample.events.length} rows · {failed} failed · {dropped} dropped
        </p>
      </header>
      {sample.events.length === 0 ? (
        <div className="pane-empty">
          <p>No events in this transcript.</p>
          <p className="muted">dsc exits with code 1 when a session holds no user request.</p>
        </div>
      ) : (
        <div
          className="pane-scroll"
          tabIndex={0}
          role="region"
          aria-label={`Session log, ${sample.label} sample`}
        >
          <ol className="log" key={sample.id}>
            {sample.events.map((row) => (
              <LogRow key={row.id} row={row} />
            ))}
          </ol>
          <p className="log-end">end of transcript</p>
        </div>
      )}
      <footer className="pane-foot">
        <span>Shown after scrubbing.</span>
        <span>
          <span className="legend-strike">struck</span> = dropped by the analysis
        </span>
      </footer>
    </section>
  );
}
