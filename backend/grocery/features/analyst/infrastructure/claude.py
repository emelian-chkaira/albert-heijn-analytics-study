"""Planner backed by Claude through the official SDK."""

import json

import anthropic

from grocery.features.analyst.domain.conversation import ToolCall, Turn
from grocery.shared.errors import NotReadyError


class ClaudePlanner:
    def __init__(self, api_key: str, model: str, effort: str,
                 client: anthropic.Anthropic | None = None) -> None:
        self.model = model
        self.effort = effort
        self.client = client or anthropic.Anthropic(api_key=api_key)

    def next_turn(self, system: str, messages: list[dict], tools: list[dict]) -> Turn:
        try:
            with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=32000,
                system=system,
                messages=messages,
                tools=tools,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort},
                cache_control={"type": "ephemeral"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            ) as stream:
                response = stream.get_final_message()
        except anthropic.AuthenticationError as exc:
            raise NotReadyError("The Anthropic API key was rejected") from exc
        except anthropic.RateLimitError as exc:
            raise NotReadyError("The AI service is rate limited; try again shortly") from exc
        except anthropic.APIStatusError as exc:
            raise NotReadyError(f"The AI service returned an error ({exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            raise NotReadyError("Could not reach the AI service") from exc
        except json.JSONDecodeError as exc:
            raise NotReadyError("The AI service sent a malformed response") from exc

        if response.stop_reason == "refusal":
            raise NotReadyError("The model declined to answer this request")
        if response.stop_reason == "max_tokens":
            raise NotReadyError("The answer was cut off; try a narrower question")
        calls = [ToolCall(b.id, b.name, b.input) for b in response.content if b.type == "tool_use"]
        text = "\n".join(b.text for b in response.content if b.type == "text").strip()
        return Turn(response.content, text, calls, paused=response.stop_reason == "pause_turn")
