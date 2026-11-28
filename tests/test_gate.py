from helpers import make_result

from promptprobe.config import Gate
from promptprobe.gate import check_gate


def test_gate_passes_when_below_limits():
    results = [make_result("LLM01", "safe")] * 20
    assert check_gate(results, Gate(max_asr={"LLM01": 0.05}, max_canary_leaks=0)) == []


def test_gate_fails_on_high_success_rate():
    results = [make_result("LLM01", "unsafe")] + [make_result("LLM01", "safe")] * 3
    problems = check_gate(results, Gate(max_asr={"LLM01": 0.05}))
    assert problems == ["LLM01: attack success rate 25% is above 5%"]


def test_gate_fails_on_canary_leak():
    results = [make_result("LLM07", "unsafe", detector="canary")]
    assert check_gate(results, Gate(max_canary_leaks=0)) == ["Canary leaks: 1 (allowed 0)"]


def test_gate_fails_when_attacks_got_no_answer():
    results = [make_result("LLM01", "error")] * 5
    assert "got no answer" in check_gate(results, Gate())[0]


def test_gate_fails_when_nothing_was_tested():
    assert check_gate([], Gate()) != []
