#!/usr/bin/env python3
"""Zero-dependency MCP App server for Liquid Glass UI & Companion Pet (Mochi)."""
import argparse
import json
import os
import sys
from pathlib import Path

APP_URI = "ui://liquid-glass/studio.html"
UI_META = {
    "ui": {"prefersBorder": False},
    "com.google.antigravity/ui": {"scrollable": False},
}
SPECIES_SET = {"neko", "jelly", "droplet"}
DEFAULT_STATE = {
    "name": "琉璃团子 Mochi",
    "species": "neko",
    "energy": 88,
    "affection": 92,
    "xp": 40,
    "level": 3,
    "refraction": 26,
    "blur": 14,
    "dispersion": 8,
    "speed": 100,
    "treats": 12,
}


def clamp(val, lo, hi, fallback):
    try:
        v = int(round(float(val)))
        return lo if v < lo else (hi if v > hi else v)
    except (TypeError, ValueError):
        return fallback


def sanitize_state(raw: dict, base: dict | None = None) -> dict:
    cur = dict(base or DEFAULT_STATE)
    if not isinstance(raw, dict):
        return cur
    if isinstance(raw.get("name"), str) and 1 <= len(raw["name"].strip()) <= 24:
        cur["name"] = raw["name"].strip()
    sp = raw.get("species")
    if isinstance(sp, str) and sp in SPECIES_SET:
        cur["species"] = sp
    cur["energy"] = clamp(raw.get("energy", cur["energy"]), 0, 100, cur["energy"])
    cur["affection"] = clamp(raw.get("affection", cur["affection"]), 0, 100, cur["affection"])
    cur["xp"] = clamp(raw.get("xp", cur["xp"]), 0, 999999, cur["xp"])
    cur["level"] = max(1, 1 + cur["xp"] // 50)
    cur["refraction"] = clamp(raw.get("refraction", cur["refraction"]), 0, 60, cur["refraction"])
    cur["blur"] = clamp(raw.get("blur", cur["blur"]), 0, 32, cur["blur"])
    cur["dispersion"] = clamp(raw.get("dispersion", cur["dispersion"]), 0, 24, cur["dispersion"])
    cur["speed"] = clamp(raw.get("speed", cur["speed"]), 0, 250, cur["speed"])
    cur["treats"] = clamp(raw.get("treats", cur["treats"]), 0, 99999, cur["treats"])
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
        return dict(DEFAULT_STATE)

    def save(self, patch: dict) -> dict:
        cur = sanitize_state(patch, self.load())
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=2), "utf-8")
        os.replace(tmp, self.file)
        return cur


def apply_action(state: dict, args: dict) -> dict:
    s = dict(state)
    if not isinstance(args, dict):
        return sanitize_state(s)
    sp = args.get("species")
    if isinstance(sp, str) and sp in SPECIES_SET:
        s["species"] = sp
    act = args.get("action", "open")
    if act == "feed":
        s["energy"] = min(100, s["energy"] + 16)
        s["affection"] = min(100, s["affection"] + 8)
        s["xp"] += 15
        s["treats"] += 1
    elif act == "pet":
        s["affection"] = min(100, s["affection"] + 12)
        s["xp"] += 10
    elif act == "play":
        s["energy"] = max(10, s["energy"] - 8)
        s["affection"] = min(100, s["affection"] + 15)
        s["xp"] += 20
    return sanitize_state(s)


def handle_rpc(msg: dict, store: PetStore, html_path: Path) -> dict | None:
    method = msg.get("method", "")
    mid = msg.get("id")
    params = msg.get("params") or {}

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
                "serverInfo": {"name": "liquid-glass-studio", "version": "1.2.0"},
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
                        "name": "Liquid Glass UI & Pet Studio",
                        "description": "Interactive Liquid Glass refraction playground and companion pet Mochi.",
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
                        "title": "琉璃小宠 · Liquid Glass",
                        "description": "Open the interactive Liquid Glass UI playground and refractive companion pet Mochi.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "action": {"type": "string", "enum": ["open", "feed", "pet", "play"]},
                                "species": {"type": "string", "enum": ["neko", "jelly", "droplet"]},
                            },
                        },
                        "_meta": {
                            "ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]},
                            "com.google.antigravity/ui": {
                                "entrypoints": [
                                    {"type": "aux_pane", "title": "琉璃小宠 · Liquid Glass", "hideFloatingComposer": True},
                                    {"type": "global", "title": "琉璃小宠 · Liquid Glass"},
                                ]
                            },
                        },
                    },
                    {
                        "name": "save_pet_state",
                        "title": "Save Liquid Glass Pet State",
                        "description": "Persist companion pet stats and optical glass parameters.",
                        "inputSchema": {"type": "object"},
                        "_meta": {"ui": {"visibility": ["app"]}},
                    },
                ]
            },
        }

    if method == "tools/call":
        tname = params.get("name")
        targs = params.get("arguments") or {}
        if tname == "open_liquid_glass_pet":
            st = store.save(apply_action(store.load(), targs))
            summary = f"{st['name']} (Lv.{st['level']} {st['species']}) — 活力 {st['energy']}% · 亲密度 {st['affection']}%"
            return {
                "jsonrpc": "2.0",
                "id": mid,
                "result": {
                    "content": [{"type": "text", "text": summary}],
                    "structuredContent": st,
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


def serve():
    parser = argparse.ArgumentParser()
    root_default = Path(__file__).resolve().parents[1]
    parser.add_argument("--data-dir", default=str(Path.home() / ".gemini" / "antigravity" / "plugin_data" / "liquid-glass"))
    parser.add_argument("--html", default=str(root_default / "docs" / "index.html"))
    args = parser.parse_args()

    store = PetStore(Path(args.data_dir))
    html_path = Path(args.html)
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
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hline = stdin.readline()
                if not hline or hline in (b"\r\n", b"\n"):
                    break
            body = stdin.read(length)
            resp = handle_rpc(json.loads(body.decode("utf-8")), store, html_path)
            if resp is not None:
                payload = json.dumps(resp, ensure_ascii=False).encode("utf-8")
                stdout.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii") + payload)
                stdout.flush()
        else:
            resp = handle_rpc(json.loads(stripped.decode("utf-8")), store, html_path)
            if resp is not None:
                stdout.write(json.dumps(resp, ensure_ascii=False).encode("utf-8") + b"\n")
                stdout.flush()


if __name__ == "__main__":
    serve()
