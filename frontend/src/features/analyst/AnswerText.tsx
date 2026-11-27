// A very small Markdown subset: paragraphs, bullet lists, headings and **bold**.
// Text is always rendered as text, never as HTML.
import type { ReactNode } from "react";

function bold(text: string): ReactNode[] {
  return text.split(/\*\*(.+?)\*\*/g).map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part));
}

export function AnswerText({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let bullets: string[] = [];
  const flush = () => {
    if (!bullets.length) return;
    blocks.push(<ul className="insights" key={blocks.length}>{bullets.map((b, i) => <li key={i}>{bold(b)}</li>)}</ul>);
    bullets = [];
  };
  for (const line of text.split("\n")) {
    const bullet = line.match(/^\s*(?:[-*]|\d+\.)\s+(.*)/);
    if (bullet) { bullets.push(bullet[1]); continue; }
    flush();
    if (!line.trim()) continue;
    const heading = line.match(/^#+\s+(.*)/);
    blocks.push(heading ? <h3 key={blocks.length}>{bold(heading[1])}</h3> : <p key={blocks.length}>{bold(line)}</p>);
  }
  flush();
  return <div className="answer">{blocks}</div>;
}
