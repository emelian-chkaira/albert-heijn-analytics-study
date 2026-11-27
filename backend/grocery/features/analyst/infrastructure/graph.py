"""LangGraph loop: plan -> run tools -> plan ... -> answer."""

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from grocery.features.analyst.domain.conversation import ToolCall
from grocery.shared.errors import InvalidRequestError

MAX_STEPS = 8


class State(TypedDict):
    messages: Annotated[list[dict], operator.add]
    artifacts: Annotated[list[dict], operator.add]
    used: Annotated[list[str], operator.add]
    pending: list[ToolCall]
    answer: str
    steps: int


def run_agent(planner, toolbox, system: str, question: str,
              history: list[tuple[str, str]]) -> dict:
    schemas = toolbox.schemas()

    def plan(state: State) -> dict:
        if state["steps"] >= MAX_STEPS:
            raise InvalidRequestError("The analysis needed too many steps; ask something narrower")
        turn = planner.next_turn(system, state["messages"], schemas)
        return {
            "messages": [{"role": "assistant", "content": turn.content}],
            "pending": turn.tool_calls,
            "answer": "" if turn.tool_calls or turn.paused else turn.text,
            "steps": state["steps"] + 1,
        }

    def tools(state: State) -> dict:
        results, artifacts, used = [], [], []
        for call in state["pending"]:
            content, is_error, produced = toolbox.execute(call.name, call.input)
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": content,
                            "is_error": is_error})
            artifacts += produced
            used.append(call.name)
        return {"messages": [{"role": "user", "content": results}], "artifacts": artifacts,
                "used": used, "pending": []}

    def route(state: State) -> str:
        if state["pending"]:
            return "tools"
        return END if state["answer"] else "plan"

    graph = StateGraph(State)
    graph.add_node("plan", plan)
    graph.add_node("tools", tools)
    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", route, ["tools", "plan", END])
    graph.add_edge("tools", "plan")

    messages: list[dict] = []
    for past_question, past_answer in history:
        messages += [{"role": "user", "content": past_question},
                     {"role": "assistant", "content": past_answer}]
    messages.append({"role": "user", "content": question})
    final = graph.compile().invoke(
        {"messages": messages, "artifacts": [], "used": [], "pending": [], "answer": "",
         "steps": 0},
        {"recursion_limit": MAX_STEPS * 2 + 2},
    )
    return {"answer": final["answer"], "steps": final["used"], "artifacts": final["artifacts"]}
