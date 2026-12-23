import { useEffect, useRef, useState } from "react";
import { CheckIcon, CopyIcon } from "../icons";

type State = "idle" | "done" | "failed";

/** Copies `text`. Icon-only unless `label` is given; always announces the result. */
export function CopyButton({ text, label, what }: { text: string; label?: string; what: string }) {
  const [state, setState] = useState<State>("idle");
  const timer = useRef<number | undefined>(undefined);
  useEffect(() => () => window.clearTimeout(timer.current), []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setState("done");
    } catch {
      setState("failed");
    }
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setState("idle"), 1600);
  }

  const shown = state === "done" ? "copied" : state === "failed" ? "copy failed" : label;
  return (
    <button
      type="button"
      className="copy"
      data-state={state}
      data-labelled={shown ? "true" : undefined}
      onClick={copy}
      aria-label={`Copy ${what}`}
    >
      {state === "done" ? <CheckIcon /> : <CopyIcon />}
      {shown ? <span aria-hidden="true">{shown}</span> : null}
      <span className="sr-only" role="status">
        {state === "done" ? "Copied" : state === "failed" ? "Copy failed" : ""}
      </span>
    </button>
  );
}
