import { useMemo, useState } from "react";
import type { Sample } from "../data/types";
import {
  CommandsIcon,
  PitfallsIcon,
  StepsIcon,
  VerifyIcon,
  WhenIcon,
} from "../icons";
import { barcode, parseSkill } from "../lib/skill";
import type { Section } from "../lib/skill";
import { CodeRows } from "./Code";
import { CopyButton } from "./CopyButton";
import { Inline } from "./Inline";
import type { ReactNode } from "react";

const GLYPHS: Record<string, ReactNode> = {
  "When to use": <WhenIcon />,
  Steps: <StepsIcon />,
  Commands: <CommandsIcon />,
  Pitfalls: <PitfallsIcon />,
  Verification: <VerifyIcon />,
};

function SectionView({ section, index }: { section: Section; index: number }) {
  return (
    <section className="skill-section" style={{ "--i": index } as React.CSSProperties}>
      <h4 className="skill-heading">
        {GLYPHS[section.heading]}
        {section.heading}
      </h4>
      {section.paragraphs.map((p) => (
        <p key={p} className="skill-note">
          <Inline text={p} />
        </p>
      ))}
      {section.bullets.length > 0 ? (
        <ul className="skill-bullets">
          {section.bullets.map((b) => (
            <li key={b}>
              <Inline text={b} />
            </li>
          ))}
        </ul>
      ) : null}
      {section.steps.length > 0 ? (
        <ol className="skill-steps">
          {section.steps.map((step, n) => (
            <li key={step.text}>
              <span className="step-no">{String(n + 1).padStart(2, "0")}</span>
              <div>
                <p className="step-text">
                  <Inline text={step.text} />
                </p>
                {step.sub.length > 0 ? (
                  <ul className="step-sub">
                    {step.sub.map((s) => (
                      <li key={s}>
                        <Inline text={s} />
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
            </li>
          ))}
        </ol>
      ) : null}
      {section.code.length > 0 ? <CodeRows lines={section.code} what={section.heading.toLowerCase()} /> : null}
    </section>
  );
}

export function SkillCard({ sample }: { sample: Sample }) {
  const [raw, setRaw] = useState(false);
  const skill = useMemo(() => parseSkill(sample.skill), [sample.skill]);
  const bars = useMemo(() => barcode(skill.name), [skill.name]);
  const hasSteps = skill.sections.some((s) => s.steps.length > 0);

  return (
    <section className="pane card" aria-labelledby="skill-title">
      <header className="pane-head">
        <h3 id="skill-title" className="pane-title">
          <StepsIcon /> the skill
        </h3>
        <div className="head-tools">
          <div className="seg" role="group" aria-label="View">
            <button type="button" aria-pressed={!raw} onClick={() => setRaw(false)}>
              card
            </button>
            <button type="button" aria-pressed={raw} onClick={() => setRaw(true)}>
              raw
            </button>
          </div>
          <CopyButton text={sample.skill} what="SKILL.md" />
        </div>
      </header>
      <div className="pane-scroll" tabIndex={0} role="region" aria-label="Generated SKILL.md">
        {raw ? (
          <pre className="raw">{sample.skill}</pre>
        ) : !hasSteps ? (
          <div className="pane-empty">
            <p>No steps were found, so no card.</p>
            <p className="muted">The tool writes nothing and exits with code 1 in this case.</p>
          </div>
        ) : (
          <article className="skill" key={sample.id}>
            <p className="skill-kicker">SKILL.md</p>
            <h3 className="skill-name">{skill.name}</h3>
            <p className="skill-desc">{skill.description}</p>
            {skill.sections.map((section, index) => (
              <SectionView key={section.heading} section={section} index={index} />
            ))}
            <div className="barcode" aria-hidden="true">
              {bars.map((width, index) => (
                <span key={index} style={{ width }} />
              ))}
            </div>
          </article>
        )}
      </div>
      <footer className="pane-foot">
        <span>{sample.cli_log.join(" · ")}</span>
      </footer>
    </section>
  );
}
