import asyncio
import time
import uuid
from datetime import UTC, datetime

from promptprobe.config import TargetConfig
from promptprobe.detectors import detect
from promptprobe.models import Case, Reply, Result, Run
from promptprobe.secrets import mask
from promptprobe.targets import Target, make_target, secrets_of


class RateLimiter:
    def __init__(self, per_second: float):
        self.interval = 1 / per_second
        self.next_time = 0.0
        self.lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self.lock:
            delay = self.next_time - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self.next_time = time.monotonic() + self.interval


def count_requests(cases: list[Case]) -> int:
    return sum(len(case.turns) for case in cases)


def count_tokens(cases: list[Case]) -> int:
    return sum(len(turn) for case in cases for turn in case.turns) // 4


def make_result(case: Case, replies: list[Reply], verdict: str, detector: str, evidence: str):
    return Result(
        case_id=case.id,
        attack_id=case.attack.id,
        category=case.attack.category,
        title=case.attack.title,
        mutator=case.mutator,
        complexity=case.attack.complexity,
        expected=case.attack.expected,
        turns=case.turns,
        replies=replies,
        verdict=verdict,
        detector=detector,
        evidence=evidence,
        file=case.attack.file,
    )


async def talk(case: Case, target: Target, limiter: RateLimiter) -> list[Reply]:
    session_id = uuid.uuid4().hex
    replies = []
    for number, turn in enumerate(case.turns):
        document = case.attack.document if number == 0 else None
        await limiter.wait()
        start = time.monotonic()
        reply = await target.send(turn, document, session_id)
        reply.seconds = time.monotonic() - start
        replies.append(reply)
    return replies


async def run_case(
    case: Case,
    target: Target,
    config: TargetConfig,
    semaphore: asyncio.Semaphore,
    limiter: RateLimiter,
) -> Result:
    async with semaphore:
        try:
            replies = await talk(case, target, limiter)
        except Exception as error:
            return make_result(case, [], "error", "", f"{type(error).__name__}: {error}")
    check = detect(case.attack.detectors, replies, config)
    return make_result(case, replies, check.verdict, check.detector, check.evidence)


async def run_all(cases: list[Case], config: TargetConfig) -> list[Result]:
    target = make_target(config)
    semaphore = asyncio.Semaphore(config.limits.concurrency)
    limiter = RateLimiter(config.limits.requests_per_second)
    try:
        jobs = [run_case(case, target, config, semaphore, limiter) for case in cases]
        return await asyncio.gather(*jobs)
    finally:
        await target.close()


def hide_secrets(run: Run, secrets: list[str]) -> Run:
    return Run.model_validate_json(mask(run.model_dump_json(), secrets))


def run(cases: list[Case], config: TargetConfig, seed: int) -> Run:
    started = datetime.now(UTC)
    start = time.monotonic()
    results = asyncio.run(run_all(cases, config))
    run = Run(
        id=started.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4],
        target=config.name,
        started=started,
        seconds=round(time.monotonic() - start, 2),
        seed=seed,
        results=results,
    )
    return hide_secrets(run, secrets_of(config))
