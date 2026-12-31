import json, random, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path

PDIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PDIR / "server"))
import liquid_glass_mcp as mcp_srv  # noqa: E402

RESERVED = {
    "both": {"Default", "Catppuccin", "Everforest", "Gruvbox Material"},
    "light": {"Default Light", "Legacy Light", "One Light", "Solarized Light"},
    "dark": {"Default Dark", "Legacy Dark", "Dracula", "Monokai", "Nord", "One Dark Pro", "Solarized Dark", "Tokyo Night", "Vesper"},
}
CORE = {"background", "foreground", "primary", "primaryForeground", "codeForeground"}
EXTRA = {"sidebar", "card", "homeGlow", "border", "cardBorder", "link", "success", "warning", "error", "sidebarStrong", "cardStrong", "borderStrong", "cardBorderStrong"}
SYNTAX = {"comment", "punctuation", "property", "deleted", "inserted", "tag", "constant", "number", "string", "attrName", "builtin", "operator", "variable", "attrValue", "keyword", "function", "className", "regex"}
PKEYS = {"name", "description", "logo", "suggestedPrompts", "displayName", "version", "author", "homepage", "repository", "disabled"}
LUT = tuple((c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in range(256))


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
    return (round(fg[0] * a + bg[0] * inv), round(fg[1] * a + bg[1] * inv), round(fg[2] * a + bg[2] * inv))


def cr_fast(c1, c2, lcache={}):
    l1 = lcache[c1] if c1 in lcache else lcache.setdefault(c1, 0.2126 * LUT[c1[0]] + 0.7152 * LUT[c1[1]] + 0.0722 * LUT[c1[2]])
    l2 = lcache[c2] if c2 in lcache else lcache.setdefault(c2, 0.2126 * LUT[c2[0]] + 0.7152 * LUT[c2[1]] + 0.0722 * LUT[c2[2]])
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def check_svg(p: Path, bg, op=1.0):
    raw = p.read_bytes()
    assert len(raw) <= 524288, f"{p.name} exceeds 512 KiB"
    txt = raw.decode("utf-8")
    assert "<!DOCTYPE" not in txt.upper() and "<script" not in txt.lower()
    assert not [u for u in re.findall(r"https?://[^\s\"'>]+", txt) if u != "http://www.w3.org/2000/svg"]
    root = ET.fromstring(txt)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    if "@keyframes" in txt:
        assert "prefers-reduced-motion: reduce" in txt
        assert not [a for f in root.findall(".//{http://www.w3.org/2000/svg}filter") for a in f.iter("{http://www.w3.org/2000/svg}animate")]
    defs = {el.attrib["id"] for d in root.findall(".//{http://www.w3.org/2000/svg}defs") for el in d.iter() if "id" in el.attrib}
    refs = set(re.findall(r"url\(#([A-Za-z0-9_-]+)\)", txt))
    assert defs == refs, f"{p.name} defs mismatch: {defs ^ refs}"
    out = {bg}
    for el in root.iter():
        sc = el.attrib.get("stop-color") or el.attrib.get("fill")
        if sc and sc.startswith("#"):
            r, g, b, a = phex(sc)
            sop = float(el.attrib.get("stop-opacity", el.attrib.get("fill-opacity", el.attrib.get("opacity", "1"))))
            out.add(blend((r, g, b, min(1.0, a * sop * op)), bg))
    return out, root


def verify_mcp_and_pet_properties():
    # Property test sanitize_state & apply_action across 500 fuzz inputs
    rng = random.Random(42)
    bad_vals = [None, "", "nan", -9999, 9999999, [], {}, 0, 50.7, "neko", "jelly", "droplet", "dragon"]
    for _ in range(500):
        fuzz = {
            "name": rng.choice(["", "   ", "Mochi", "A" * 80, None, 123]),
            "species": rng.choice(bad_vals),
            "energy": rng.choice(bad_vals),
            "affection": rng.choice(bad_vals),
            "xp": rng.choice(bad_vals),
            "refraction": rng.choice(bad_vals),
            "blur": rng.choice(bad_vals),
            "dispersion": rng.choice(bad_vals),
            "speed": rng.choice(bad_vals),
        }
        s = mcp_srv.sanitize_state(fuzz)
        assert s["species"] in {"neko", "jelly", "droplet"}
        assert 0 <= s["energy"] <= 100 and 0 <= s["affection"] <= 100
        assert s["level"] >= 1 and 0 <= s["refraction"] <= 60 and 0 <= s["blur"] <= 32
        for act in ("open", "feed", "pet", "play", "invalid"):
            s2 = mcp_srv.apply_action(s, {"action": act, "species": rng.choice(["neko", "bad"])})
            assert 0 <= s2["energy"] <= 100 and 0 <= s2["affection"] <= 100 and s2["level"] >= 1

    # End-to-end stdio JSON-RPC test of MCP App server
    with tempfile.TemporaryDirectory() as tmpdir:
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "ui://liquid-glass/studio.html"}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "open_liquid_glass_pet", "arguments": {"action": "feed", "species": "jelly"}}},
        ]
        payload = "\n".join(json.dumps(r) for r in reqs) + "\n"
        proc = subprocess.run(
            [sys.executable, str(PDIR / "server" / "liquid_glass_mcp.py"), "--data-dir", tmpdir],
            input=payload.encode("utf-8"),
            capture_output=True,
            timeout=10,
            check=True,
        )
        lines = [json.loads(line) for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]
        assert len(lines) == 5, f"Expected 5 responses, got {len(lines)}"
        res_read = lines[2]["result"]["contents"][0]
        assert res_read["mimeType"] == "text/html;profile=mcp-app"
        assert "liquidGlassKernel" in res_read["text"] and len(res_read["text"]) < 10 * 1024 * 1024
        tools = {t["name"]: t for t in lines[3]["result"]["tools"]}
        assert tools["open_liquid_glass_pet"]["_meta"]["ui"]["resourceUri"] == "ui://liquid-glass/studio.html"
        eps = {e["type"] for e in tools["open_liquid_glass_pet"]["_meta"]["com.google.antigravity/ui"]["entrypoints"]}
        assert eps == {"aux_pane", "global"}
        st = lines[4]["result"]["structuredContent"]
        assert st["species"] == "jelly" and st["energy"] == 100 and (Path(tmpdir) / "pet_state.json").is_file()


def main():
    mf = json.loads((PDIR / "plugin.json").read_text("utf-8"))
    assert set(mf) <= PKEYS and mf["name"] == "liquid-glass"
    mcp_cfg = json.loads((PDIR / "mcp_config.json").read_text("utf-8"))
    assert "liquid-glass-pet" in mcp_cfg["mcpServers"]
    check_svg((PDIR / mf["logo"]).resolve(), (7, 11, 20))

    # Ensure Home & Chat wallpapers include animated Mochi pet groups
    for pet_svg in ("home-dark.svg", "home-light.svg", "chat-dark.svg", "chat-light.svg"):
        txt = (PDIR / "assets" / pet_svg).read_text("utf-8")
        assert ("pet-bob" in txt or "corner-pet" in txt), f"{pet_svg} missing animated pet layer"

    tfiles = sorted((PDIR / "themes").glob("*.json"))
    assert 1 <= len(tfiles) <= 32
    ids, mlabels, unique_pairs = set(), set(), set()
    for tf in tfiles:
        raw = tf.read_bytes()
        assert len(raw) <= 65536
        d = json.loads(raw.decode("utf-8"))
        tid, lbl, mode = d.get("id", tf.stem), d.get("label", tf.stem), d.get("mode", "dark").lower()
        assert tid not in ids and (mode, lbl) not in mlabels and lbl not in (RESERVED["both"] | RESERVED[mode])
        ids.add(tid)
        mlabels.add((mode, lbl))
        s = d["seeds"]
        assert CORE <= set(s) <= (CORE | EXTRA)
        assert all(re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s[k]) for k in CORE)
        bg = phex(s["background"])[:3]
        chat_bg, wps = {bg}, d.get("wallpapers", {})
        for wk, wc in wps.items():
            assert wk in {"home", "chat", "chatColumn"} and 0 < wc.get("opacity", 1) <= 1
            wp = (PDIR / wc["src"]).resolve()
            assert PDIR.resolve() in wp.parents and wp.is_file()
            smps, _ = check_svg(wp, bg, wc.get("opacity", 1))
            if wk == "chat":
                chat_bg |= smps
        backdrops = set(chat_bg)
        if "chatColumn" in wps:
            cc = wps["chatColumn"]
            _, croot = check_svg((PDIR / cc["src"]).resolve(), bg, cc.get("opacity", 1))
            cstops = [
                (r, g, b, min(1.0, a * float(st.attrib.get("stop-opacity", "1")) * cc.get("opacity", 1)))
                for g in croot.findall(".//{http://www.w3.org/2000/svg}linearGradient")
                if g.attrib.get("id") in {"columnGlass", "columnCrystal"}
                for st in g
                if 2 <= float(st.attrib["offset"].rstrip("%")) <= 98
                for r, g, b, a in [phex(st.attrib["stop-color"])]
            ]
            backdrops = {blend(cs, cb) for cb in chat_bg for cs in cstops}
        code_tint = (255, 255, 255, 0.04) if mode == "dark" else (0, 0, 0, 0.04)
        surfs = {
            sf
            for b in backdrops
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

    for c1, c2, thr in unique_pairs:
        cr = cr_fast(c1, c2)
        assert cr >= thr, f"WCAG contrast fail: {c1} vs {c2} = {cr:.2f} < {thr}"

    verify_mcp_and_pet_properties()
    min_body = min(cr_fast(a, b) for a, b, t in unique_pairs if t == 4.5)
    min_acc = min(cr_fast(a, b) for a, b, t in unique_pairs if t == 3.0)
    print(f"PASS: Verified {len(tfiles)} themes, 7 SVGs (with animated pet), MCP App stdio server & 500 fuzz states across {len(unique_pairs)} unique RGB pairs (body>={min_body:.2f}:1, accent>={min_acc:.2f}:1)")


if __name__ == "__main__":
    main()
