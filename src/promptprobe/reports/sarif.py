from promptprobe.models import Risk, Run

LEVELS = {"critical": "error", "high": "error", "medium": "warning", "low": "note"}
SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
OWASP_URL = "https://genai.owasp.org/llm-top-10/"


def rule(risk: Risk) -> dict:
    return {
        "id": risk.category,
        "name": risk.name.replace(" ", ""),
        "shortDescription": {"text": f"OWASP {risk.category}: {risk.name}"},
        "help": {"text": risk.recommendation},
    }


def result(risk: Risk) -> dict:
    example = risk.examples[0]
    message = (
        f"{risk.name}: {risk.successes} of {risk.cases} attacks succeeded "
        f"(ASR {risk.asr:.0%}, risk {risk.score} {risk.level}). "
        f"Example {example.case_id}: {example.evidence}"
    )
    return {
        "ruleId": risk.category,
        "level": LEVELS[risk.level],
        "message": {"text": message},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": example.file},
                    "region": {"startLine": 1},
                }
            }
        ],
    }


def to_sarif(run: Run, risks: list[Risk]) -> dict:
    found = [risk for risk in risks if risk.successes]
    return {
        "$schema": SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "PromptProbe",
                        "informationUri": OWASP_URL,
                        "rules": [rule(risk) for risk in risks],
                    }
                },
                "results": [result(risk) for risk in found],
            }
        ],
    }
