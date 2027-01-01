#!/usr/bin/env python3
"""Zero-dependency MCP App server for 12 AI Official Mascots × Liquid Glass Studio."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

APP_URI = "ui://liquid-glass/studio.html"
APP_TITLE = "AI 官方液态桌宠 · Liquid Glass"
UI_META = {
    "ui": {"prefersBorder": False},
    "com.google.antigravity/ui": {"scrollable": False},
}
AI_MASCOT_LABELS = {
    "deepseek": "大肥鱼",
    "claude": "小克",
    "gemini": "星灵",
    "openai": "螺旋花",
    "grok": "奇点环",
    "kimi": "月影",
    "qwen": "星云",
    "openclaw": "小龙虾",
    "glm": "智谱星",
    "minimax": "声波灵",
    "doubao": "豆包",
    "copilot": "护目镜",
}
AI_MASCOT_SET = set(AI_MASCOT_LABELS)
ACTIVITY_SET = {"idle", "thinking", "coding", "celebrating", "resting"}
DOCK_EDGE_SET = {"bottom", "top", "window-top"}
OVERLAY_ACTION_SET = {"ball", "feed", "pet", "gather", "dodge"}
OVERLAY_CMD_SET = {""} | OVERLAY_ACTION_SET

DEFAULT_ROSTER = [
    {"id": "p1", "species": "deepseek", "name": "大肥鱼"},
    {"id": "p2", "species": "claude", "name": "小克"},
    {"id": "p3", "species": "gemini", "name": "星灵"},
]
DEFAULT_STATE = {
    "roster": [dict(p) for p in DEFAULT_ROSTER],
    "cursorChase": False,
    "autoMatchModel": True,
    "agentActivity": "idle",
    "agentMessage": "",
    "activeModel": "",
    "overlayEnabled": False,
    "dockEdge": "bottom",
    "overlayCmd": "",
    "cmdSeq": 0,
    "energy": 88,
    "affection": 92,
    "xp": 40,
    "level": 1,
    "refraction": 26,
    "blur": 14,
    "dispersion": 8,
    "speed": 100,
    "treats": 12,
}
NUMERIC_BOUNDS = (
    ("cmdSeq", 0, 99999999),
    ("energy", 0, 100),
    ("affection", 0, 100),
    ("xp", 0, 999999),
    ("refraction", 0, 60),
    ("blur", 0, 32),
    ("dispersion", 0, 24),
    ("speed", 0, 250),
    ("treats", 0, 99999),
)

_MODEL_MATCHERS = (
    (re.compile(r"openclaw"), "openclaw"),
    (re.compile(r"deepseek|\bdsh\b|deep-seek|\br1\b|deepseek-v3"), "deepseek"),
    (re.compile(r"claude|opus|sonnet|haiku|anthropic|clawd"), "claude"),
    (re.compile(r"gpt|codex|openai|\bo1\b|\bo3\b|\bo4\b"), "openai"),
    (re.compile(r"grok|xai"), "grok"),
    (re.compile(r"kimi|moonshot"), "kimi"),
    (re.compile(r"qwen|tongyi|qwq"), "qwen"),
    (re.compile(r"\bglm[-_\d]*\b|zhipu|chatglm"), "glm"),
    (re.compile(r"minimax|\babab\b"), "minimax"),
    (re.compile(r"doubao|\bseed\b|bytedance"), "doubao"),
    (re.compile(r"copilot|github"), "copilot"),
    (re.compile(r"gemini|neon|carbon|hydrogen|helium|antigravity|orchestrator|gemma|flash|\bpro\b"), "gemini"),
    (re.compile(r"claw"), "openclaw"),
)


def detect_mascot_from_model(model_name: str) -> str:
    if not isinstance(model_name, str):
        return "gemini"
    norm = model_name.strip().lower()
    if not norm:
        return "gemini"
    for pat, mascot_id in _MODEL_MATCHERS:
        if pat.search(norm):
            return mascot_id
    return "gemini"


def clamp(val, lo, hi, fallback):
    if isinstance(val, bool):
        return fallback
    try:
        v = int(round(float(val)))
        return lo if v < lo else (hi if v > hi else v)
    except (TypeError, ValueError, OverflowError):
        return fallback


def _pick_bool(patch: dict, src: dict, key: str, default: bool) -> bool:
    base_val = src[key] if isinstance(src.get(key), bool) else default
    raw_val = patch.get(key)
    return raw_val if isinstance(raw_val, bool) else base_val


def _pick_enum(patch: dict, src: dict, key: str, allowed: set[str], default: str) -> str:
    base_val = src[key] if isinstance(src.get(key), str) and src[key] in allowed else default
    raw_val = patch.get(key)
    return raw_val if isinstance(raw_val, str) and raw_val in allowed else base_val


def _pick_str(patch: dict, src: dict, key: str, max_len: int) -> str:
    base_val = src[key].strip()[:max_len] if isinstance(src.get(key), str) else ""
    raw_val = patch.get(key)
    return raw_val.strip()[:max_len] if isinstance(raw_val, str) else base_val


def _sanitize_roster(items) -> list[dict]:
    if not isinstance(items, list):
        return [dict(DEFAULT_ROSTER[0])]
    out: list[dict] = []
    seen_ids: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        sp = item.get("species")
        if not (isinstance(sp, str) and sp in AI_MASCOT_SET):
            continue
        raw_id = item.get("id")
        pid = raw_id.strip() if isinstance(raw_id, str) and 1 <= len(raw_id.strip()) <= 24 else ""
        if not pid or pid in seen_ids:
            n = len(out) + 1
            while f"p{n}" in seen_ids:
                n += 1
            pid = f"p{n}"
        seen_ids.add(pid)
        raw_name = item.get("name")
        pname = raw_name.strip() if isinstance(raw_name, str) and 1 <= len(raw_name.strip()) <= 24 else AI_MASCOT_LABELS[sp]
        out.append({"id": pid, "species": sp, "name": pname})
        if len(out) == 4:
            break
    return out if out else [dict(DEFAULT_ROSTER[0])]


def sanitize_state(raw: dict, base: dict | None = None) -> dict:
    src = base if isinstance(base, dict) else DEFAULT_STATE
    patch = raw if isinstance(raw, dict) else {}

    base_roster = _sanitize_roster(src["roster"]) if isinstance(src.get("roster"), list) else [dict(p) for p in DEFAULT_ROSTER]
    roster = _sanitize_roster(patch["roster"]) if isinstance(patch.get("roster"), list) else base_roster

    cur = {
        "roster": roster,
        "cursorChase": _pick_bool(patch, src, "cursorChase", False),
        "autoMatchModel": _pick_bool(patch, src, "autoMatchModel", True),
        "agentActivity": _pick_enum(patch, src, "agentActivity", ACTIVITY_SET, "idle"),
        "agentMessage": _pick_str(patch, src, "agentMessage", 80),
        "activeModel": _pick_str(patch, src, "activeModel", 64),
        "overlayEnabled": _pick_bool(patch, src, "overlayEnabled", False),
        "dockEdge": _pick_enum(patch, src, "dockEdge", DOCK_EDGE_SET, "bottom"),
        "overlayCmd": _pick_enum(patch, src, "overlayCmd", OVERLAY_CMD_SET, ""),
    }
    for key, lo, hi in NUMERIC_BOUNDS:
        bval = clamp(src.get(key), lo, hi, DEFAULT_STATE[key])
        cur[key] = clamp(patch.get(key, bval), lo, hi, bval)
    cur["level"] = max(1, 1 + cur["xp"] // 50)
    return cur


class PetStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.file = data_dir / "pet_state.json"

    def load(self) -> dict:
        try:
            if self.file.is_file():
                return sanitize_state(json.loads(self.file.read_text("utf-8")))
        except Exception:
            pass
        return sanitize_state({})

    def save(self, patch: dict) -> dict:
        cur = sanitize_state(patch, self.load())
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(f".{os.getpid()}.{time.monotonic_ns()}.tmp")
        try:
            tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=2), "utf-8")
            os.replace(tmp, self.file)
        finally:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
        return cur


def _append_or_swap_mascot(roster: list[dict], species: str) -> list[dict]:
    if species not in AI_MASCOT_SET:
        return roster
    if any(p["species"] == species for p in roster):
        return roster
    out = [dict(p) for p in roster]
    if len(out) < 4:
        used = {p["id"] for p in out}
        n = len(out) + 1
        while f"p{n}" in used:
            n += 1
        out.append({"id": f"p{n}", "species": species, "name": AI_MASCOT_LABELS[species]})
        return out
    last_id = out[-1]["id"]
    out[-1] = {"id": last_id, "species": species, "name": AI_MASCOT_LABELS[species]}
    return out


def apply_action(state: dict, args: dict) -> dict:
    s = sanitize_state(state)
    if not isinstance(args, dict):
        return s

    rem_id = args.get("removeId")
    if isinstance(rem_id, str) and rem_id.strip() and len(s["roster"]) > 1:
        filtered = [p for p in s["roster"] if p["id"] != rem_id.strip()]
        s["roster"] = filtered if filtered else [s["roster"][0]]

    add_sp = args.get("addSpecies")
    if isinstance(add_sp, str) and add_sp in AI_MASCOT_SET and len(s["roster"]) < 4:
        used = {p["id"] for p in s["roster"]}
        n = len(s["roster"]) + 1
        while f"p{n}" in used:
            n += 1
        s["roster"].append({"id": f"p{n}", "species": add_sp, "name": AI_MASCOT_LABELS[add_sp]})

    if isinstance(args.get("cursorChase"), bool):
        s["cursorChase"] = args["cursorChase"]
    if isinstance(args.get("autoMatchModel"), bool):
        s["autoMatchModel"] = args["autoMatchModel"]
    if isinstance(args.get("overlayEnabled"), bool):
        s["overlayEnabled"] = args["overlayEnabled"]
    de = args.get("dockEdge")
    if isinstance(de, str) and de in DOCK_EDGE_SET:
        s["dockEdge"] = de
    aa = args.get("agentActivity")
    if isinstance(aa, str) and aa in ACTIVITY_SET:
        s["agentActivity"] = aa
    am = args.get("agentMessage")
    if isinstance(am, str):
        s["agentMessage"] = am.strip()[:80]
    mdl = args.get("activeModel")
    if isinstance(mdl, str):
        s["activeModel"] = mdl.strip()[:64]
        if s["autoMatchModel"] and s["activeModel"].lower() not in ("", "auto"):
            s["roster"] = _append_or_swap_mascot(s["roster"], detect_mascot_from_model(s["activeModel"]))

    act = args.get("action", "open")
    if act == "feed":
        s["energy"] = min(100, s["energy"] + 16)
        s["affection"] = min(100, s["affection"] + 8)
        s["xp"] += 15
        s["treats"] += 1
    elif act == "pet":
        s["affection"] = min(100, s["affection"] + 12)
        s["xp"] += 10
    elif act == "ball":
        s["energy"] = max(10, s["energy"] - 6)
        s["affection"] = min(100, s["affection"] + 15)
        s["xp"] += 20
    return sanitize_state(s)


def _is_pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return code.value == STILL_ACTIVE
            return False
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_pid(pid_file: Path) -> int:
    try:
        return int(pid_file.read_text("utf-8").strip())
    except Exception:
        return 0


def _write_pid(pid_file: Path, pid: int) -> None:
    pid_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = pid_file.with_suffix(f".{os.getpid()}.{time.monotonic_ns()}.tmp")
    try:
        tmp.write_text(f"{pid}\n", "utf-8")
        os.replace(tmp, pid_file)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass


def _remove_pid(pid_file: Path) -> None:
    try:
        if pid_file.exists():
            pid_file.unlink()
    except OSError:
        pass


def _gui_python_executable() -> str:
    if os.name == "nt":
        candidate = Path(sys.executable).resolve().parent / "pythonw.exe"
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def toggle_overlay(store: PetStore, args: dict, no_spawn: bool = False) -> tuple[dict, str]:
    targs = args if isinstance(args, dict) else {}
    prev_state = store.load()
    raw_enabled = targs.get("enabled")
    enabled = raw_enabled if isinstance(raw_enabled, bool) else True

    patch: dict = {"overlayEnabled": enabled}
    dock = targs.get("dockEdge")
    if isinstance(dock, str) and dock in DOCK_EDGE_SET:
        patch["dockEdge"] = dock

    action = targs.get("action")
    has_action = isinstance(action, str) and action in OVERLAY_ACTION_SET
    if has_action:
        patch["overlayCmd"] = action
        patch["cmdSeq"] = (prev_state["cmdSeq"] + 1) % 100000000 or 1
        if action in ("feed", "pet", "ball"):
            bumped = apply_action(prev_state, {"action": action})
            for k in ("energy", "affection", "xp", "treats"):
                patch[k] = bumped[k]
    elif not enabled or not prev_state.get("overlayEnabled", False):
        patch["overlayCmd"] = ""

    st = store.save(patch)
    pid_file = store.data_dir / "overlay.pid"
    effective_no_spawn = bool(no_spawn or os.environ.get("LIQUID_GLASS_NO_SPAWN") == "1")

    if not enabled:
        existing_pid = _read_pid(pid_file)
        if existing_pid <= 0 or not _is_pid_running(existing_pid):
            _remove_pid(pid_file)
        status = "全屏 AI 桌宠已请求关闭"
        return st, status

    if effective_no_spawn:
        status = f"全屏 AI 桌宠状态已更新（headless 模式未拉起窗口） · 停靠 {st['dockEdge']}"
        return st, status

    existing_pid = _read_pid(pid_file)
    if existing_pid > 0 and _is_pid_running(existing_pid) and prev_state.get("overlayEnabled", False):
        status = f"全屏 AI 桌宠运行中（PID {existing_pid}） · 停靠 {st['dockEdge']}"
        return st, status

    if (not isinstance(action, str) or action not in OVERLAY_CMD_SET) and st.get("overlayCmd"):
        st = store.save({"overlayCmd": ""})

    overlay_script = Path(__file__).resolve().parent / "desktop_overlay.py"
    if not overlay_script.is_file():
        return st, f"未找到桌面覆盖层脚本: {overlay_script.name}"

    cmd = [_gui_python_executable(), str(overlay_script), "--data-dir", str(store.data_dir)]
    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "cwd": str(overlay_script.parent),
    }
    if os.name == "nt":
        kwargs["creationflags"] = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            | getattr(subprocess, "DETACHED_PROCESS", 0)
        )
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **kwargs)
    _write_pid(pid_file, proc.pid)
    status = f"全屏 AI 桌宠已启动（PID {proc.pid}） · 停靠 {st['dockEdge']}"
    return st, status


def handle_rpc(msg: dict, store: PetStore, html_path: Path, no_spawn: bool = False) -> dict | None:
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}

    method = msg.get("method", "")
    mid = msg.get("id")
    raw_params = msg.get("params")
    params = raw_params if isinstance(raw_params, dict) else {}

    if mid is None:
        return None  # JSON-RPC notification

    if method == "initialize":
        pv = params.get("protocolVersion", "2024-11-05")
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "protocolVersion": pv if isinstance(pv, str) else "2024-11-05",
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {"name": "liquid-glass-studio", "version": "3.0.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "resources": [
                    {
                        "uri": APP_URI,
                        "name": "12 AI Official Mascots × Liquid Glass Studio",
                        "description": "Interactive Liquid Glass playground featuring 12 mainstream AI official mascots and full-screen click-through Windows overlay sync.",
                        "mimeType": "text/html;profile=mcp-app",
                        "_meta": UI_META,
                    }
                ]
            },
        }

    if method == "resources/read":
        uri = params.get("uri")
        if uri != APP_URI:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"Unknown URI: {uri}"}}
        html = html_path.read_text("utf-8")
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "contents": [
                    {
                        "uri": APP_URI,
                        "mimeType": "text/html;profile=mcp-app",
                        "text": html,
                        "_meta": UI_META,
                    }
                ]
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "result": {
                "tools": [
                    {
                        "name": "open_liquid_glass_pet",
                        "title": APP_TITLE,
                        "description": "Open the interactive Liquid Glass playground featuring 12 mainstream AI official mascots.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "action": {"type": "string", "enum": ["open", "feed", "pet", "ball"]},
                                "addSpecies": {"type": "string", "enum": sorted(AI_MASCOT_SET)},
                                "removeId": {"type": "string"},
                                "cursorChase": {"type": "boolean"},
                                "autoMatchModel": {"type": "boolean"},
                                "agentActivity": {"type": "string", "enum": sorted(ACTIVITY_SET)},
                                "agentMessage": {"type": "string", "maxLength": 80},
                                "activeModel": {"type": "string", "maxLength": 64},
                                "dockEdge": {"type": "string", "enum": sorted(DOCK_EDGE_SET)},
                            },
                        },
                        "_meta": {
                            "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                            "com.google.antigravity/ui": {
                                "entrypoints": [
                                    {"type": "aux_pane", "title": APP_TITLE, "hideFloatingComposer": True},
                                    {"type": "global", "title": APP_TITLE},
                                ]
                            },
                        },
                    },
                    {
                        "name": "sync_agent_activity",
                        "title": "Sync AI Agent Activity to Liquid Glass Pets",
                        "description": "Sync current AI agent activity state, active model, and optional short status message to the AI mascots.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "activity": {"type": "string", "enum": sorted(ACTIVITY_SET)},
                                "message": {"type": "string", "maxLength": 80},
                                "activeModel": {"type": "string", "maxLength": 64},
                            },
                            "required": ["activity"],
                        },
                        "_meta": {"ui": {"visibility": ["model", "app"]}},
                    },
                    {
                        "name": "toggle_desktop_overlay",
                        "title": "Toggle Full-Screen AI Mascot Desktop Overlay",
                        "description": "Start, stop, dock, or send an instant command to the native Windows full-screen click-through transparent AI mascot overlay.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "enabled": {"type": "boolean", "default": True},
                                "action": {"type": "string", "enum": sorted(OVERLAY_ACTION_SET)},
                                "dockEdge": {"type": "string", "enum": sorted(DOCK_EDGE_SET)},
                            },
                        },
                        "_meta": {"ui": {"visibility": ["model", "app"]}},
                    },
                    {
                        "name": "ai_group_chat",
                        "title": "Multi-AI Interactive Roundtable & Clawd-on-Desk Bridge",
                        "description": "Run a real multi-AI interactive group chat turn across 2-4 AI personas using local AI models while choreographing Clawd-on-Desk desktop pets live.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "topic": {"type": "string", "maxLength": 120},
                                "speakers": {
                                    "type": "array",
                                    "items": {"type": "string", "enum": sorted(AI_MASCOT_SET)},
                                    "minItems": 2,
                                    "maxItems": 4,
                                },
                                "rounds": {"type": "integer", "minimum": 1, "maximum": 2},
                                "reset": {"type": "boolean"},
                                "userMessage": {"type": "string", "maxLength": 200},
                            },
                        },
                        "_meta": {"ui": {"visibility": ["model", "app"]}},
                    },
                    {
                        "name": "get_ai_group_chat",
                        "title": "Get Multi-AI Group Chat Transcript",
                        "description": "Load the current Multi-AI interactive roundtable history and Clawd-on-Desk bridge status.",
                        "inputSchema": {"type": "object"},
                        "_meta": {"ui": {"visibility": ["app"]}},
                    },
                    {
                        "name": "save_pet_state",
                        "title": "Save Liquid Glass Pet State",
                        "description": "Persist AI mascot roster, companion stats, cursor-chase mode, overlay settings, and optical glass parameters.",
                        "inputSchema": {"type": "object"},
                        "_meta": {"ui": {"visibility": ["app"]}},
                    },
                ]
            },
        }

    if method == "tools/call":
        tname = params.get("name")
        raw_args = params.get("arguments")
        targs = raw_args if isinstance(raw_args, dict) else {}
        if not isinstance(tname, str):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "Invalid tool name"}}

        if tname == "open_liquid_glass_pet":
            st = store.save(apply_action(store.load(), targs))
            roster_desc = ", ".join(f"{p['name']} ({p['species']})" for p in st["roster"])
            summary = (
                f"{APP_TITLE} [{roster_desc}] · Lv.{st['level']} — "
                f"活力 {st['energy']}% · 亲密度 {st['affection']}% · 状态 {st['agentActivity']}"
            )
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": summary}],
                    "structuredContent": st,
                },
            }

        if tname == "sync_agent_activity":
            cur = store.load()
            patch: dict = {}
            act = targs.get("activity")
            if isinstance(act, str) and act in ACTIVITY_SET:
                patch["agentActivity"] = act
            if "message" in targs and isinstance(targs.get("message"), str):
                patch["agentMessage"] = targs["message"].strip()[:80]
            elif "agentActivity" in patch and "message" not in targs:
                patch["agentMessage"] = ""
            if isinstance(targs.get("activeModel"), str):
                mdl = targs["activeModel"].strip()[:64]
                patch["activeModel"] = mdl
                if cur["autoMatchModel"] and mdl.lower() not in ("", "auto"):
                    patch["roster"] = _append_or_swap_mascot(cur["roster"], detect_mascot_from_model(mdl))
            st = store.save(patch)
            suffix = f" — {st['agentMessage']}" if st["agentMessage"] else ""
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": f"Agent activity: {st['agentActivity']}{suffix}"}],
                    "structuredContent": st,
                },
            }

        if tname == "toggle_desktop_overlay":
            st, status = toggle_overlay(store, targs, no_spawn=no_spawn)
            explicit_action = targs.get("action")
            if isinstance(explicit_action, str) and explicit_action in OVERLAY_ACTION_SET:
                status += f" · cmd={st['overlayCmd']} (#{st['cmdSeq']})"
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": status}],
                    "structuredContent": st,
                },
            }

        if tname == "ai_group_chat":
            import multi_ai_bridge as mab
            res_rt = mab.run_multi_ai_roundtable(
                store.data_dir,
                topic=targs.get("topic", "") if isinstance(targs.get("topic"), str) else "",
                speakers=targs.get("speakers") if isinstance(targs.get("speakers"), list) else None,
                rounds=targs.get("rounds", 1) if isinstance(targs.get("rounds"), int) else 1,
                reset=bool(targs.get("reset")) if isinstance(targs.get("reset"), bool) else False,
                user_message=targs.get("userMessage", "") if isinstance(targs.get("userMessage"), str) else "",
            )
            lines = [f"- {m['name']} ({m['engine']}): {m['text']}" for m in res_rt.get("newMessages", [])]
            summary = f"多 AI 群聊完成（{len(lines)} 条新发言 · Clawd联动={'在线' if res_rt.get('clawdBridgeOnline') else '未检测到'}）：\n" + "\n".join(lines)
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": summary}],
                    "structuredContent": {"roundtable": res_rt},
                },
            }

        if tname == "get_ai_group_chat":
            import multi_ai_bridge as mab
            rt_state = mab.RoundtableStore(store.data_dir).load()
            rt_state["clawdBridgeOnline"] = mab.discover_clawd_port() is not None
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": f"roundtable: {len(rt_state.get('messages', []))} messages"}],
                    "structuredContent": {"roundtable": rt_state},
                },
            }

        if tname == "save_pet_state":
            st = store.save(targs)
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": "saved"}],
                    "structuredContent": st,
                },
            }

        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}

    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def _dispatch_raw(raw_bytes: bytes, store: PetStore, html_path: Path, no_spawn: bool = False) -> dict | None:
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except Exception:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
    return handle_rpc(parsed, store, html_path, no_spawn=no_spawn)


def serve():
    parser = argparse.ArgumentParser()
    root_default = Path(__file__).resolve().parents[1]
    parser.add_argument("--data-dir", default=str(Path.home() / ".gemini" / "antigravity" / "plugin_data" / "liquid-glass"))
    parser.add_argument("--html", default=str(root_default / "docs" / "index.html"))
    parser.add_argument("--no-spawn-overlay", action="store_true", help="Update overlay state without spawning GUI process")
    args = parser.parse_args()

    store = PetStore(Path(args.data_dir))
    html_path = Path(args.html)
    no_spawn = bool(args.no_spawn_overlay or os.environ.get("LIQUID_GLASS_NO_SPAWN") == "1")
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        line = stdin.readline()
        if not line:
            break
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            try:
                length = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                continue
            while True:
                hline = stdin.readline()
                if not hline or hline in (b"\r\n", b"\n"):
                    break
            resp = _dispatch_raw(stdin.read(max(0, length)), store, html_path, no_spawn=no_spawn)
            if resp is not None:
                payload = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                stdout.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii") + payload)
                stdout.flush()
        else:
            resp = _dispatch_raw(stripped, store, html_path, no_spawn=no_spawn)
            if resp is not None:
                stdout.write(json.dumps(resp, ensure_ascii=False).encode("utf-8") + b"\n")
                stdout.flush()


if __name__ == "__main__":
    serve()
