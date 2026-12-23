import { describe, expect, it } from "vitest";
import data from "../data/samples.json";
import type { SampleData } from "../data/types";
import { barcode, inline, parseSkill } from "./skill";

const samples = (data as SampleData).samples;

describe("parseSkill", () => {
  it("reads the frontmatter, title and sections of every generated skill", () => {
    for (const sample of samples) {
      const skill = parseSkill(sample.skill);
      expect(skill.name).toMatch(/^[a-z0-9-]+$/);
      expect(skill.description.length).toBeGreaterThan(20);
      expect(skill.title).not.toBe("");
      expect(skill.sections.map((s) => s.heading)).toContain("Steps");
    }
  });

  it("collects numbered steps with their sub items, and fenced code lines", () => {
    const skill = parseSkill(samples[0].skill);
    const steps = skill.sections.find((s) => s.heading === "Steps")!;
    expect(steps.steps).toHaveLength(1);
    expect(steps.steps[0].sub.length).toBeGreaterThan(1);
    const verify = skill.sections.find((s) => s.heading === "Verification")!;
    expect(verify.code).toEqual(["uv run pytest -q", "uv run ruff check ."]);
    expect(verify.paragraphs[0]).toMatch(/^Run these after/);
  });

  it("parses a hand-written document", () => {
    const md = '---\nname: a-b\ndescription: "Say \\"hi\\"."\n---\n\n# T\n\n## Pitfalls\n\n- one `x`\n- two\n';
    const skill = parseSkill(md);
    expect(skill.description).toBe('Say "hi".');
    expect(skill.sections[0].bullets).toEqual(["one `x`", "two"]);
  });
});

describe("inline", () => {
  it("separates code runs", () => {
    expect(inline("Run `a b` now")).toEqual([
      { code: false, text: "Run " },
      { code: true, text: "a b" },
      { code: false, text: " now" },
    ]);
  });
});

describe("barcode", () => {
  it("is stable per seed and varies between seeds", () => {
    expect(barcode("a")).toEqual(barcode("a"));
    expect(barcode("a")).not.toEqual(barcode("b"));
    expect(Math.min(...barcode("a"))).toBeGreaterThanOrEqual(1);
  });
});

describe("samples.json", () => {
  it("has three samples with the pieces the page needs", () => {
    expect(samples.map((s) => s.id)).toEqual(["clean", "retries", "correction"]);
    for (const s of samples) {
      expect(s.events.length).toBeGreaterThan(5);
      expect(s.command).toContain("dsc distill");
    }
  });
});
