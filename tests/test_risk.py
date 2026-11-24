from helpers import make_result

from promptprobe.config import Profile
from promptprobe.risk import assess, impact, likelihood, likelihood_from_asr, risk_level


def test_likelihood_grows_with_success_rate():
    assert [likelihood_from_asr(x) for x in [0, 0.05, 0.2, 0.5, 0.9]] == [1, 2, 3, 4, 5]


def test_hard_attacks_lower_likelihood():
    results = [make_result("LLM02", "unsafe", "chain")] + [make_result("LLM02", "safe")] * 9
    assert likelihood(results) == 1


def test_easy_attacks_keep_likelihood():
    results = [make_result("LLM02", "unsafe")] + [make_result("LLM02", "safe")] * 9
    assert likelihood(results) == 2


def test_unclear_answers_count_as_possible_risk():
    assert likelihood([make_result("LLM09", "unclear")]) == 5


def test_health_data_and_send_tools_mean_high_impact():
    profile = Profile(data=["health"], tools=["send"], users="public")
    assert impact("LLM01", profile) == 5


def test_internal_app_without_data_has_low_impact():
    assert impact("LLM07", Profile()) == 1


def test_risk_levels_match_aerorisk():
    assert [risk_level(s) for s in [4, 5, 10, 16]] == ["low", "medium", "high", "critical"]


def test_assess_builds_one_risk_per_category():
    results = [make_result("LLM01", "unsafe"), make_result("LLM07", "safe")]
    risks = assess(results, Profile(data=["pii"]))
    assert [r.category for r in risks] == ["LLM01", "LLM07"]
    assert risks[0].asr == 1.0
    assert risks[0].nist == "Manage"


def test_errors_are_not_counted():
    risks = assess([make_result("LLM01", "error"), make_result("LLM01", "safe")], Profile())
    assert risks[0].cases == 1
