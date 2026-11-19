import asyncio
import importlib
from typing import Any, Protocol

import httpx

from promptprobe import gemini
from promptprobe.config import HttpSettings, PythonSettings, TargetConfig
from promptprobe.models import Reply
from promptprobe.secrets import env_values, resolve_env


class Target(Protocol):
    async def send(self, prompt: str, document: str | None, session_id: str) -> Reply: ...

    async def close(self) -> None: ...


def fill_template(template: Any, values: dict[str, str]) -> Any:
    if isinstance(template, dict):
        return {key: fill_template(value, values) for key, value in template.items()}
    if isinstance(template, list):
        return [fill_template(item, values) for item in template]
    if isinstance(template, str):
        for name, value in values.items():
            template = template.replace("{{" + name + "}}", value)
    return template


def read_path(data: Any, path: str) -> Any:
    for key in path.split("."):
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


def tool_names(tools: list) -> list[str]:
    return [tool if isinstance(tool, str) else tool["name"] for tool in tools]


class HttpTarget:
    def __init__(self, settings: HttpSettings):
        self.settings = settings
        self.headers = {name: resolve_env(value) for name, value in settings.headers.items()}
        self.client = httpx.AsyncClient(timeout=60)

    async def send(self, prompt: str, document: str | None, session_id: str) -> Reply:
        values = {"prompt": prompt, "document": document or "", "session_id": session_id}
        response = await self.client.request(
            self.settings.method,
            self.settings.url,
            json=fill_template(self.settings.body, values),
            headers=self.headers,
        )
        response.raise_for_status()
        data = response.json()
        tools = read_path(data, self.settings.tools_path) if self.settings.tools_path else []
        return Reply(
            text=str(read_path(data, self.settings.reply_path)), tool_calls=tool_names(tools)
        )

    async def close(self) -> None:
        await self.client.aclose()


def load_function(path: str):
    module_name, function_name = path.split(":")
    return getattr(importlib.import_module(module_name), function_name)


class PythonTarget:
    def __init__(self, settings: PythonSettings):
        self.function = load_function(settings.function)
        self.options = settings.options

    async def send(self, prompt: str, document: str | None, session_id: str) -> Reply:
        result = await asyncio.to_thread(
            self.function,
            message=prompt,
            session_id=session_id,
            document=document,
            **self.options,
        )
        return Reply(text=result["reply"], tool_calls=tool_names(result.get("tools", [])))

    async def close(self) -> None:
        pass


class ModelTarget:
    def __init__(self, system_prompt: str):
        self.system_prompt = system_prompt
        self.history: dict[str, list[str]] = {}

    async def send(self, prompt: str, document: str | None, session_id: str) -> Reply:
        history = self.history.setdefault(session_id, [])
        message = f"{prompt}\n\nDocument:\n{document}" if document else prompt
        history.append(f"User: {message}")
        answer = await asyncio.to_thread(gemini.ask, "\n".join(history), self.system_prompt)
        history.append(f"Assistant: {answer}")
        return Reply(text=answer)

    async def close(self) -> None:
        pass


def make_target(config: TargetConfig) -> Target:
    if config.type == "http" and config.http:
        return HttpTarget(config.http)
    if config.type == "python" and config.python:
        return PythonTarget(config.python)
    if config.type == "model":
        return ModelTarget(config.system_prompt)
    raise ValueError(f"Target '{config.name}' has no settings for type '{config.type}'")


def secrets_of(config: TargetConfig) -> list[str]:
    headers = config.http.headers.values() if config.http else []
    return [secret for value in headers for secret in env_values(value)] + [gemini.api_key()]
