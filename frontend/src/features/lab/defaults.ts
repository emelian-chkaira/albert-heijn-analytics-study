// Choose sensible starting inputs for an analysis on any dataset.
import type { Column } from "../explore/api";
import type { Analysis, Inputs, Param } from "./api";

export function fits(param: Param, column: Column): boolean {
  return !param.kind || column.kind === param.kind;
}

/** On the dataset the analysis was designed for, use its example; otherwise guess from names. */
export function defaultInputs(analysis: Analysis, dataset: string, columns: Column[]): Inputs {
  if (dataset === analysis.dataset) return { ...analysis.example };
  const inputs: Inputs = {};
  for (const param of analysis.params) {
    if (param.type === "number" || param.type === "choice") {
      inputs[param.name] = param.default ?? param.choices[0] ?? 0;
      continue;
    }
    const usable = columns.filter((c) => fits(param, c));
    const hinted = usable.find((c) => param.hint && new RegExp(param.hint).test(c.name));
    if (param.type === "columns") {
      inputs[param.name] = usable.filter((c) => c.kind === "number" && !c.name.endsWith("id")).slice(0, 4).map((c) => c.name);
    } else {
      inputs[param.name] = hinted?.name ?? "";
    }
  }
  return inputs;
}
