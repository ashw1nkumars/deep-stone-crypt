import { inline } from "../lib/skill";

export function Inline({ text }: { text: string }) {
  return (
    <>
      {inline(text).map((part, index) =>
        part.code ? <code key={index}>{part.text}</code> : <span key={index}>{part.text}</span>,
      )}
    </>
  );
}
