import { CopyButton } from "./CopyButton";

/** One command per row, each with its own copy button. */
export function CodeRows({ lines, what }: { lines: string[]; what: string }) {
  return (
    <ul className="code-rows">
      {lines.map((line, index) => (
        <li key={`${index}-${line}`}>
          <code>
            <span className="prompt" aria-hidden="true">
              $
            </span>
            {line}
          </code>
          <CopyButton text={line} what={`${what} command`} />
        </li>
      ))}
    </ul>
  );
}
