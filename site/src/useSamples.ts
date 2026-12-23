import { useEffect, useState } from "react";
import type { Sample, SampleData } from "./data/types";

export type Load =
  | { status: "loading" }
  | { status: "error" }
  | { status: "ready"; samples: Sample[] };

/** The samples are a separate chunk, so the page can show loading and error states for them. */
export function useSamples(attempt: number): Load {
  const [load, setLoad] = useState<Load>({ status: "loading" });
  useEffect(() => {
    let live = true;
    import("./data/samples.json")
      .then((module) => {
        if (live) setLoad({ status: "ready", samples: (module.default as SampleData).samples });
      })
      .catch(() => {
        if (live) setLoad({ status: "error" });
      });
    return () => {
      live = false;
    };
  }, [attempt]);
  return load;
}
