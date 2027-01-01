#!/usr/bin/env python3
"""Fail-open Antigravity lifecycle hook syncing agent state to Liquid Glass AI mascots."""
import json
import os
import sys
from pathlib import Path


def _resolve_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA", "").strip()
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".gemini" / "antigravity" / "plugin_data" / "liquid-glass"


def _extract_tool_name(payload: dict) -> str:
    tc = payload.get("toolCall")
    if isinstance(tc, dict):
        name = tc.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()[:28]
    return "tool"


def _sync_event(payload: dict) -> None:
    event = payload.get("hookEventName")
    if not isinstance(event, str):
        return

    server_dir = Path(__file__).resolve().parents[1] / "server"
    if str(server_dir) not in sys.path:
        sys.path.insert(0, str(server_dir))

    from liquid_glass_mcp import (
        PetStore,
        _append_or_swap_mascot,
        detect_mascot_from_model,
    )

    store = PetStore(_resolve_data_dir())
    patch: dict = {}

    if event == "SessionStart":
        patch["agentActivity"] = "idle"
        patch["agentMessage"] = "新对话已开启 ✨"
    elif event == "PreInvocation":
        patch["agentActivity"] = "thinking"
        patch["agentMessage"] = "正在思考中..."
        model_name = payload.get("modelName")
        if isinstance(model_name, str) and model_name.strip():
            clean_model = model_name.strip()[:64]
            patch["activeModel"] = clean_model
            cur = store.load()
            if cur["autoMatchModel"] and clean_model.lower() != "auto":
                matched = detect_mascot_from_model(clean_model)
                next_roster = _append_or_swap_mascot(cur["roster"], matched)
                if next_roster != cur["roster"]:
                    patch["roster"] = next_roster
    elif event == "PreToolUse":
        tool_name = _extract_tool_name(payload)
        patch["agentActivity"] = "coding"
        patch["agentMessage"] = f"执行 {tool_name}..."
    elif event == "PostToolUse":
        tool_name = _extract_tool_name(payload)
        patch["agentActivity"] = "coding"
        patch["agentMessage"] = f"完成 {tool_name}"
    elif event == "Stop":
        patch["agentActivity"] = "celebrating"
        patch["agentMessage"] = "本轮任务完成 🎉"
    else:
        return

    store.save(patch)


def main() -> None:
    try:
        raw = sys.stdin.buffer.read()
        if raw:
            payload = json.loads(raw.decode("utf-8", errors="replace"))
            if isinstance(payload, dict):
                _sync_event(payload)
    except Exception:
        pass
    finally:
        try:
            sys.stdout.write("{}\n")
            sys.stdout.flush()
        except Exception:
            pass


if __name__ == "__main__":
    main()
