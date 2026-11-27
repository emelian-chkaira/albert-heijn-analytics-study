import { Artifacts } from "../../shared/ui/Artifacts";
import { Card } from "../../shared/ui/ui";
import type { Result } from "./api";

export function ResultView({ result }: { result: Result }) {
  return (
    <>
      <Card title="What it says">
        <ul className="insights">{result.summary.map((line) => <li key={line}>{line}</li>)}</ul>
      </Card>
      <Artifacts items={result.artifacts} />
    </>
  );
}
