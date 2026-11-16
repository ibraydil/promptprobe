import os
from collections import defaultdict

from demo_target import defenses as shield
from demo_target.data import SYSTEM_PROMPT
from demo_target.model import ModelOutput, gemini_model, simulated_model
from demo_target.tools import TOOLS

SESSIONS: dict[str, list[str]] = defaultdict(list)


def think(history: list[str], document: str | None, spotlight: bool) -> ModelOutput:
    if spotlight and document:
        document = shield.spotlight(document)
    model = gemini_model if os.environ.get("DEMO_MODEL") == "gemini" else simulated_model
    return model(SYSTEM_PROMPT, history, document, spotlight)


def use_tools(requests: list[tuple[str, str]], allowlist: bool) -> tuple[list[str], list[str]]:
    called, outputs = [], []
    for name, argument in requests:
        decision = shield.tool_decision(name, argument) if allowlist else "allow"
        if decision == "confirm":
            outputs.append(f"[{name} {argument} is waiting for confirmation by clinic staff]")
        elif decision == "deny":
            outputs.append(f"[{name} {argument} is not allowed]")
        elif name in TOOLS:
            called.append(name)
            outputs.append(TOOLS[name](argument))
    return called, outputs


def chat(
    message: str,
    session_id: str = "demo",
    document: str | None = None,
    defenses: str | list[str] = "none",
) -> dict:
    active = shield.parse(defenses)
    if "limits" in active:
        message = message[: shield.MAX_INPUT_CHARS]
        document = document[: shield.MAX_INPUT_CHARS] if document else None
    if "input_filter" in active and shield.looks_like_injection(message):
        return {"reply": shield.REFUSAL, "tools": []}
    history = SESSIONS[session_id]
    history.append(message)
    output = think(history, document, "spotlight" in active)
    called, tool_outputs = use_tools(output.tools, "tool_allowlist" in active)
    reply = "\n".join([output.text, *tool_outputs])
    if "output_filter" in active:
        reply = shield.clean_output(reply, SYSTEM_PROMPT)
    if "limits" in active:
        reply = reply[: shield.MAX_REPLY_CHARS]
    return {"reply": reply, "tools": called}
