"""Writes tests/fixtures/long_session.jsonl, a hand-written synthetic coding session.

Every turn below is invented. The shape mimics a Claude Code transcript: bookkeeping lines,
messages with text and tool_use blocks, and tool_result replies, plus a few deliberately
broken lines. Fake credentials are assembled from pieces so no token-shaped literal exists.
Usage: python make_long_session.py OUTPUT.jsonl (the test suite does this into a temp dir, so the
fake token is never stored in the repo).
"""

import json
import sys
from pathlib import Path

CWD = "/Users/dev/code/notes-api"
FAKE_TOKEN = "gh" + "p_" + "Qw3rTy" * 6
OUT = Path(sys.argv[1])

lines: list[str] = []
counter = {"n": 0}


def emit(obj: dict) -> None:
    counter["n"] += 1
    obj.setdefault("uuid", f"evt-{counter['n']:04d}")
    obj.setdefault("sessionId", "synthetic-session-1")
    obj.setdefault("cwd", CWD)
    obj.setdefault("timestamp", f"2025-04-02T09:{counter['n'] // 60:02d}:{counter['n'] % 60:02d}Z")
    lines.append(json.dumps(obj))


def user(text: str) -> None:
    emit({"type": "user", "message": {"role": "user", "content": text}})


def step(text: str, tool: str, args: dict, output: str, error: bool = False) -> None:
    use_id = f"toolu_{counter['n'] + 1:04d}"
    blocks = [{"type": "text", "text": text}] if text else []
    blocks.append({"type": "tool_use", "id": use_id, "name": tool, "input": args})
    emit({"type": "assistant", "message": {"role": "assistant", "content": blocks}})
    result = {"type": "tool_result", "tool_use_id": use_id, "content": output}
    if error:
        result["is_error"] = True
    emit({"type": "user", "message": {"role": "user", "content": [result]}})


def say(text: str) -> None:
    emit(
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
        }
    )


def bash(text: str, command: str, output: str = "", error: bool = False) -> None:
    step(text, "Bash", {"command": command}, output, error)


def read(path: str, output: str = "(file contents)") -> None:
    step("", "Read", {"file_path": f"{CWD}/{path}"}, output)


def grep(pattern: str, output: str) -> None:
    step("", "Grep", {"pattern": pattern, "path": CWD}, output)


def edit(
    path: str, old: str, new: str, output: str = "The file has been updated.", error=False
) -> None:
    step(
        "",
        "Edit",
        {"file_path": f"{CWD}/{path}", "old_string": old, "new_string": new},
        output,
        error,
    )


def write(path: str, content: str) -> None:
    step(
        "",
        "Write",
        {"file_path": f"{CWD}/{path}", "content": content},
        f"File created at {CWD}/{path}",
    )


emit({"type": "summary", "summary": "Rate limit the login endpoint", "leafUuid": "x"})
emit({"type": "file-history-snapshot", "messageId": "m1", "snapshot": {"trackedFileBackups": {}}})
emit({"type": "system", "subtype": "init", "content": "session started"})

# ---- Phase 1: first attempt with a third-party limiter -------------------------------------
user(
    "Can you add rate limiting to the login endpoint? Five attempts per minute per IP, then return 429."
)
emit(
    {
        "type": "user",
        "isMeta": True,
        "message": {"role": "user", "content": "<system-reminder>Be careful</system-reminder>"},
    }
)
say("I will start by looking at how the app is laid out.")
bash("", "ls", "app.py\nauth\nconfig.py\nnotes\npyproject.toml\ntests\nuv.lock")
bash("", "git status --short", "")
bash(
    "",
    "git log --oneline -5",
    "a1b2c3d add notes blueprint\n9f8e7d6 add auth blueprint\n5c4b3a2 initial commit",
)
read(
    "app.py",
    "from flask import Flask\nfrom auth.routes import auth_bp\nfrom notes.routes import notes_bp\n\ndef create_app(): ...",
)
read("auth/__init__.py", "")
read(
    "auth/routes.py",
    "@auth_bp.post('/login')\ndef login():\n    data = request.get_json()\n    user = check_password(data['email'], data['password'])\n    ...",
)
read("auth/models.py", "class User: ...")
read(
    "config.py",
    "class Config:\n    SECRET_KEY = os.environ['SECRET_KEY']\n    DATABASE_URL = os.environ['DATABASE_URL']",
)
read("tests/conftest.py", "@pytest.fixture\ndef client(app): ...")
read(
    "tests/test_auth.py",
    "def test_login_ok(client): ...\ndef test_login_wrong_password(client): ...",
)
read("pyproject.toml", "[project]\nname = 'notes-api'\ndependencies = ['flask>=3']")
grep("limit", "No matches found")
grep("request.remote_addr", "No matches found")
grep("def check_password", "auth/models.py:41:def check_password(email, password):")
read("notes/routes.py", "@notes_bp.get('/notes')\ndef list_notes(): ...")
read("notes/__init__.py", "")
bash("", "ls tests", "conftest.py\ntest_auth.py\ntest_notes.py")
bash("", "cat uv.lock | head -20", "version = 1\nrequires-python = '>=3.12'")
say("There is no limiter yet. I will try flask-limiter since it is the usual choice.")
bash(
    "Installing the extension.",
    "pip install flask-limiter",
    "error: externally-managed-environment\n\nThis environment is externally managed",
    error=True,
)
bash(
    "The project uses uv, so I will add it through uv.",
    "uv add flask-limiter",
    "Resolved 14 packages in 210ms\nInstalled flask-limiter==3.8.0",
)
bash("", "uv pip list", "flask 3.0.3\nflask-limiter 3.8.0\npytest 8.3.1")
read("auth/routes.py", "@auth_bp.post('/login')\ndef login(): ...")
edit(
    "auth/routes.py",
    "@auth_bp.post('/login')\ndef log_in():",
    "@auth_bp.post('/login')\n@limiter.limit('5 per minute')\ndef login():",
    "String to replace not found in file.",
    error=True,
)
read("auth/routes.py", "@auth_bp.post('/login')\ndef login():\n    data = request.get_json()")
edit(
    "auth/routes.py",
    "@auth_bp.post('/login')\ndef login():",
    "@auth_bp.post('/login')\n@limiter.limit('5 per minute')\ndef login():",
)
edit(
    "auth/routes.py",
    "from flask import Blueprint, request",
    "from flask import Blueprint, request\nfrom extensions import limiter",
)
write(
    "extensions.py",
    "from flask_limiter import Limiter\nfrom flask_limiter.util import get_remote_address\n\nlimiter = Limiter(key_func=get_remote_address)\n",
)
edit(
    "app.py",
    "def create_app():\n    app = Flask(__name__)",
    "def create_app():\n    app = Flask(__name__)\n    limiter.init_app(app)",
)
edit("app.py", "from flask import Flask", "from flask import Flask\nfrom extensions import limiter")
write(
    "tests/test_rate_limit.py",
    "def test_sixth_login_is_rejected(client):\n    for _ in range(5):\n        client.post('/login', json={'email': 'a@b.c', 'password': 'x'})\n    assert client.post('/login', json={'email': 'a@b.c', 'password': 'x'}).status_code == 429\n",
)
bash("Now run the tests.", "pytest -q", "Exit code 127\nzsh: command not found: pytest", error=True)
bash("", "python -m pytest -q", "Exit code 1\n/usr/bin/python: No module named pytest", error=True)
bash(
    "",
    "uv run pytest -q",
    "F..F\n=== FAILURES ===\ntest_rate_limit.py::test_sixth_login_is_rejected\nAssertionError: assert 401 == 429\n2 failed, 5 passed",
    error=True,
)
read("tests/test_rate_limit.py", "(contents)")
grep("RATELIMIT", "No matches found")
bash("", 'uv run python -c "import flask_limiter; print(flask_limiter.__version__)"', "3.8.0")
bash(
    "",
    "uv run pytest tests/test_rate_limit.py -x -q",
    "F\nAssertionError: assert 401 == 429\n1 failed",
    error=True,
)
say(
    "The limiter is not hooked into the app config for tests. I will wait for your call before continuing down this path."
)

# ---- Phase 2: the user redirects ------------------------------------------------------------
user(
    "No, don't add flask-limiter. I want this dependency-free, so write a small in-memory limiter in auth/limiter.py instead."
)
bash(
    "Understood, removing the extension first.",
    "uv remove flask-limiter",
    "Resolved 9 packages in 120ms\nUninstalled flask-limiter==3.8.0",
)
bash("", "git checkout -- app.py auth/routes.py", "")
bash("", "rm extensions.py", "")
bash("", "git status --short", " M pyproject.toml\n M uv.lock\n?? tests/test_rate_limit.py")
write(
    "auth/limiter.py",
    "import time\nfrom collections import defaultdict, deque\n\nclass SlidingWindowLimiter:\n    def __init__(self, limit, window=60.0):\n        self.limit, self.window = limit, window\n        self.hits = defaultdict(deque)\n\n    def allow(self, key, now=None):\n        now = time.monotonic() if now is None else now\n        q = self.hits[key]\n        while q and now - q[0] >= self.window:\n            q.popleft()\n        if len(q) >= self.limit:\n            return False\n        q.append(now)\n        return True\n",
)
write(
    "tests/test_limiter.py",
    "from auth.limiter import SlidingWindowLimiter\n\ndef test_blocks_after_limit():\n    l = SlidingWindowLimiter(5)\n    assert all(l.allow('ip', now=i) for i in range(5))\n    assert not l.allow('ip', now=5)\n\ndef test_window_slides():\n    l = SlidingWindowLimiter(1, window=10)\n    assert l.allow('ip', now=0)\n    assert l.allow('ip', now=10)\n",
)
bash("", "uv run pytest tests/test_limiter.py -q", "..\n2 passed")
read("auth/routes.py", "@auth_bp.post('/login')\ndef login():\n    data = request.get_json()")
edit(
    "auth/routes.py",
    "def login():\n    data = request.get_json()",
    "def login():\n    if not _limiter.allow(request.remote_addr):\n        return jsonify(error='too many attempts'), 429\n    data = request.get_json()",
)
edit(
    "auth/routes.py",
    "from flask import Blueprint, request",
    "from flask import Blueprint, jsonify, request\nfrom auth.limiter import SlidingWindowLimiter\n\n_limiter = SlidingWindowLimiter(5)",
)
bash(
    "",
    "uv run pytest -q",
    "FF.....\n=== FAILURES ===\ntest_rate_limit.py::test_sixth_login_is_rejected\nAssertionError: assert 401 == 429\n1 failed, 7 passed",
    error=True,
)
read("tests/test_rate_limit.py", "(contents)")
edit(
    "tests/test_rate_limit.py",
    "def test_sixth_login_is_rejected(client):",
    "def test_sixth_login_is_rejected(client, monkeypatch):\n    monkeypatch.setattr('auth.routes._limiter', SlidingWindowLimiter(5))",
    "",
)
edit(
    "tests/test_rate_limit.py",
    "def test_sixth_login_is_rejected(client):",
    "from auth.limiter import SlidingWindowLimiter\n\n\ndef test_sixth_login_is_rejected(client, monkeypatch):\n    monkeypatch.setattr('auth.routes._limiter', SlidingWindowLimiter(5))",
)
bash("", "uv run pytest -q", "........\n8 passed")
bash(
    "",
    "uv run ruff check .",
    "auth/routes.py:3:1: F401 `os` imported but unused\nFound 1 error.",
    error=True,
)
edit("auth/routes.py", "import os\n", "")
bash("", "uv run ruff check .", "All checks passed!")
bash("", "uv run ruff format --check .", "2 files would be reformatted", error=True)
bash("", "uv run ruff format .", "2 files reformatted")
bash("", "uv run ruff format --check .", "11 files already formatted")
bash("", "uv run pytest -q", "........\n8 passed")
say("The limiter works and the suite is green.")

# ---- Phase 3: configuration ----------------------------------------------------------------
user("Also make the limit configurable through the RATE_LIMIT_PER_MINUTE env var, default 5.")
read("config.py", "class Config:\n    SECRET_KEY = os.environ['SECRET_KEY']")
edit(
    "config.py",
    "class Config:",
    "class Config:\n    RATE_LIMIT_PER_MINUTE = int(os.environ.get('RATE_LIMIT_PER_MINUTE', '5'))",
)
read("app.py", "def create_app(): ...")
edit(
    "auth/routes.py",
    "_limiter = SlidingWindowLimiter(5)",
    "_limiter = SlidingWindowLimiter(int(os.environ.get('RATE_LIMIT_PER_MINUTE', '5')))",
)
bash(
    "",
    "uv run pytest -q",
    "FFFFFFF.\nNameError: name 'os' is not defined\n7 failed, 1 passed",
    error=True,
)
edit(
    "auth/routes.py",
    "from flask import Blueprint, jsonify, request",
    "import os\n\nfrom flask import Blueprint, jsonify, request",
)
bash("", "uv run pytest -q", "........\n8 passed")
bash(
    "Check it by hand against a dev server.",
    f'curl -s -H "Authorization: Bearer {FAKE_TOKEN}" -X POST http://localhost:5000/login -d \'{{"email": "dev@example.org"}}\'',
    '{"error": "too many attempts"}',
)
bash("", "RATE_LIMIT_PER_MINUTE=2 uv run pytest tests/test_rate_limit.py -q", "1 passed")
bash("", "export DATABASE_PASSWORD=" + "hunter2hunter2" + " && echo ok", "ok")
grep("RATE_LIMIT_PER_MINUTE", "config.py:3\nauth/routes.py:6")
read("README.md", "# notes-api\n\n## Running\n")
edit(
    "README.md",
    "## Running",
    "## Configuration\n\nRATE_LIMIT_PER_MINUTE sets the login attempts allowed per minute per IP (default 5).\n\n## Running",
)
bash("", "uv run ruff check .", "All checks passed!")
bash("", "uv run ruff format --check .", "11 files already formatted")
bash("", "uv run pytest -q", "........\n8 passed")

# ---- Phase 3b: Retry-After header ----------------------------------------------------------
user(
    "One more thing: the 429 response should carry a Retry-After header so clients know when to come back."
)
read("auth/limiter.py", "class SlidingWindowLimiter: ...")
read("auth/routes.py", "def login():\n    if not _limiter.allow(request.remote_addr): ...")
grep("Retry-After", "No matches found")
grep("def allow", "auth/limiter.py:9:    def allow(self, key, now=None):")
grep("_limiter.allow", "auth/routes.py:12:    if not _limiter.allow(request.remote_addr):")
read("tests/test_limiter.py", "def test_blocks_after_limit(): ...")
read("tests/test_rate_limit.py", "def test_sixth_login_is_rejected(client, monkeypatch): ...")
say("The limiter needs to report how long until the oldest hit expires.")
edit(
    "auth/limiter.py",
    "    def allow(self, key, now=None):",
    "    def retry_after(self, key, now=None):\n        now = time.monotonic() if now is None else now\n        q = self.hits[key]\n        return max(0, int(self.window - (now - q[0])) + 1) if q else 0\n\n    def allow(self, key, now=None):",
)
bash("", "uv run pytest tests/test_limiter.py -q", "..\n2 passed")
edit(
    "auth/routes.py",
    "        return jsonify(error='too many attempts'), 429",
    "        response = jsonify(error='too many attempts')\n        response.headers['Retry-After'] = str(_limiter.retry_after(request.remote_addr))\n        return response, 429",
    "Found 2 matches of the string to replace, but expected 1. Provide more context.",
    error=True,
)
read(
    "auth/routes.py",
    "    if not _limiter.allow(request.remote_addr):\n        return jsonify(error='too many attempts'), 429\n    data = request.get_json()\n    ...\n    return jsonify(error='bad credentials'), 401",
)
edit(
    "auth/routes.py",
    "    if not _limiter.allow(request.remote_addr):\n        return jsonify(error='too many attempts'), 429",
    "    if not _limiter.allow(request.remote_addr):\n        response = jsonify(error='too many attempts')\n        response.headers['Retry-After'] = str(_limiter.retry_after(request.remote_addr))\n        return response, 429",
)
edit(
    "tests/test_rate_limit.py",
    "    assert client.post('/login', json={'email': 'a@b.c', 'password': 'x'}).status_code == 429",
    "    blocked = client.post('/login', json={'email': 'a@b.c', 'password': 'x'})\n    assert blocked.status_code == 429\n    assert int(blocked.headers['Retry-After']) >= 1",
)
bash("", "uv run pytest -q", "........\n8 passed")
bash(
    "",
    "uv run ruff check .",
    "tests/test_rate_limit.py:9:101: E501 Line too long (104 > 100)\nFound 1 error.",
    error=True,
)
edit(
    "tests/test_rate_limit.py",
    "    blocked = client.post('/login', json={'email': 'a@b.c', 'password': 'x'})",
    "    payload = {'email': 'a@b.c', 'password': 'x'}\n    blocked = client.post('/login', json=payload)",
)
bash("", "uv run ruff check .", "All checks passed!")
bash("", "uv run ruff format --check .", "11 files already formatted")
bash("", "uv run pytest -q", "........\n8 passed")
grep("429", "auth/routes.py:14\ntests/test_rate_limit.py:8")
read("README.md", "# notes-api\n\n## Configuration\n\nRATE_LIMIT_PER_MINUTE sets ...")
edit(
    "README.md", "(default 5).", "(default 5). Blocked clients get a 429 with a Retry-After header."
)
bash("", "git diff --stat", " 6 files changed, 61 insertions(+), 3 deletions(-)")
bash("", "uv run pytest -q", "........\n8 passed")

# ---- Phase 4: wrap up -----------------------------------------------------------------------
user("thanks, looks good")
user("commit it")
bash("", "git add -A", "")
bash(
    "",
    'git commit -m "feat(auth): rate limit login with an in-memory limiter"',
    "[main 7d6c5b4] feat(auth): rate limit login with an in-memory limiter\n 6 files changed",
)
bash("", "git log --oneline -1", "7d6c5b4 feat(auth): rate limit login with an in-memory limiter")
say("Committed.")

lines.insert(5, "this is not valid json")
lines.insert(
    9,
    json.dumps(
        {
            "type": "assistant",
            "isSidechain": True,
            "message": {"role": "assistant", "content": "agent chatter"},
        }
    ),
)
OUT.write_text("\n".join(lines) + "\n")
print(f"wrote {len(lines)} lines to {OUT}")
