import json
import os
import random
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

PDIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PDIR / "server"))
import liquid_glass_mcp as mcp_srv  # noqa: E402

RESERVED = {
    "both": {"Default", "Catppuccin", "Everforest", "Gruvbox Material"},
    "light": {"Default Light", "Legacy Light", "One Light", "Solarized Light"},
    "dark": {
        "Default Dark", "Legacy Dark", "Dracula", "Monokai", "Nord",
        "One Dark Pro", "Solarized Dark", "Tokyo Night", "Vesper",
    },
}
CORE = {"background", "foreground", "primary", "primaryForeground", "codeForeground"}
EXTRA = {
    "sidebar", "card", "homeGlow", "border", "cardBorder", "link",
    "success", "warning", "error", "sidebarStrong", "cardStrong",
    "borderStrong", "cardBorderStrong",
}
SYNTAX = {
    "comment", "punctuation", "property", "deleted", "inserted", "tag",
    "constant", "number", "string", "attrName", "builtin", "operator",
    "variable", "attrValue", "keyword", "function", "className", "regex",
}
PKEYS = {
    "name", "description", "logo", "suggestedPrompts", "displayName",
    "version", "author", "homepage", "repository", "disabled",
}
EXPECTED_MASCOTS = {
    "deepseek", "claude", "gemini", "openai", "grok", "kimi",
    "qwen", "openclaw", "glm", "minimax", "doubao", "copilot",
}
EXPECTED_ACTIVITIES = {"idle", "thinking", "coding", "celebrating", "resting"}
EXPECTED_DOCK_EDGES = {"bottom", "top", "window-top"}
EXPECTED_SVGS = {"logo.svg", "home-dark.svg", "home-light.svg", "chat-dark.svg", "chat-light.svg"}
BUNDLE_LIMIT_BYTES = 327680  # 320 KiB

LUT = tuple(
    (c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
    for c in range(256)
)


def phex(h: str):
    h = h.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", h):
        return tuple(int(c * 2, 16) for c in h[1:]) + (1.0,)
    if re.fullmatch(r"#[0-9a-fA-F]{6}", h):
        return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 1.0)
    if re.fullmatch(r"#[0-9a-fA-F]{8}", h):
        return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), int(h[7:9], 16) / 255)
    raise ValueError(f"Invalid hex color: {h}")


def blend(fg, bg):
    a, inv = fg[3], 1.0 - fg[3]
    return (
        round(fg[0] * a + bg[0] * inv),
        round(fg[1] * a + bg[1] * inv),
        round(fg[2] * a + bg[2] * inv),
    )


def cr_fast(c1, c2, lcache={}):
    l1 = lcache[c1] if c1 in lcache else lcache.setdefault(
        c1, 0.2126 * LUT[c1[0]] + 0.7152 * LUT[c1[1]] + 0.0722 * LUT[c1[2]]
    )
    l2 = lcache[c2] if c2 in lcache else lcache.setdefault(
        c2, 0.2126 * LUT[c2[0]] + 0.7152 * LUT[c2[1]] + 0.0722 * LUT[c2[2]]
    )
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def check_svg(p: Path, bg, op=1.0):
    raw = p.read_bytes()
    assert len(raw) <= 524288, f"{p.name} exceeds 512 KiB"
    txt = raw.decode("utf-8")
    assert "<!DOCTYPE" not in txt.upper() and "<script" not in txt.lower(), f"Unsafe SVG markup in {p.name}"
    assert not [u for u in re.findall(r"https?://[^\s\"'>]+", txt) if u != "http://www.w3.org/2000/svg"], (
        f"External URL in {p.name}"
    )
    root = ET.fromstring(txt)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    if "@keyframes" in txt:
        assert "prefers-reduced-motion: reduce" in txt, f"{p.name} missing prefers-reduced-motion"
        assert not [
            a
            for f in root.findall(".//{http://www.w3.org/2000/svg}filter")
            for a in f.iter("{http://www.w3.org/2000/svg}animate")
        ], f"{p.name} has animated filter child"
    defs = {
        el.attrib["id"]
        for d in root.findall(".//{http://www.w3.org/2000/svg}defs")
        for el in d.iter()
        if "id" in el.attrib
    }
    refs = set(re.findall(r"url\(#([A-Za-z0-9_-]+)\)", txt))
    assert defs == refs, f"{p.name} defs bijection mismatch: {defs ^ refs}"
    out = {bg}
    for el in root.iter():
        sc = el.attrib.get("stop-color") or el.attrib.get("fill")
        if sc and sc.startswith("#"):
            r, g, b, a = phex(sc)
            sop = float(el.attrib.get("stop-opacity", el.attrib.get("fill-opacity", el.attrib.get("opacity", "1"))))
            out.add(blend((r, g, b, min(1.0, a * sop * op)), bg))
    return out, root


def verify_no_hardcoded_user_paths():
    pat = re.compile(r"(?i)(?:[a-z]:[/\\]+users[/\\]+|(?<![a-z0-9_./:])/(?:users|home)/[a-z0-9._-]+/)")
    try:
        tracked = subprocess.check_output(["git", "-C", str(PDIR), "ls-files"], text=True, timeout=5).splitlines()
        paths = [PDIR / rel for rel in tracked if (PDIR / rel).is_file()]
    except Exception:
        skip_parts = {".git", ".superpowers", "__pycache__", "node_modules"}
        paths = [p for p in PDIR.rglob("*") if p.is_file() and not (set(p.relative_to(PDIR).parts) & skip_parts)]
    assert paths, "No tracked files found to scan for hardcoded local user paths"
    for p in paths:
        txt = p.read_text("utf-8", errors="replace")
        m = pat.search(txt)
        assert not m, f"Hardcoded local user path {m.group(0)!r} found in {p.relative_to(PDIR)}"


def verify_zero_overlap_themes():
    assets_dir = PDIR / "assets"
    chat_col_svgs = list(assets_dir.glob("chat-column-*.svg"))
    assert not chat_col_svgs, f"Forbidden chat-column SVGs still present: {[p.name for p in chat_col_svgs]}"

    svg_files = {p.name for p in assets_dir.glob("*.svg")}
    assert svg_files == EXPECTED_SVGS, f"Expected SVGs {sorted(EXPECTED_SVGS)}, found {sorted(svg_files)}"

    for chat_svg in ("chat-dark.svg", "chat-light.svg"):
        txt = (assets_dir / chat_svg).read_text("utf-8")
        assert 'rx="160"' not in txt, f"Blocking rx=\"160\" blob still present in {chat_svg}"
        assert ".corner-pet" not in txt and "corner-pet" not in txt, f"Corner pet overlay still present in {chat_svg}"

    checked_svgs = set()
    logo_path = (PDIR / "assets" / "logo.svg").resolve()
    check_svg(logo_path, (7, 11, 20))
    checked_svgs.add(logo_path.name)

    tfiles = sorted((PDIR / "themes").glob("*.json"))
    assert len(tfiles) == 4, f"Expected 4 themes, found {len(tfiles)}"
    ids, mlabels, unique_pairs = set(), set(), set()

    for tf in tfiles:
        raw = tf.read_bytes()
        assert len(raw) <= 65536, f"{tf.name} exceeds 64 KiB"
        txt = raw.decode("utf-8")
        assert "chatColumn" not in txt, f"Forbidden chatColumn key found in {tf.name}"
        d = json.loads(txt)
        tid, lbl, mode = d.get("id", tf.stem), d.get("label", tf.stem), d.get("mode", "dark").lower()
        assert tid not in ids and (mode, lbl) not in mlabels and lbl not in (RESERVED["both"] | RESERVED[mode])
        ids.add(tid)
        mlabels.add((mode, lbl))

        s = d["seeds"]
        assert CORE <= set(s) <= (CORE | EXTRA)
        assert all(re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s[k]) for k in CORE)
        bg = phex(s["background"])[:3]
        chat_bg, wps = {bg}, d.get("wallpapers", {})
        assert "chatColumn" not in wps, f"{tf.name} must not define chatColumn wallpaper"
        for wk, wc in wps.items():
            assert wk in {"home", "chat"} and 0 < wc.get("opacity", 1) <= 1, f"Invalid wallpaper slot {wk} in {tf.name}"
            wp = (PDIR / wc["src"]).resolve()
            assert PDIR.resolve() in wp.parents and wp.is_file()
            smps, _ = check_svg(wp, bg, wc.get("opacity", 1))
            checked_svgs.add(wp.name)
            if wk == "chat":
                chat_bg |= smps

        code_tint = (255, 255, 255, 0.04) if mode == "dark" else (0, 0, 0, 0.04)
        surfs = {
            sf
            for b in chat_bg
            for sf in (b, blend(phex(s["card"]), b), blend(phex(s["cardStrong"]), b), blend(code_tint, b))
        } | {blend(phex(s["sidebar"]), bg)}
        fg, pri, pfg = phex(s["foreground"])[:3], phex(s["primary"])[:3], phex(s["primaryForeground"])[:3]
        unique_pairs.add((pfg, pri, 4.5))
        unique_pairs.update((fg, sf, 4.5) for sf in surfs)
        for ak in ("codeForeground", "link", "success", "warning", "error"):
            unique_pairs.update((phex(s[ak])[:3], sf, 3.0) for sf in surfs)
        for sk, sv in d.get("syntax", {}).items():
            assert sk in SYNTAX
            unique_pairs.update((phex(sv)[:3], sf, 3.0) for sf in surfs)

    assert checked_svgs == EXPECTED_SVGS, f"Not all SVGs were validated: missing {EXPECTED_SVGS - checked_svgs}"
    for c1, c2, thr in unique_pairs:
        cr = cr_fast(c1, c2)
        assert cr >= thr, f"WCAG contrast fail: {c1} vs {c2} = {cr:.2f} < {thr}"

    min_body = min(cr_fast(a, b) for a, b, t in unique_pairs if t == 4.5)
    min_acc = min(cr_fast(a, b) for a, b, t in unique_pairs if t == 3.0)
    return len(tfiles), len(checked_svgs), len(unique_pairs), min_body, min_acc


def verify_bundle_and_physics():
    phys = subprocess.run(
        ["node", str(PDIR / "tests" / "test_physics.mjs")],
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    assert "PASS:" in phys.stdout, f"Unexpected physics test output: {phys.stdout!r}"

    bundle_path = PDIR / "docs" / "index.html"
    assert bundle_path.is_file(), "docs/index.html missing"
    raw = bundle_path.read_bytes()
    assert len(raw) <= BUNDLE_LIMIT_BYTES, (
        f"docs/index.html size {len(raw)} exceeds {BUNDLE_LIMIT_BYTES} bytes (320 KiB)"
    )
    txt = raw.decode("utf-8")

    assert "<!--__BUNDLE__-->" not in txt, "Unreplaced bundle placeholder found in docs/index.html"
    assert "AI_MASCOT_CATALOG" in txt, "AI_MASCOT_CATALOG missing from docs/index.html"
    assert "liquidGlassKernel" in txt, "liquidGlassKernel SVG filter missing from docs/index.html"

    for mid in sorted(EXPECTED_MASCOTS):
        assert mid in txt, f"Missing AI mascot ID {mid!r} in docs/index.html"

    low = txt.lower()
    for legacy in ("totoro", "oneko", "rubber-duck", "media/dog", "akita"):
        assert legacy not in low, f"Forbidden legacy animal reference {legacy!r} found in docs/index.html"

    # Zero external http(s):// script/img/link/CSS URLs (offline default-src 'none' CSP compliance)
    bad_tag_urls = re.findall(
        r"""<(?:script|img|link|source|iframe)\b[^>]*?\b(?:src|href)\s*=\s*["']?https?://[^"'\s>]+""",
        txt,
        flags=re.I,
    )
    bad_css_urls = re.findall(r"""url\(\s*["']?https?://[^"')]+""", txt, flags=re.I)
    bad_imports = re.findall(r"""@import\s+(?:url\()?["']?https?://[^"');]+""", txt, flags=re.I)
    assert not bad_tag_urls, f"External tag URLs found in docs/index.html: {bad_tag_urls}"
    assert not bad_css_urls, f"External CSS url() found in docs/index.html: {bad_css_urls}"
    assert not bad_imports, f"External @import found in docs/index.html: {bad_imports}"

    # Verify extracted inline <script> parses cleanly as valid JS via Node vm.Script
    js_check = subprocess.run(
        [
            "node",
            "-e",
            (
                "const fs=require('fs'),vm=require('vm');"
                "const html=fs.readFileSync(process.argv[1],'utf8');"
                "const scripts=[...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)];"
                "if(scripts.length!==1)throw new Error('Expected 1 inline script, got '+scripts.length);"
                "new vm.Script(scripts[0][1],{filename:'docs/index.html'});"
            ),
            str(bundle_path),
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    assert js_check.returncode == 0
    return len(raw)


def verify_hooks():
    hooks_json_path = PDIR / "hooks.json"
    assert hooks_json_path.is_file(), "hooks.json missing"
    hcfg = json.loads(hooks_json_path.read_text("utf-8"))
    assert isinstance(hcfg, dict) and "liquid-glass-pet-sync" in hcfg, "hooks.json missing liquid-glass-pet-sync"
    group = hcfg["liquid-glass-pet-sync"]
    for ev in ("SessionStart", "PreInvocation", "PreToolUse", "PostToolUse", "Stop"):
        assert ev in group and isinstance(group[ev], list) and len(group[ev]) >= 1, f"hooks.json missing event {ev}"
        for entry in group[ev]:
            assert isinstance(entry, dict)
            subhooks = entry["hooks"] if "hooks" in entry else [entry]
            assert isinstance(subhooks, list) and subhooks
            for hk in subhooks:
                assert hk.get("type") == "command"
                assert "pet_hook.py" in hk.get("command", "")
                assert isinstance(hk.get("timeout"), int) and 1 <= hk["timeout"] <= 15

    hook_script = PDIR / "hooks" / "pet_hook.py"
    assert hook_script.is_file(), "hooks/pet_hook.py missing"

    with tempfile.TemporaryDirectory() as tmpdir:
        env = dict(os.environ, PLUGIN_DATA=tmpdir)
        state_file = Path(tmpdir) / "pet_state.json"

        def run_hook(stdin_bytes: bytes):
            proc = subprocess.run(
                [sys.executable, str(hook_script)],
                input=stdin_bytes,
                capture_output=True,
                env=env,
                timeout=10,
            )
            assert proc.returncode == 0, f"Hook exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')}"
            out = proc.stdout.decode("utf-8").strip()
            assert out == "{}", f"Hook must always print '{{}}', got {out!r}"

        run_hook(json.dumps({"hookEventName": "SessionStart"}).encode("utf-8"))
        st = json.loads(state_file.read_text("utf-8"))
        assert st["agentActivity"] == "idle"

        run_hook(json.dumps({"hookEventName": "PreInvocation", "modelName": "claude-opus"}).encode("utf-8"))
        st = json.loads(state_file.read_text("utf-8"))
        assert st["agentActivity"] == "thinking"
        assert st["activeModel"] == "claude-opus"
        assert "claude" in [p["species"] for p in st["roster"]]

        run_hook(json.dumps({"hookEventName": "PreInvocation", "modelName": "glm4"}).encode("utf-8"))
        st = json.loads(state_file.read_text("utf-8"))
        assert "glm" in [p["species"] for p in st["roster"]]

        run_hook(json.dumps({"hookEventName": "PreToolUse", "toolCall": {"name": "edit_file"}}).encode("utf-8"))
        st = json.loads(state_file.read_text("utf-8"))
        assert st["agentActivity"] == "coding"
        assert "edit_file" in st["agentMessage"]

        run_hook(json.dumps({"hookEventName": "Stop"}).encode("utf-8"))
        st = json.loads(state_file.read_text("utf-8"))
        assert st["agentActivity"] == "celebrating"

        # Invalid JSON must fail open: still print {} and exit 0 without corrupting state
        run_hook(b"{not-valid-json!!!")
        st_after = json.loads(state_file.read_text("utf-8"))
        assert st_after["agentActivity"] == "celebrating"

        # Missing server/liquid_glass_mcp import must still fail open (print {} and exit 0)
        isolated_hook = Path(tmpdir) / "isolated" / "hooks" / "pet_hook.py"
        isolated_hook.parent.mkdir(parents=True, exist_ok=True)
        isolated_hook.write_text(hook_script.read_text("utf-8"), "utf-8")
        iso_proc = subprocess.run(
            [sys.executable, str(isolated_hook)],
            input=json.dumps({"hookEventName": "SessionStart"}).encode("utf-8"),
            capture_output=True,
            env=env,
            timeout=10,
        )
        assert iso_proc.returncode == 0, f"Isolated hook exited {iso_proc.returncode}: {iso_proc.stderr.decode('utf-8', 'replace')}"
        assert iso_proc.stdout.decode("utf-8").strip() == "{}"


def verify_mcp_and_pet_properties():
    assert mcp_srv.AI_MASCOT_SET == EXPECTED_MASCOTS, f"Unexpected AI_MASCOT_SET: {mcp_srv.AI_MASCOT_SET}"
    assert mcp_srv.ACTIVITY_SET == EXPECTED_ACTIVITIES, f"Unexpected ACTIVITY_SET: {mcp_srv.ACTIVITY_SET}"
    assert mcp_srv.DOCK_EDGE_SET == EXPECTED_DOCK_EDGES, f"Unexpected DOCK_EDGE_SET: {mcp_srv.DOCK_EDGE_SET}"

    for model_name, expected in (
        ("deepseek-r1", "deepseek"),
        ("claude-opus-4", "claude"),
        ("gemini-2.5-pro", "gemini"),
        ("gpt-4o", "openai"),
        ("grok-3", "grok"),
        ("kimi-k2", "kimi"),
        ("qwen3-coder", "qwen"),
        ("openclaw-agent", "openclaw"),
        ("glm4", "glm"),
        ("glm-4-plus", "glm"),
        ("chatglm3", "glm"),
        ("minimax-01", "minimax"),
        ("doubao-pro", "doubao"),
        ("github-copilot", "copilot"),
    ):
        assert mcp_srv.detect_mascot_from_model(model_name) == expected

    # Roster & strict-boolean boundary assertions
    s_empty = mcp_srv.sanitize_state({"roster": []})
    assert len(s_empty["roster"]) == 1 and s_empty["roster"][0]["species"] == "deepseek"

    s_over = mcp_srv.sanitize_state({"roster": [{"species": "gemini"}] * 9})
    assert len(s_over["roster"]) == 4
    assert len({p["id"] for p in s_over["roster"]}) == 4

    s_filtered = mcp_srv.sanitize_state(
        {
            "roster": [
                None, [], {"species": "dog"}, {"species": "totoro"}, {"species": "oneko"},
                {"species": ["unhashable"]}, {"species": "openclaw"},
            ]
        }
    )
    assert [p["species"] for p in s_filtered["roster"]] == ["openclaw"]
    assert mcp_srv.sanitize_state({"cursorChase": "yes"})["cursorChase"] is False
    assert mcp_srv.sanitize_state({"cursorChase": True})["cursorChase"] is True
    assert mcp_srv.sanitize_state({"autoMatchModel": "no"})["autoMatchModel"] is True
    assert mcp_srv.sanitize_state({"autoMatchModel": False})["autoMatchModel"] is False

    # Preserves base roster when "roster" is omitted from patch
    s_keep = mcp_srv.sanitize_state({"energy": 77}, s_filtered)
    assert [p["species"] for p in s_keep["roster"]] == ["openclaw"] and s_keep["energy"] == 77

    # Roster add/remove & action delta bounds in apply_action (never < 1, never > 4)
    s_min = mcp_srv.apply_action(s_filtered, {"removeId": s_filtered["roster"][0]["id"]})
    assert len(s_min["roster"]) == 1
    s_max = mcp_srv.apply_action(s_over, {"addSpecies": "kimi"})
    assert len(s_max["roster"]) == 4
    s_ball = mcp_srv.apply_action({"energy": 50, "affection": 60, "xp": 40}, {"action": "ball", "cursorChase": True})
    assert (
        s_ball["energy"] == 44
        and s_ball["affection"] == 75
        and s_ball["xp"] == 60
        and s_ball["level"] == 2
        and s_ball["cursorChase"] is True
    )
    s_huge = mcp_srv.sanitize_state({"roster": [{"species": "qwen"}] * 10000})
    assert len(s_huge["roster"]) == 4

    def assert_state_invariants(st: dict):
        assert 1 <= len(st["roster"]) <= 4
        assert len({p["id"] for p in st["roster"]}) == len(st["roster"])
        for p in st["roster"]:
            assert set(p) == {"id", "species", "name"}
            assert p["species"] in mcp_srv.AI_MASCOT_SET
            assert isinstance(p["id"], str) and 1 <= len(p["id"]) <= 24
            assert isinstance(p["name"], str) and 1 <= len(p["name"]) <= 24
        assert isinstance(st["cursorChase"], bool)
        assert isinstance(st["autoMatchModel"], bool)
        assert isinstance(st["overlayEnabled"], bool)
        assert st["dockEdge"] in mcp_srv.DOCK_EDGE_SET
        assert st["overlayCmd"] in mcp_srv.OVERLAY_CMD_SET
        assert st["agentActivity"] in mcp_srv.ACTIVITY_SET
        assert isinstance(st["agentMessage"], str) and len(st["agentMessage"]) <= 80
        assert isinstance(st["activeModel"], str) and len(st["activeModel"]) <= 64
        assert 0 <= st["cmdSeq"] <= 99999999
        assert 0 <= st["energy"] <= 100 and 0 <= st["affection"] <= 100
        assert 0 <= st["xp"] <= 999999 and st["level"] == max(1, 1 + st["xp"] // 50)
        assert 0 <= st["refraction"] <= 60 and 0 <= st["blur"] <= 32 and 0 <= st["dispersion"] <= 24
        assert 0 <= st["speed"] <= 250 and 0 <= st["treats"] <= 99999

    # Property test sanitize_state & apply_action across 500 fuzz inputs covering all 12 AI mascots
    rng = random.Random(42)
    bad_vals = [
        None, "", "   ", "yes", "nan", "inf", "-inf", float("inf"), float("-inf"), float("nan"),
        True, False, -9999, 0, 50.7, 9999999, [], ["unhashable"], {}, {"k": 1},
        "dog", "akita", "totoro", "oneko", "rubber-duck",
        *sorted(EXPECTED_MASCOTS),
        *sorted(EXPECTED_ACTIVITIES),
        *sorted(EXPECTED_DOCK_EDGES),
        "claude-opus", "deepseek-r1", "A" * 120,
    ]
    for _ in range(500):
        if rng.random() < 0.35:
            fuzz_roster = rng.choice(bad_vals)
        else:
            fuzz_roster = [
                rng.choice([
                    None, [], "totoro", 42,
                    {"id": rng.choice(bad_vals), "species": rng.choice(bad_vals), "name": rng.choice(bad_vals)},
                ])
                for _ in range(rng.randint(0, 7))
            ]
        fuzz = {
            "roster": fuzz_roster,
            "cursorChase": rng.choice(bad_vals),
            "autoMatchModel": rng.choice(bad_vals),
            "overlayEnabled": rng.choice(bad_vals),
            "dockEdge": rng.choice(bad_vals),
            "overlayCmd": rng.choice(bad_vals),
            "cmdSeq": rng.choice(bad_vals),
            "agentActivity": rng.choice(bad_vals),
            "agentMessage": rng.choice(bad_vals),
            "activeModel": rng.choice(bad_vals),
            "energy": rng.choice(bad_vals),
            "affection": rng.choice(bad_vals),
            "xp": rng.choice(bad_vals),
            "refraction": rng.choice(bad_vals),
            "blur": rng.choice(bad_vals),
            "dispersion": rng.choice(bad_vals),
            "speed": rng.choice(bad_vals),
            "treats": rng.choice(bad_vals),
        }
        s = mcp_srv.sanitize_state(fuzz)
        assert_state_invariants(s)
        for act in ("open", "feed", "pet", "ball", "invalid", None, []):
            s2 = mcp_srv.apply_action(
                s,
                {
                    "action": act,
                    "addSpecies": rng.choice(bad_vals),
                    "removeId": rng.choice(bad_vals),
                    "cursorChase": rng.choice(bad_vals),
                    "autoMatchModel": rng.choice(bad_vals),
                    "overlayEnabled": rng.choice(bad_vals),
                    "dockEdge": rng.choice(bad_vals),
                    "agentActivity": rng.choice(bad_vals),
                    "agentMessage": rng.choice(bad_vals),
                    "activeModel": rng.choice(bad_vals),
                },
            )
            assert_state_invariants(s2)

    # End-to-end stdio JSON-RPC test of MCP App server (headless via LIQUID_GLASS_NO_SPAWN=1)
    with tempfile.TemporaryDirectory() as tmpdir:
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "ui://liquid-glass/studio.html"}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "open_liquid_glass_pet", "arguments": {"action": "feed", "addSpecies": "openclaw"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "sync_agent_activity",
                    "arguments": {"activity": "coding", "message": "Compiling shaders", "activeModel": "kimi-k2"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "toggle_desktop_overlay",
                    "arguments": {"enabled": True, "dockEdge": "window-top", "action": "ball"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {"name": "toggle_desktop_overlay", "arguments": {"enabled": False}},
            },
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {
                    "name": "save_pet_state",
                    "arguments": {
                        "cursorChase": "yes",
                        "roster": [
                            None, {"species": "totoro"}, {"species": "deepseek"},
                            {"species": "claude"}, {"species": "gemini"},
                        ],
                    },
                },
            },
        ]
        payload = "\n".join(json.dumps(r) for r in reqs) + "\n"
        env = dict(os.environ, LIQUID_GLASS_NO_SPAWN="1")
        proc = subprocess.run(
            [sys.executable, str(PDIR / "server" / "liquid_glass_mcp.py"), "--data-dir", tmpdir],
            input=payload.encode("utf-8"),
            capture_output=True,
            env=env,
            timeout=15,
            check=True,
        )
        lines = [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]
        assert len(lines) == 9, f"Expected 9 responses, got {len(lines)}"
        res_read = lines[2]["result"]["contents"][0]
        assert res_read["mimeType"] == "text/html;profile=mcp-app"
        assert "liquidGlassKernel" in res_read["text"] and "AI_MASCOT_CATALOG" in res_read["text"]

        tools = {t["name"]: t for t in lines[3]["result"]["tools"]}
        assert {
            "open_liquid_glass_pet",
            "sync_agent_activity",
            "toggle_desktop_overlay",
            "ai_group_chat",
            "get_ai_group_chat",
            "save_pet_state",
        } <= set(tools)
        assert tools["open_liquid_glass_pet"]["title"] == "AI 官方液态桌宠 · Liquid Glass"
        assert tools["open_liquid_glass_pet"]["_meta"]["ui"]["resourceUri"] == "ui://liquid-glass/studio.html"
        assert tools["open_liquid_glass_pet"]["_meta"]["ui"]["visibility"] == ["model", "app"]
        eps = {e["type"] for e in tools["open_liquid_glass_pet"]["_meta"]["com.google.antigravity/ui"]["entrypoints"]}
        assert eps == {"aux_pane", "global"}
        assert tools["sync_agent_activity"]["_meta"]["ui"]["visibility"] == ["model", "app"]
        assert tools["toggle_desktop_overlay"]["_meta"]["ui"]["visibility"] == ["model", "app"]
        assert tools["save_pet_state"]["_meta"]["ui"]["visibility"] == ["app"]

        st_open = lines[4]["result"]["structuredContent"]
        assert st_open["energy"] == 100
        assert "openclaw" in [p["species"] for p in st_open["roster"]]

        st_sync = lines[5]["result"]["structuredContent"]
        assert st_sync["agentActivity"] == "coding"
        assert st_sync["agentMessage"] == "Compiling shaders"
        assert st_sync["activeModel"] == "kimi-k2"
        assert "kimi" in [p["species"] for p in st_sync["roster"]]

        st_ov_on = lines[6]["result"]["structuredContent"]
        assert st_ov_on["overlayEnabled"] is True
        assert st_ov_on["dockEdge"] == "window-top"
        assert st_ov_on["overlayCmd"] == "ball" and st_ov_on["cmdSeq"] >= 1
        assert "cmd=ball" in lines[6]["result"]["content"][0]["text"]

        st_ov_off = lines[7]["result"]["structuredContent"]
        assert st_ov_off["overlayEnabled"] is False
        assert "cmd=" not in lines[7]["result"]["content"][0]["text"]

        state_file = Path(tmpdir) / "pet_state.json"
        assert state_file.is_file()
        persisted = json.loads(state_file.read_text("utf-8"))
        assert persisted["agentActivity"] == "coding"
        assert persisted["agentMessage"] == "Compiling shaders"
        assert persisted["cursorChase"] is False
        assert persisted["overlayEnabled"] is False
        assert [p["species"] for p in persisted["roster"]] == ["deepseek", "claude", "gemini"]

        store = mcp_srv.PetStore(Path(tmpdir))
        html_path = PDIR / "docs" / "index.html"

        # Verify Multi-AI Roundtable tool + Clawd-on-Desk bridge (deterministic headless CI mode)
        prev_mock = os.environ.get("LIQUID_GLASS_MOCK_ROUNDTABLE")
        prev_nobridge = os.environ.get("LIQUID_GLASS_NO_BRIDGE")
        os.environ["LIQUID_GLASS_MOCK_ROUNDTABLE"] = "1"
        os.environ["LIQUID_GLASS_NO_BRIDGE"] = "1"
        try:
            rt_resp = mcp_srv.handle_rpc(
                {
                    "jsonrpc": "2.0",
                    "id": 102,
                    "method": "tools/call",
                    "params": {
                        "name": "ai_group_chat",
                        "arguments": {"topic": "液态玻璃多AI协作", "speakers": ["deepseek", "claude", "openai"], "rounds": 1, "reset": True},
                    },
                },
                store,
                html_path,
                no_spawn=True,
            )
            rt_sc = rt_resp["result"]["structuredContent"]["roundtable"]
            assert len(rt_sc["messages"]) == 3
            assert [m["speaker"] for m in rt_sc["messages"]] == ["deepseek", "claude", "openai"]
            assert (Path(tmpdir) / "roundtable.json").is_file()

            # Property test for _clean_cast_output (bug -> property test: strips CLI banners & meta brackets)
            import multi_ai_bridge as mb_mod
            for prefix in ("（先按只读约束查过，推测。）", "(只读模式查过仓库)", ""):
                for body in ("我最看重零遮挡与高帧率！", "架构边界清楚才好维护～", "A" * 320):
                    raw_out = f"[cast] running...\n{prefix} {body}\n\n[接下来] 核实提示\n[会话 ID：peer:123]"
                    cleaned = mb_mod._clean_cast_output(raw_out)
                    assert "[cast]" not in cleaned and "[接下来]" not in cleaned and "[会话 ID" not in cleaned
                    assert "只读" not in cleaned and "查过" not in cleaned and "推测" not in cleaned
                    assert len(cleaned) <= 260 and len(cleaned) > 0
        finally:
            if prev_mock is None:
                os.environ.pop("LIQUID_GLASS_MOCK_ROUNDTABLE", None)
            else:
                os.environ["LIQUID_GLASS_MOCK_ROUNDTABLE"] = prev_mock
            if prev_nobridge is None:
                os.environ.pop("LIQUID_GLASS_NO_BRIDGE", None)
            else:
                os.environ["LIQUID_GLASS_NO_BRIDGE"] = prev_nobridge

        # Regression: PID ownership & stale cmd= handling in toggle_desktop_overlay
        pid_file = Path(tmpdir) / "overlay.pid"
        own_pid = os.getpid()
        prev_no_spawn_env = os.environ.pop("LIQUID_GLASS_NO_SPAWN", None)
        try:
            # Live PID must NOT be unlinked by toggle_desktop_overlay(enabled=False)
            store.save({"overlayEnabled": True, "overlayCmd": "ball", "cmdSeq": 5})
            pid_file.write_text(f"{own_pid}\n", "utf-8")
            resp_off = mcp_srv.handle_rpc(
                {"jsonrpc": "2.0", "id": 101, "method": "tools/call", "params": {"name": "toggle_desktop_overlay", "arguments": {"enabled": False}}},
                store,
                html_path,
                no_spawn=False,
            )
            assert pid_file.is_file() and pid_file.read_text("utf-8").strip() == str(own_pid), (
                "toggle_desktop_overlay(enabled=False) unlinked overlay.pid while process was still alive"
            )
            assert "cmd=" not in resp_off["result"]["content"][0]["text"]

            # Dead/stale PID SHOULD be cleaned up by toggle_desktop_overlay(enabled=False)
            dead_pid = 99999999
            if not mcp_srv._is_pid_running(dead_pid):
                pid_file.write_text(f"{dead_pid}\n", "utf-8")
                mcp_srv.toggle_overlay(store, {"enabled": False}, no_spawn=False)
                assert not pid_file.exists(), "Stale dead overlay.pid was not removed on enabled=False"

            # Already-running overlay reused cleanly & no stale cmd= appended when action omitted
            store.save({"overlayEnabled": True, "overlayCmd": "ball", "cmdSeq": 6})
            pid_file.write_text(f"{own_pid}\n", "utf-8")
            resp_reuse = mcp_srv.handle_rpc(
                {"jsonrpc": "2.0", "id": 102, "method": "tools/call", "params": {"name": "toggle_desktop_overlay", "arguments": {"enabled": True}}},
                store,
                html_path,
                no_spawn=False,
            )
            reuse_text = resp_reuse["result"]["content"][0]["text"]
            assert str(own_pid) in reuse_text, f"Expected reuse of live PID {own_pid}, got {reuse_text!r}"
            assert "cmd=" not in reuse_text, f"Stale cmd= leaked into response text: {reuse_text!r}"
        finally:
            if prev_no_spawn_env is not None:
                os.environ["LIQUID_GLASS_NO_SPAWN"] = prev_no_spawn_env


def verify_desktop_overlay():
    proc = subprocess.run(
        [sys.executable, str(PDIR / "server" / "desktop_overlay.py"), "--self-test"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    assert "PASS:" in proc.stdout, f"Unexpected desktop_overlay self-test output: {proc.stdout!r}"
    assert "cold-start overlayCmd dispatch" in proc.stdout, f"Missing cold-start overlayCmd verification: {proc.stdout!r}"
    assert "PID ownership" in proc.stdout, f"Missing PID ownership verification: {proc.stdout!r}"
    assert "window-top perching" in proc.stdout, f"Missing window-top perching verification: {proc.stdout!r}"


def main():
    verify_no_hardcoded_user_paths()

    mf = json.loads((PDIR / "plugin.json").read_text("utf-8"))
    assert set(mf) <= PKEYS and mf["name"] == "liquid-glass" and mf["version"] == "2.1.0"
    mcp_cfg = json.loads((PDIR / "mcp_config.json").read_text("utf-8"))
    assert "liquid-glass-pet" in mcp_cfg["mcpServers"]
    assert (PDIR / "THIRD_PARTY_NOTICES.md").is_file()

    n_themes, n_svgs, n_pairs, min_body, min_acc = verify_zero_overlap_themes()
    bundle_bytes = verify_bundle_and_physics()
    verify_hooks()
    verify_mcp_and_pet_properties()
    verify_desktop_overlay()

    print(
        f"PASS: Verified {n_themes} zero-overlap themes, {n_svgs} SVGs, 12 AI mascots physics tests, "
        f"docs/index.html ({bundle_bytes} bytes), lifecycle hooks, MCP App stdio server (500 fuzz states), "
        f"desktop overlay self-test & {n_pairs} unique RGB pairs "
        f"(body>={min_body:.2f}:1, accent>={min_acc:.2f}:1)"
    )


if __name__ == "__main__":
    main()
