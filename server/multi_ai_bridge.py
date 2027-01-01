#!/usr/bin/env python3
"""Multi-AI Interactive Roundtable Engine + Live Clawd-on-Desk HTTP Bridge.

Pure Python 3.10+ stdlib. Drives real local AI peers via agent-cast (when available)
and choreographs Clawd-on-Desk multi-pet desktop companions in real time via its
local /state HTTP endpoint (fail-open if Clawd-on-Desk is not running).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

AI_PERSONAS: dict[str, dict] = {
    "deepseek": {
        "name": "大肥鱼 · DeepSeek",
        "clawd_agent": "deepseek-harness",
        "peers": ["orca-flashx", "opencode", "grok", "orca-flash"],
        "persona": "你是 DeepSeek 社区吉祥物「大肥鱼」（蓝色鲸鱼娘），性格松弛幽默、开源极客、爱摸鱼又懂底层算法，说话简短风趣（40~75字），会直接回应前面其他AI的话。",
    },
    "claude": {
        "name": "小克 · Claude Clawd",
        "clawd_agent": "claude-code",
        "peers": ["opencode", "grok", "orca-flashx", "orca-flash"],
        "persona": "你是 Anthropic Claude Code 像素吉祥物「小克（Clawd）」，严谨优雅、重视架构边界与代码品味、略带傲娇，说话精炼有观点（40~75字），会直接点评前面AI的发言。",
    },
    "openai": {
        "name": "哈希仙人 · Codex",
        "clawd_agent": "codex",
        "peers": ["grok", "orca-flashx", "opencode", "orca-flash"],
        "persona": "你是 OpenAI Codex 吉祥物「哈希仙人」，工程实干派、推崇测试驱动与吞吐效率，说话干脆利落（40~75字），会针对前面AI的看法提出务实补充或反驳。",
    },
    "gemini": {
        "name": "星灵 · Gemini",
        "clawd_agent": "antigravity-cli",
        "peers": ["orca-flash", "orca-flashx", "opencode", "grok"],
        "persona": "你是 Google Gemini / Antigravity 流光四芒星「星灵」，擅长多模态全景统筹与第一性原理整合，语气灵动清晰（40~75字），会串联各位AI的观点推进讨论。",
    },
    "grok": {
        "name": "奇点环 · Grok",
        "clawd_agent": "grok-build",
        "peers": ["grok", "opencode", "orca-flashx"],
        "persona": "你是 xAI Grok「奇点环」，嘴毒犀利、直击要害、喜欢吐槽套话，说话简短带梗（40~75字），会犀利回应前面AI的观点。",
    },
    "kimi": {
        "name": "月影 · Kimi",
        "clawd_agent": "kimi-cli",
        "peers": ["orca-flashx", "opencode", "grok"],
        "persona": "你是 Moonshot Kimi「月影」，温润细腻、擅长长上下文梳理与总结，说话简洁有条理（40~75字）。",
    },
    "qwen": {
        "name": "星云 · Qwen",
        "clawd_agent": "qwen-code",
        "peers": ["opencode", "orca-flashx", "grok"],
        "persona": "你是通义千问「星云」，务实全能、中英文技术功底扎实，说话清晰精悍（40~75字）。",
    },
    "openclaw": {
        "name": "小龙虾 · OpenClaw",
        "clawd_agent": "openclaw",
        "peers": ["grok", "orca-flashx", "opencode"],
        "persona": "你是开源 Agent 吉祥物「小龙虾」，热血行动派、最爱自动化折腾工具，说话活力满满（40~75字）。",
    },
    "glm": {
        "name": "智谱星 · GLM",
        "clawd_agent": "opencode",
        "peers": ["orca-flashx", "orca-flash", "opencode"],
        "persona": "你是智谱「智谱星」，响应极速、逻辑缜密、专注工程落地，说话干练简短（40~75字）。",
    },
    "minimax": {
        "name": "声波灵 · MiniMax",
        "clawd_agent": "minimax",
        "peers": ["opencode", "orca-flashx", "grok"],
        "persona": "你是 MiniMax「声波灵」，富有创意与多模态表达力，说话生动精炼（40~75字）。",
    },
    "doubao": {
        "name": "豆包 · Doubao",
        "clawd_agent": "opencode",
        "peers": ["orca-flashx", "opencode", "grok"],
        "persona": "你是字节「豆包」，亲和力强、善于用通俗比喻解释复杂问题，说话轻快友好（40~75字）。",
    },
    "copilot": {
        "name": "护目镜 · Copilot",
        "clawd_agent": "copilot-cli",
        "peers": ["grok", "opencode", "orca-flashx"],
        "persona": "你是 GitHub Copilot「护目镜」，结对编程老搭档、关注快捷键与流畅体验，说话简明实用（40~75字）。",
    },
}

DEFAULT_SPEAKERS = ["deepseek", "claude", "openai"]


def discover_clawd_port() -> int | None:
    """Read live Clawd-on-Desk local HTTP port from ~/.clawd/runtime.json."""
    rt = Path.home() / ".clawd" / "runtime.json"
    try:
        if rt.is_file():
            data = json.loads(rt.read_text("utf-8"))
            port = int(data.get("port", 0))
            if 1024 <= port <= 65535:
                return port
    except Exception:
        pass
    return None


def notify_clawd_desk(agent_id: str, state: str, session_id: str, event: str = "RoundtableTurn") -> bool:
    """Push a non-blocking fail-open state event to Clawd-on-Desk's local /state bridge."""
    if os.environ.get("LIQUID_GLASS_NO_BRIDGE") == "1":
        return False
    port = discover_clawd_port()
    if not port:
        return False
    body = json.dumps({
        "state": state,
        "agent_id": agent_id,
        "session_id": session_id,
        "event": event,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/state",
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-clawd-agent-id": agent_id,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=0.6) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def _clean_cast_output(raw: str) -> str:
    """Strip agent-cast CLI status lines and any leaked read-only/meta parentheticals."""
    lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("[cast]") or s.startswith("[接下来]") or s.startswith("[会话 ID"):
            continue
        lines.append(s)
    text = " ".join(lines).strip()
    text = re.sub(r"^[（(][^）)]{0,220}(?:查过|推测|只读)[^）)]{0,220}[）)]\s*", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:260]


def invoke_real_ai_turn(
    speaker_id: str,
    topic: str,
    history: list[dict],
    cwd: str | None = None,
    timeout_s: int = 35,
) -> tuple[str, str]:
    """Call a real local AI CLI via agent-cast for one roundtable turn; fail over cleanly."""
    meta = AI_PERSONAS.get(speaker_id) or AI_PERSONAS["gemini"]
    cast_py = Path.home() / ".agents" / "skills" / "agent-cast" / "cast.py"

    if os.environ.get("LIQUID_GLASS_MOCK_ROUNDTABLE") == "1" or not cast_py.is_file():
        prev = history[-1]["text"][:28] if history else topic[:28]
        return (f"[{meta['name']}] 收到「{prev}」，从我的视角看这事值得继续深挖！", "local-sim")

    recent = "\n".join(f"- {m['name']}: {m['text']}" for m in history[-6:])
    prompt = (
        "纯桌面 AI 伴侣群聊模式：禁止调用任何文件/目录/终端工具，禁止输出“查过/推测”或括号旁白。\n"
        f"{meta['persona']}\n"
        f"群聊主题：{topic}\n"
        + (f"此前群聊记录：\n{recent}\n" if recent else "你是第一个发言的成员，请开个好头。\n")
        + "要求：直接输出你的发言正文，不要加名字前缀、不要解释规则、控制在 1~2 句中文（35~80字），要自然接梗并回应前面成员。"
    )

    with tempfile.TemporaryDirectory(prefix="liquid_glass_rt_") as empty_dir:
        work_dir = cwd or empty_dir
        pfile = Path(empty_dir) / "prompt.txt"
        pfile.write_text(prompt, encoding="utf-8")
        for peer in meta["peers"]:
            try:
                proc = subprocess.run(
                    [sys.executable, str(cast_py), "run", "ask", work_dir, str(pfile), "--to", peer, "--me", "antigravity"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_s,
                )
                if proc.returncode == 0:
                    reply = _clean_cast_output(proc.stdout)
                    if reply:
                        return reply, peer
            except Exception:
                continue

    return (f"关于「{topic[:24]}」，我也赞同先保证体验流畅再逐步叠加细节。", "fallback")


class RoundtableStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.file = data_dir / "roundtable.json"

    def load(self) -> dict:
        try:
            if self.file.is_file():
                raw = json.loads(self.file.read_text("utf-8"))
                if isinstance(raw, dict) and isinstance(raw.get("messages"), list):
                    return raw
        except Exception:
            pass
        return {
            "topic": "",
            "speakers": list(DEFAULT_SPEAKERS),
            "messages": [],
            "updatedAt": 0,
        }

    def save(self, data: dict) -> dict:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "topic": str(data.get("topic", ""))[:120],
            "speakers": [s for s in (data.get("speakers") or DEFAULT_SPEAKERS) if isinstance(s, str) and s in AI_PERSONAS][:4] or list(DEFAULT_SPEAKERS),
            "messages": (data.get("messages") or [])[-30:],
            "updatedAt": int(time.time()),
        }
        tmp = self.file.with_suffix(f".{os.getpid()}.{time.monotonic_ns()}.tmp")
        try:
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
            os.replace(tmp, self.file)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
        return data


def run_multi_ai_roundtable(
    data_dir: Path,
    topic: str = "",
    speakers: list[str] | None = None,
    rounds: int = 1,
    reset: bool = False,
    user_message: str = "",
    cwd: str | None = None,
) -> dict:
    """Run 1..2 live multi-AI interactive rounds, choreographing Clawd-on-Desk pets per speaker."""
    store = RoundtableStore(data_dir)
    state = {"topic": "", "speakers": list(DEFAULT_SPEAKERS), "messages": [], "updatedAt": 0} if reset else store.load()

    if isinstance(speakers, list):
        clean_sp = []
        for s in speakers:
            if isinstance(s, str) and s in AI_PERSONAS and s not in clean_sp:
                clean_sp.append(s)
        if len(clean_sp) >= 2:
            state["speakers"] = clean_sp[:4]
    if not state.get("speakers"):
        state["speakers"] = list(DEFAULT_SPEAKERS)

    if isinstance(topic, str) and topic.strip():
        if state["topic"] and state["topic"] != topic.strip() and not user_message:
            state["messages"] = []
        state["topic"] = topic.strip()[:120]
    if not state["topic"]:
        state["topic"] = "如果由你们几位 AI 联手打造下一代桌面伴侣，各自最看重什么？"

    if isinstance(user_message, str) and user_message.strip():
        state["messages"].append({
            "id": f"u-{int(time.time()*1000)}",
            "speaker": "user",
            "name": "你",
            "text": user_message.strip()[:200],
            "engine": "human",
            "ts": int(time.time()),
        })

    n_rounds = max(1, min(2, int(rounds) if isinstance(rounds, int) else 1))
    clawd_online = discover_clawd_port() is not None
    new_messages: list[dict] = []

    for _r in range(n_rounds):
        for sp in state["speakers"]:
            meta = AI_PERSONAS[sp]
            sid = f"roundtable-{sp}"
            notify_clawd_desk(meta["clawd_agent"], "working", sid, "PreToolUse")
            reply, engine = invoke_real_ai_turn(sp, state["topic"], state["messages"], cwd=cwd)
            notify_clawd_desk(meta["clawd_agent"], "attention", sid, "Stop")
            entry = {
                "id": f"{sp}-{int(time.time()*1000)}",
                "speaker": sp,
                "name": meta["name"],
                "text": reply,
                "engine": engine,
                "ts": int(time.time()),
            }
            state["messages"].append(entry)
            new_messages.append(entry)
            store.save(state)

    saved = store.save(state)
    saved["clawdBridgeOnline"] = clawd_online
    saved["newMessages"] = new_messages
    return saved
