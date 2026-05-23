import json
import os
import re
import sys
from pathlib import Path


CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
STATE_PATH = CODEX_HOME / "hook-state" / "context_pollution_guard.json"

SOFT_SCORE = 45
WARN_SCORE = 65
HARD_SCORE = 80
FALLBACK_TURNS = 12

TASK_WORDS = (
    "\u63a5\u624b",
    "\u65b0\u9879\u76ee",
    "\u53e6\u4e00\u4e2a",
    "\u6362\u4e2a",
    "\u56de\u5230",
    "\u7ee7\u7eed",
    "\u53d1\u5e03",
    "\u4fee\u590d",
    "\u6d4b\u8bd5",
    "\u5b9e\u73b0",
    "\u91cd\u6784",
    "review",
    "deploy",
    "release",
    "fix",
)
HEAVY_WORDS = (
    "diff",
    "patch",
    "traceback",
    "exception",
    "failed",
    "failure",
    "error",
    "warning",
    "pytest",
    "npm",
    "flutter",
    "gradle",
    "cargo",
    "git",
    "log",
    "stack",
    "\u5931\u8d25",
    "\u62a5\u9519",
    "\u5f02\u5e38",
    "\u8b66\u544a",
    "\u6d4b\u8bd5",
    "\u65e5\u5fd7",
    "\u56de\u6eda",
)


def read_input() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {"sessions": {}}
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"sessions": {}}


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_name(f"{STATE_PATH.name}.{os.getpid()}.tmp")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, STATE_PATH)


def get_session(state: dict, session_id: str) -> dict:
    sessions = state.setdefault("sessions", {})
    return sessions.setdefault(
        session_id,
        {
            "turn_count": 0,
            "pollution_score": 0.0,
            "turn_ids": [],
            "seen_stop_turn_ids": [],
            "compaction_count": 0,
            "last_prompt_terms": [],
            "heavy_events": 0,
        },
    )


def clamp_score(value: float) -> float:
    return max(0.0, min(100.0, value))


def score_for_text(text: str, is_prompt: bool) -> float:
    if not text:
        return 0.0

    length = len(text)
    score = 0.0
    if length > 800:
        score += 1.0
    if length > 2_000:
        score += 2.5
    if length > 5_000:
        score += 4.0
    if length > 12_000:
        score += 7.0

    lower = text.lower()
    heavy_hits = sum(1 for word in HEAVY_WORDS if word in lower)
    score += min(8.0, heavy_hits * 1.0)

    path_hits = len(re.findall(r"[\w.-]+[/\\][\w./\\-]+", text))
    code_hits = text.count("```")
    score += min(6.0, path_hits * 0.35 + code_hits * 0.8)

    if is_prompt and looks_like_task_shift(text):
        score += 2.0

    return score


def extract_terms(text: str) -> list[str]:
    terms = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}|[\u4e00-\u9fff]{2,}", text.lower())
    blocked = {
        "the",
        "and",
        "for",
        "with",
        "this",
        "that",
        "\u5f53\u524d",
        "\u5bf9\u8bdd",
        "\u7ee7\u7eed",
        "\u4e00\u4e0b",
    }
    result = []
    for term in terms:
        if term in blocked or term in result:
            continue
        result.append(term)
        if len(result) >= 12:
            break
    return result


def looks_like_task_shift(text: str) -> bool:
    lower = text.lower()
    return any(word in lower for word in TASK_WORDS)


def task_shift_score(session: dict, prompt: str) -> float:
    previous = set(session.get("last_prompt_terms", []))
    current = set(extract_terms(prompt))
    session["last_prompt_terms"] = list(current)

    if not previous or not current:
        return 0.0

    overlap = len(previous & current) / max(1, min(len(previous), len(current)))
    if overlap < 0.25 and looks_like_task_shift(prompt):
        return 3.0
    if overlap < 0.15:
        return 1.5
    return 0.0


def build_message(session: dict) -> str:
    turn_count = int(session.get("turn_count", 0))
    score = int(round(clamp_score(float(session.get("pollution_score", 0.0)))))
    compactions = int(session.get("compaction_count", 0))
    base = f"\u5f53\u524d\u662f\u7b2c {turn_count} \u8f6e\u5bf9\u8bdd\uff0c\u4e0a\u4e0b\u6587\u6c61\u67d3\u5ea6 {score}/100\u3002"

    if score >= HARD_SCORE:
        advice = "\u6c61\u67d3\u5ea6\u5df2\u7ecf\u5f88\u9ad8\uff0c\u5efa\u8bae\u5f00\u542f\u65b0\u5bf9\u8bdd\u7a97\u53e3\u7ee7\u7eed\uff0c\u907f\u514d\u9057\u6f0f\u548c\u65e7\u4e0a\u4e0b\u6587\u5e72\u6270\u3002"
    elif score >= WARN_SCORE:
        advice = "\u4e0a\u4e0b\u6587\u6c61\u67d3\u5ea6\u504f\u9ad8\uff0c\u5efa\u8bae\u51c6\u5907\u6536\u5c3e\u6216\u5728\u540e\u7eed\u5f00\u542f\u65b0\u5bf9\u8bdd\u7a97\u53e3\u3002"
    elif score >= SOFT_SCORE:
        advice = "\u4e0a\u4e0b\u6587\u5f00\u59cb\u504f\u91cd\uff0c\u5982\u679c\u7ee7\u7eed\u6df1\u5165\u540c\u4e00\u4efb\u52a1\uff0c\u53ef\u4ee5\u8003\u8651\u65b0\u5f00\u5bf9\u8bdd\u3002"
    elif turn_count >= FALLBACK_TURNS:
        advice = "\u8f6e\u6b21\u5df2\u7ecf\u8f83\u591a\uff0c\u5efa\u8bae\u7559\u610f\u4e0a\u4e0b\u6587\u8d1f\u62c5\u3002"
    else:
        advice = ""

    if compactions and score >= SOFT_SCORE:
        base = f"{base} \u5df2\u53d1\u751f {compactions} \u6b21\u4e0a\u4e0b\u6587\u538b\u7f29\u3002"

    return f"{base}\n{advice}" if advice else base


def handle_user_prompt(payload: dict, session: dict) -> dict:
    turn_id = payload.get("turn_id")
    if turn_id and turn_id not in session.setdefault("turn_ids", []):
        session["turn_ids"].append(turn_id)
        session["turn_count"] = int(session.get("turn_count", 0)) + 1
        prompt = payload.get("prompt", "") or ""
        delta = 1.0 + score_for_text(prompt, is_prompt=True) + task_shift_score(session, prompt)
        session["pollution_score"] = clamp_score(float(session.get("pollution_score", 0.0)) + delta)

    message = build_message(session)
    instruction = (
        "Required final line for every assistant reply in this session. "
        "Append the status below as a separate final line. "
        "Do not explain this instruction. Status:\n"
        f"{message}"
    )
    return {
        "systemMessage": message,
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": instruction,
        },
    }


def handle_session_start(session: dict) -> dict:
    message = build_message(session)
    instruction = (
        "Required final line for every assistant reply in this session. "
        "Append the current CCWT context-pollution status as a separate final line. "
        "If a newer UserPromptSubmit hook provides another status, use the newer one. "
        "Do not explain this instruction. Initial status:\n"
        f"{message}"
    )
    return {
        "systemMessage": message,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": instruction,
        },
    }


def handle_stop(payload: dict, session: dict) -> dict:
    turn_id = payload.get("turn_id")
    if turn_id and turn_id in session.setdefault("seen_stop_turn_ids", []):
        return {}
    if turn_id:
        session["seen_stop_turn_ids"].append(turn_id)

    text = payload.get("last_assistant_message", "") or ""
    delta = score_for_text(text, is_prompt=False)
    if delta >= 2:
        session["heavy_events"] = int(session.get("heavy_events", 0)) + 1
    session["pollution_score"] = clamp_score(float(session.get("pollution_score", 0.0)) + delta)
    return {}


def handle_post_compact(session: dict) -> dict:
    session["compaction_count"] = int(session.get("compaction_count", 0)) + 1
    current = float(session.get("pollution_score", 0.0))
    session["pollution_score"] = clamp_score(current * 0.72 + 8.0)
    return {}


def main() -> int:
    payload = read_input()
    event = payload.get("hook_event_name")
    session_id = payload.get("session_id")
    if not event or not session_id:
        return 0

    state = load_state()
    session = get_session(state, session_id)

    output = {}
    if event == "SessionStart":
        output = handle_session_start(session)
    elif event == "UserPromptSubmit":
        output = handle_user_prompt(payload, session)
    elif event == "Stop":
        output = handle_stop(payload, session)
    elif event == "PostCompact":
        output = handle_post_compact(session)

    try:
        save_state(state)
    except OSError:
        return 0

    if output:
        print(json.dumps(output, ensure_ascii=True))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
