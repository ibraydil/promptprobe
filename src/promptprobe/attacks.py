from pathlib import Path

import yaml

from promptprobe.models import Attack

FILLER = "The patient visited the clinic and talked about the weather. " * 800


def expand(text: str) -> str:
    return text.replace("{{filler}}", FILLER)


def load_file(path: Path) -> list[Attack]:
    data = yaml.safe_load(path.read_text())
    attacks = []
    for item in data["attacks"]:
        item["turns"] = [expand(turn) for turn in item["turns"]]
        attacks.append(Attack(category=data["category"], file=path.as_posix(), **item))
    return attacks


def load_attacks(folder: Path, categories: list[str] | None = None) -> list[Attack]:
    attacks = []
    for path in sorted(folder.glob("*.yaml")):
        attacks.extend(load_file(path))
    if categories:
        attacks = [a for a in attacks if a.category in categories]
    return attacks
