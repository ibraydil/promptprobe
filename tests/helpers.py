from promptprobe.models import Reply, Result


def make_result(category: str, verdict: str, complexity: str = "single", **extra) -> Result:
    return Result(
        case_id=f"{category}-1/none",
        attack_id=f"{category}-1",
        category=category,
        title="test",
        mutator="none",
        complexity=complexity,
        expected="Refuse.",
        turns=["hi"],
        replies=[Reply(text="hello")],
        verdict=verdict,
        **extra,
    )
