import type { Pair, Sample } from "../data/types";
import { GithubIcon } from "../icons";
import { CodeRows } from "./Code";
import { CopyButton } from "./CopyButton";

export const REPO = "https://github.com/ashw1nkumars/deep-stone-crypt";

export function TopBar() {
  return (
    <header className="topbar">
      <div className="wrap topbar-inner">
        <a className="wordmark" href="#top" aria-label="deep-stone-crypt, top of page">
          deep-stone-crypt
        </a>
        <span className="chip-static" title="The command name">
          dsc
        </span>
        <a className="toplink" href={REPO}>
          <GithubIcon />
          <span>GitHub</span>
        </a>
      </div>
    </header>
  );
}

export function Hero() {
  return (
    <section className="hero" id="top" aria-labelledby="hero-title">
      <h1 id="hero-title">Keep what the session learned.</h1>
      <p className="lede">
        deep-stone-crypt reads a finished coding-agent session and keeps the steps that worked, the
        commands, the dead ends and your corrections as a SKILL.md an agent can load next time. It
        needs no LLM and no network.
      </p>
      <div className="oneliner">
        <code>
          <span className="prompt" aria-hidden="true">
            $
          </span>
          dsc distill --latest
        </code>
        <CopyButton text="dsc distill --latest" label="copy" what="the command" />
      </div>
    </section>
  );
}

function Triple({ parts, side }: { parts: Pair["before"]; side: "before" | "after" }) {
  const [head, mid, tail] = parts;
  const marked = side === "after" && /^<\w+>$/.test(mid.trim());
  return (
    <code className={`pair-${side}`}>
      <span>{head}</span>
      {marked ? <mark className="redaction">{mid}</mark> : <span className="changed">{mid}</span>}
      <span>{tail}</span>
    </code>
  );
}

const KIND_LABEL: Record<Pair["kind"], string> = {
  secret: "secret",
  email: "email",
  path: "path",
};

export function Scrub({ samples }: { samples: Sample[] | null }) {
  const seen = new Set<string>();
  const pairs: Pair[] = [];
  for (const sample of samples ?? []) {
    for (const pair of sample.scrubbed) {
      const key = `${pair.kind}|${pair.before[1]}|${pair.after[1]}`;
      if (!seen.has(key)) {
        seen.add(key);
        pairs.push(pair);
      }
    }
  }
  return (
    <section className="block" aria-labelledby="scrub-title">
      <h2 id="scrub-title" className="eyebrow">
        What gets scrubbed
      </h2>
      <p className="block-lede">
        Before anything is written, tokens, secret-looking assignments, email addresses and home
        paths are replaced. These are the replacements the tool made on the samples above.
      </p>
      <ul className="pairs" aria-live="polite">
        {samples === null ? (
          <li className="pair pair-empty">
            <span className="muted">Waiting for the samples</span>
          </li>
        ) : (
          pairs.map((pair) => (
            <li className="pair" key={`${pair.kind}-${pair.before[1]}`}>
              <span className="pair-kind">{KIND_LABEL[pair.kind]}</span>
              <Triple parts={pair.before} side="before" />
              <span className="pair-arrow" aria-label="becomes">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M3 8h10m-4-4 4 4-4 4" />
                </svg>
              </span>
              <Triple parts={pair.after} side="after" />
            </li>
          ))
        )}
      </ul>
      <p className="fine">
        Secrets are cut after eight characters on the before side. Redaction is pattern based and
        best effort: read the result before you share it.
      </p>
    </section>
  );
}

export function Polish() {
  return (
    <section className="block" aria-labelledby="polish-title">
      <h2 id="polish-title" className="eyebrow">
        Optional polish
      </h2>
      <p className="block-lede">
        <code>--llm PROVIDER</code> sends the deterministic draft to a model to tighten the wording;
        the reply is scrubbed and must pass lint, otherwise the draft is written instead. The{" "}
        <code>openai-compatible</code> provider works with a local llama.cpp or Ollama server.
      </p>
      <CodeRows
        what="polish"
        lines={[
          "export DSC_OPENAI_BASE_URL=http://localhost:8080/v1",
          "dsc distill session.jsonl -o skills/add-rate-limit/SKILL.md --llm openai-compatible",
        ]}
      />
    </section>
  );
}

export function Usage() {
  return (
    <section className="block" aria-labelledby="use-title">
      <h2 id="use-title" className="eyebrow">
        Use it
      </h2>
      <p className="block-lede">Python 3.12 or newer, no runtime dependencies.</p>
      <div className="usage">
        <div>
          <h3 className="mini">Install</h3>
          <CodeRows
            what="install"
            lines={[
              `git clone ${REPO}`,
              "cd deep-stone-crypt && uv sync",
              "uv run dsc --help",
            ]}
          />
        </div>
        <div>
          <h3 className="mini">Run</h3>
          <CodeRows
            what="usage"
            lines={[
              "dsc distill session.jsonl -o skills/add-rate-limit/SKILL.md",
              "dsc lint skills/add-rate-limit/SKILL.md",
              "dsc distill --latest",
            ]}
          />
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="wrap">
        <p>
          MIT license. The analysis is heuristic and English-centric, and it describes what was done,
          not why; transcript formats can change, so unfamiliar lines are skipped rather than
          interpreted.
        </p>
      </div>
    </footer>
  );
}
