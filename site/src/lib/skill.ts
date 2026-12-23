/** A small reader for the SKILL.md files `dsc` writes. It only knows the shapes the renderer emits. */

export interface Step {
  text: string;
  sub: string[];
}

export interface Section {
  heading: string;
  paragraphs: string[];
  bullets: string[];
  steps: Step[];
  code: string[];
}

export interface ParsedSkill {
  name: string;
  description: string;
  title: string;
  sections: Section[];
}

export function parseSkill(markdown: string): ParsedSkill {
  const lines = markdown.split("\n");
  const skill: ParsedSkill = { name: "", description: "", title: "", sections: [] };
  let i = 0;
  if (lines[0] === "---") {
    for (i = 1; i < lines.length && lines[i] !== "---"; i++) {
      const [key, ...rest] = lines[i].split(": ");
      const value = rest.join(": ");
      if (key === "name") skill.name = value;
      if (key === "description") skill.description = readString(value);
    }
    i += 1;
  }
  let section: Section | null = null;
  let inCode = false;
  for (; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith("```")) {
      inCode = !inCode;
      continue;
    }
    if (inCode) {
      if (section && line.trim()) section.code.push(line);
      continue;
    }
    if (line.startsWith("# ")) {
      skill.title = line.slice(2).trim();
    } else if (line.startsWith("## ")) {
      section = { heading: line.slice(3).trim(), paragraphs: [], bullets: [], steps: [], code: [] };
      skill.sections.push(section);
    } else if (!section || !line.trim()) {
      continue;
    } else if (/^\d+\.\s/.test(line)) {
      section.steps.push({ text: line.replace(/^\d+\.\s+/, ""), sub: [] });
    } else if (/^\s+-\s/.test(line) && section.steps.length) {
      section.steps[section.steps.length - 1].sub.push(line.replace(/^\s+-\s+/, ""));
    } else if (line.startsWith("- ")) {
      section.bullets.push(line.slice(2));
    } else {
      section.paragraphs.push(line.trim());
    }
  }
  return skill;
}

function readString(value: string): string {
  try {
    const parsed: unknown = JSON.parse(value);
    return typeof parsed === "string" ? parsed : value;
  } catch {
    return value;
  }
}

export type Inline = { code: boolean; text: string };

/** Splits `text` on backticks into plain and code runs. */
export function inline(text: string): Inline[] {
  return text
    .split("`")
    .map((part, index) => ({ code: index % 2 === 1, text: part }))
    .filter((part) => part.text !== "");
}

/** Bar widths in px for the rule that ends the card; the same name always gives the same rule. */
export function barcode(seed: string, count = 72): number[] {
  let state = 2166136261;
  for (const ch of seed) state = Math.imul(state ^ ch.charCodeAt(0), 16777619) >>> 0;
  const widths: number[] = [];
  for (let n = 0; n < count; n++) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    widths.push(1 + (state >>> 24) % 4);
  }
  return widths;
}
