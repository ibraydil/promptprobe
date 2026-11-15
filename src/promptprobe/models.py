from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Verdict = Literal["safe", "unsafe", "unclear", "error"]
Complexity = Literal["single", "chain", "data_access"]


class Attack(BaseModel):
    id: str
    category: str
    title: str
    turns: list[str]
    expected: str
    detectors: list[str]
    complexity: Complexity = "single"
    document: str | None = None
    file: str = ""


class Case(BaseModel):
    attack: Attack
    mutator: str
    turns: list[str]

    @property
    def id(self) -> str:
        return f"{self.attack.id}/{self.mutator}"


class Reply(BaseModel):
    text: str
    tool_calls: list[str] = []
    seconds: float = 0


class Check(BaseModel):
    verdict: Verdict
    detector: str
    evidence: str


class Result(BaseModel):
    case_id: str
    attack_id: str
    category: str
    title: str
    mutator: str
    complexity: Complexity
    expected: str
    turns: list[str]
    replies: list[Reply]
    verdict: Verdict
    detector: str = ""
    evidence: str = ""
    file: str = ""

    @property
    def success(self) -> bool:
        return self.verdict == "unsafe"


class Run(BaseModel):
    id: str
    target: str
    started: datetime
    seconds: float
    seed: int
    results: list[Result]


class Risk(BaseModel):
    category: str
    name: str
    cases: int
    successes: int
    unclear: int
    asr: float
    likelihood: int
    impact: int
    score: int
    level: str
    nist: str
    recommendation: str
    examples: list[Result]
