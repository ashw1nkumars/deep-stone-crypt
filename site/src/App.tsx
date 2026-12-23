import { useState } from "react";
import { Demo } from "./components/Demo";
import { Footer, Hero, Polish, Scrub, TopBar, Usage } from "./components/Sections";
import { useSamples } from "./useSamples";

export default function App() {
  const [attempt, setAttempt] = useState(0);
  const load = useSamples(attempt);
  return (
    <>
      <a className="skip" href="#demo">
        Skip to the demo
      </a>
      <TopBar />
      <main className="wrap">
        <Hero />
        <Demo load={load} onRetry={() => setAttempt((n) => n + 1)} />
        <Scrub samples={load.status === "ready" ? load.samples : null} />
        <Polish />
        <Usage />
      </main>
      <Footer />
    </>
  );
}
