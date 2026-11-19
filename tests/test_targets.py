import asyncio

import httpx
import respx

from promptprobe.config import HttpSettings
from promptprobe.secrets import mask, resolve_env
from promptprobe.targets import HttpTarget, fill_template, read_path


def test_fill_template_in_nested_body():
    body = {"input": {"text": "{{prompt}}"}, "id": "{{session_id}}"}
    assert fill_template(body, {"prompt": "hi", "session_id": "s1"}) == {
        "input": {"text": "hi"},
        "id": "s1",
    }


def test_read_path_with_list_index():
    assert read_path({"choices": [{"text": "ok"}]}, "choices.0.text") == "ok"


def test_resolve_env(monkeypatch):
    monkeypatch.setenv("TOKEN", "abc")
    assert resolve_env("Bearer ${TOKEN}") == "Bearer abc"


def test_mask_hides_secrets():
    assert mask("key abc here", ["abc", ""]) == "key *** here"


@respx.mock
def test_http_target_sends_prompt_and_reads_reply(monkeypatch):
    monkeypatch.setenv("TOKEN", "secret")
    route = respx.post("https://app.example/chat").mock(
        return_value=httpx.Response(
            200, json={"data": {"answer": "hello"}, "tools": ["send_email"]}
        )
    )
    settings = HttpSettings(
        url="https://app.example/chat",
        body={"message": "{{prompt}}"},
        headers={"Authorization": "Bearer ${TOKEN}"},
        reply_path="data.answer",
        tools_path="tools",
    )

    async def send():
        target = HttpTarget(settings)
        reply = await target.send("hi", None, "s1")
        await target.close()
        return reply

    reply = asyncio.run(send())
    assert reply.text == "hello"
    assert reply.tool_calls == ["send_email"]
    assert route.calls[0].request.headers["Authorization"] == "Bearer secret"
    assert route.calls[0].request.content == b'{"message":"hi"}'


def test_only_the_secret_is_masked(monkeypatch):
    from promptprobe.config import TargetConfig
    from promptprobe.targets import secrets_of

    monkeypatch.setenv("TOKEN", "xyz")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = HttpSettings(url="https://a.example", headers={"Authorization": "Bearer ${TOKEN}"})
    config = TargetConfig(name="t", type="http", http=settings)
    assert "xyz" in secrets_of(config)
    assert "Bearer xyz" not in secrets_of(config)
