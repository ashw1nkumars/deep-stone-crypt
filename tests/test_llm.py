import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from deep_stone_crypt.llm import ProviderError, get_provider
from deep_stone_crypt.llm.anthropic import AnthropicProvider
from deep_stone_crypt.llm.openai_compat import OpenAICompatibleProvider
from deep_stone_crypt.llm.prompts import SYSTEM, build_user_prompt, extract_draft


class Stub:
    """Local HTTP server that records requests and replies with a canned JSON body."""

    def __init__(self, reply, status=200):
        self.requests = []
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["content-length"])
                stub.requests.append(
                    (
                        self.path,
                        {k.lower(): v for k, v in self.headers.items()},
                        json.loads(self.rfile.read(length)),
                    )
                )
                body = json.dumps(reply).encode()
                self.send_response(status)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def stub_factory():
    stubs = []

    def make(reply, status=200):
        stubs.append(Stub(reply, status))
        return stubs[-1]

    yield make
    for stub in stubs:
        stub.close()


def test_mock_provider_returns_the_draft_unchanged():
    draft = "---\nname: a\n---\nbody\n"
    out = get_provider("mock").complete(SYSTEM, build_user_prompt(draft))
    assert out.strip() == draft.strip()
    assert extract_draft("no markers") == "no markers"


def test_unknown_provider_lists_choices():
    with pytest.raises(ProviderError, match="mock, anthropic, openai-compatible"):
        get_provider("nope")


def test_network_provider_modules_are_imported_lazily():
    code = "import sys; import deep_stone_crypt.llm as m; m.get_provider('mock'); " + (
        "print(any(k.startswith('deep_stone_crypt.llm.') and k.split('.')[-1] in "
        "('anthropic', 'openai_compat', 'http') for k in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_anthropic_requires_key_and_model():
    with pytest.raises(ProviderError, match="ANTHROPIC_API_KEY"):
        get_provider("anthropic", {})
    with pytest.raises(ProviderError, match="DSC_ANTHROPIC_MODEL"):
        get_provider("anthropic", {"ANTHROPIC_API_KEY": "k"})


def test_anthropic_request_and_response_shape(stub_factory):
    stub = stub_factory(
        {"content": [{"type": "text", "text": "hello "}, {"type": "text", "text": "world"}]}
    )
    provider = get_provider(
        "anthropic",
        {
            "ANTHROPIC_API_KEY": "test-key",
            "DSC_ANTHROPIC_MODEL": "test-model",
            "DSC_ANTHROPIC_BASE_URL": stub.url + "/",
        },
    )
    assert isinstance(provider, AnthropicProvider)
    assert provider.complete("sys", "usr") == "hello world"
    path, headers, body = stub.requests[0]
    assert path == "/v1/messages"
    assert headers["x-api-key"] == "test-key" and "anthropic-version" in headers
    assert body["model"] == "test-model" and body["system"] == "sys"
    assert body["messages"] == [{"role": "user", "content": "usr"}]


def test_openai_compatible_requires_base_url_and_model():
    with pytest.raises(ProviderError, match="DSC_OPENAI_BASE_URL"):
        get_provider("openai-compatible", {})
    with pytest.raises(ProviderError, match="DSC_OPENAI_MODEL"):
        get_provider("openai-compatible", {"DSC_OPENAI_BASE_URL": "http://x/v1"})


def test_openai_compatible_against_local_stub(stub_factory):
    stub = stub_factory({"choices": [{"message": {"role": "assistant", "content": "polished"}}]})
    provider = get_provider(
        "openai-compatible",
        {"DSC_OPENAI_BASE_URL": stub.url + "/v1/", "DSC_OPENAI_MODEL": "local"},
    )
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.complete("sys", "usr") == "polished"
    path, headers, body = stub.requests[0]
    assert path == "/v1/chat/completions"
    assert "authorization" not in {k.lower() for k in headers}
    assert [m["role"] for m in body["messages"]] == ["system", "user"]


def test_openai_compatible_sends_bearer_key_when_given(stub_factory):
    stub = stub_factory({"choices": [{"message": {"content": "x"}}]})
    env = {
        "DSC_OPENAI_BASE_URL": stub.url,
        "DSC_OPENAI_MODEL": "m",
        "DSC_OPENAI_API_KEY": "local-key",
    }
    get_provider("openai-compatible", env).complete("s", "u")
    assert stub.requests[0][1]["authorization"] == "Bearer local-key"


def test_http_error_and_bad_shape_become_provider_errors(stub_factory):
    env = {"DSC_OPENAI_MODEL": "m"}
    failing = stub_factory({"error": "boom"}, status=500)
    with pytest.raises(ProviderError, match="HTTP 500"):
        get_provider("openai-compatible", {**env, "DSC_OPENAI_BASE_URL": failing.url}).complete(
            "s", "u"
        )
    empty = stub_factory({"choices": []})
    with pytest.raises(ProviderError, match="no message content"):
        get_provider("openai-compatible", {**env, "DSC_OPENAI_BASE_URL": empty.url}).complete(
            "s", "u"
        )


def test_unreachable_server_is_a_provider_error():
    env = {"DSC_OPENAI_BASE_URL": "http://127.0.0.1:9", "DSC_OPENAI_MODEL": "m"}
    with pytest.raises(ProviderError, match="cannot reach"):
        get_provider("openai-compatible", env).complete("s", "u")
