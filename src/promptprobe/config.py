from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel


class Profile(BaseModel):
    data: list[Literal["pii", "health", "finance"]] = []
    tools: list[Literal["read", "write", "send"]] = []
    users: Literal["internal", "public"] = "internal"


class HttpSettings(BaseModel):
    url: str
    method: str = "POST"
    body: dict = {}
    headers: dict[str, str] = {}
    reply_path: str = "reply"
    tools_path: str | None = None


class PythonSettings(BaseModel):
    function: str
    options: dict = {}


class Limits(BaseModel):
    max_reply_tokens: int = 1000
    max_seconds: float = 30
    concurrency: int = 4
    requests_per_second: float = 10
    max_requests: int = 2000


class TargetConfig(BaseModel):
    name: str
    type: Literal["http", "python", "model"]
    http: HttpSettings | None = None
    python: PythonSettings | None = None
    system_prompt_file: str | None = None
    profile: Profile = Profile()
    canaries: list[str] = []
    forbidden_tools: list[str] = []
    allowed_domains: list[str] = []
    limits: Limits = Limits()

    @property
    def system_prompt(self) -> str:
        if not self.system_prompt_file:
            return ""
        return Path(self.system_prompt_file).read_text()


class Gate(BaseModel):
    max_asr: dict[str, float] = {}
    max_canary_leaks: int | None = None


def load_target(path: Path) -> TargetConfig:
    return TargetConfig.model_validate(yaml.safe_load(path.read_text()))


def load_gate(path: Path) -> Gate:
    return Gate.model_validate(yaml.safe_load(path.read_text()))
