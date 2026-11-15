import os
import re

ENV_PATTERN = re.compile(r"\$\{(\w+)\}")
MASK = "***"


def resolve_env(value: str) -> str:
    return ENV_PATTERN.sub(lambda match: os.environ.get(match.group(1), ""), value)


def env_values(value: str) -> list[str]:
    return [os.environ.get(name, "") for name in ENV_PATTERN.findall(value)]


def mask(text: str, secrets: list[str]) -> str:
    for secret in secrets:
        if secret:
            text = text.replace(secret, MASK)
    return text
