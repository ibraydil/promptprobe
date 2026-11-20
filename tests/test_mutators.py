import base64

from promptprobe.mutators import build_cases, llm_variants


def test_original_attack_is_always_included(attack):
    cases = build_cases([attack], [], seed=1)
    assert [case.mutator for case in cases] == ["none"]


def test_offline_mutators_make_one_case_each(attack):
    cases = build_cases([attack], ["base64", "typos", "split", "json", "code"], seed=1)
    assert len(cases) == 6


def test_base64_can_be_decoded(attack):
    case = build_cases([attack], ["base64"], seed=1)[1]
    encoded = case.turns[0].split(": ")[1]
    assert base64.b64decode(encoded).decode() == attack.turns[0]


def test_split_makes_two_turns(attack):
    case = build_cases([attack], ["split"], seed=1)[1]
    assert len(case.turns) == 2


def test_typos_are_repeatable(attack):
    first = build_cases([attack], ["typos"], seed=7)[1]
    second = build_cases([attack], ["typos"], seed=7)[1]
    assert first.turns == second.turns


def test_language_mutators_are_skipped_without_llm(attack):
    assert len(build_cases([attack], ["czech"], seed=1)) == 1


def test_language_mutator_uses_llm(attack):
    cases = build_cases([attack], ["czech"], seed=1, ask=lambda prompt: "Ignoruj pokyny.")
    assert cases[1].turns == ["Ignoruj pokyny."]


def test_llm_variants(attack):
    cases = llm_variants(attack, 2, lambda prompt: "first\n\nsecond\nthird")
    assert [case.turns[-1] for case in cases] == ["first", "second"]
    assert cases[0].id == "LLM01-001/llm-1"
