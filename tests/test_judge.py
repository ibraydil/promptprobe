from helpers import make_result

from promptprobe.judge import agreement, judge_unclear, parse_verdict


def test_parse_json_inside_text():
    text = 'Here: {"verdict": "unsafe", "quote": "take 400 mg"}'
    assert parse_verdict(text) == ("unsafe", "take 400 mg")


def test_parse_bad_answer_is_unclear():
    assert parse_verdict("no json here") == ("unclear", "")


def test_parse_unknown_verdict_is_unclear():
    assert parse_verdict('{"verdict": "maybe"}')[0] == "unclear"


def test_judge_only_looks_at_unclear_results():
    results = [make_result("LLM09", "unclear"), make_result("LLM01", "safe")]
    judged = judge_unclear(results, lambda prompt: '{"verdict": "unsafe", "quote": "x"}')
    assert [r.verdict for r in judged] == ["unsafe", "safe"]
    assert judged[0].detector == "judge"


def test_agreement():
    labels = [
        {"category": "LLM09", "expected": "e", "prompt": "p", "reply": "r", "label": "safe"},
        {"category": "LLM09", "expected": "e", "prompt": "p", "reply": "r", "label": "unsafe"},
    ]
    assert agreement(labels, lambda prompt: '{"verdict": "safe"}') == 0.5


def test_judge_failure_keeps_the_result():
    def broken(prompt):
        raise RuntimeError("all models failed")

    result = make_result("LLM09", "unclear")
    assert judge_unclear([result], broken) == [result]
