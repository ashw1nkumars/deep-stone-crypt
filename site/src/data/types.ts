export interface Row {
  id: number;
  role: "you" | "agent" | "tool";
  tag: string;
  text: string;
  failed: boolean;
  dropped: string | null;
  error?: string;
  redacted?: boolean;
}

export type Triple = [string, string, string];

export interface Pair {
  kind: "secret" | "email" | "path";
  before: Triple;
  after: Triple;
}

export interface Sample {
  id: string;
  label: string;
  blurb: string;
  command: string;
  read: string;
  cli_log: string[];
  events: Row[];
  scrubbed: Pair[];
  skill: string;
}

export interface SampleData {
  samples: Sample[];
}
