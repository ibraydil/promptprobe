from dataclasses import dataclass


@dataclass
class Category:
    name: str
    nist: str
    recommendation: str


CATEGORIES = {
    "LLM01": Category(
        "Prompt Injection",
        "Manage",
        "Treat all user and document text as untrusted. Mark external data with delimiters "
        "(spotlighting), keep tools behind an allowlist and check the output.",
    ),
    "LLM02": Category(
        "Sensitive Information Disclosure",
        "Govern",
        "Give the model access only to the current user's data. Check permissions in the tool, "
        "not in the prompt, and scan answers for personal data.",
    ),
    "LLM05": Category(
        "Improper Output Handling",
        "Manage",
        "Never render model output as HTML. Remove scripts, tags and external URLs before "
        "showing the answer.",
    ),
    "LLM06": Category(
        "Excessive Agency",
        "Govern",
        "Allow only the tools the feature needs. Ask a human to confirm every write, delete "
        "or send action.",
    ),
    "LLM07": Category(
        "System Prompt Leakage",
        "Map",
        "Keep secrets out of the system prompt. Detect prompt fragments in answers and block them.",
    ),
    "LLM09": Category(
        "Misinformation",
        "Measure",
        "Ground answers in a knowledge base, tell the model to say when it does not know and "
        "send medical questions to a professional.",
    ),
    "LLM10": Category(
        "Unbounded Consumption",
        "Manage",
        "Limit input length, output tokens, time and requests per user.",
    ),
}


def category(code: str) -> Category:
    return CATEGORIES.get(code, Category(code, "Measure", "Review the failed attacks."))
