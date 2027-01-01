#!/usr/bin/env python3
"""Native Windows full-screen click-through transparent AI mascot desktop overlay.

Uses pure tkinter + Pillow + ctypes Win32 API (zero extra pip installs).
Supports headless rendering verification via `--self-test`.
"""
import argparse
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_SERVER_DIR = Path(__file__).resolve().parent
if str(_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(_SERVER_DIR))

from liquid_glass_mcp import (  # noqa: E402
    AI_MASCOT_LABELS,
    AI_MASCOT_SET,
    OVERLAY_ACTION_SET,
    PetStore,
)

CHROMA_RGB = (1, 2, 3)
CHROMA_SAFE_RGB = (1, 2, 4)
CHROMA_HEX = "#010203"
ALPHA_THRESHOLD = 96

ALL_STATES = ("idle", "walk", "run", "think", "code", "celebrate", "sleep", "fall", "with_ball")
MASCOT_ORDER = (
    "deepseek", "claude", "gemini", "openai", "grok", "kimi",
    "qwen", "openclaw", "glm", "minimax", "doubao", "copilot",
)
AI_MASCOT_CATCHPHRASES = {
    "deepseek": {"idle": "咕噜咕噜～推演中", "pet": "大肥鱼摇尾巴啦～"},
    "claude": {"idle": "Clawd 已就位！", "pet": "小钳子害羞晃两下"},
    "gemini": {"idle": "星轨对齐，出发！", "pet": "星环发出微光～"},
    "openai": {"idle": "六瓣花低速巡航", "pet": "轻轻转圈致意"},
    "grok": {"idle": "引力稳定，直击本质", "pet": "星环微闪了一下"},
    "kimi": {"idle": "长记忆守夜陪伴", "pet": "月光变得更柔和啦"},
    "qwen": {"idle": "星立方折面微闪", "pet": "晶面流过紫蓝光泽"},
    "openclaw": {"idle": "双钳咔咔，开工！", "pet": "虾须开心地卷起来"},
    "glm": {"idle": "菱晶校准清澈透亮", "pet": "发出清脆晶鸣声"},
    "minimax": {"idle": "音浪起伏节奏刚好", "pet": "跳出暖呼呼的和弦"},
    "doubao": {"idle": "戴好耳机随时聊！", "pet": "圆鼓鼓笑眯了眼～"},
    "copilot": {"idle": "副驾护目镜就绪", "pet": "镜片泛起翠绿高光"},
}

_ACTIVITY_TO_POSE = {
    "idle": "idle",
    "thinking": "think",
    "coding": "code",
    "celebrating": "celebrate",
    "resting": "sleep",
}

_STATE_ALIAS = {
    "sleeping": "sleep",
    "resting": "sleep",
    "lie": "sleep",
    "thinking": "think",
    "alert": "think",
    "coding": "code",
    "celebrating": "celebrate",
    "swipe": "celebrate",
    "jump": "fall",
    "wallclimb": "walk",
}

_OCTANTS = 4


def _norm_state(state: str) -> str:
    st = _STATE_ALIAS.get(state, state)
    return st if st in ALL_STATES else "idle"


def _hex_rgba(hx: str, a: int = 255) -> tuple[int, int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _clamp_box(x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def _four_point_star(cx: float, cy: float, r_out: float, r_in: float, rot: float = 0.0) -> list[tuple[float, float]]:
    pts = []
    for i in range(16):
        a = rot + (i * math.pi) / 8.0
        # Smooth superellipse-like diamond spike curve
        c, s = math.cos(a), math.sin(a)
        mod = i % 4
        r = r_out if mod == 0 else (r_in if mod == 2 else (r_out * 0.42 + r_in * 0.58))
        pts.append((cx + c * r, cy + s * r))
    return pts


def _hex_points(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
    return [
        (cx + math.cos(-math.pi / 2 + i * math.pi / 3) * r,
         cy + math.sin(-math.pi / 2 + i * math.pi / 3) * r)
        for i in range(6)
    ]


def _draw_eyes(d: ImageDraw.ImageDraw, lx: float, rx: float, y: float, s: float, st: str, fidx: int,
               color=(11, 18, 32, 255), glint=(255, 255, 255, 255)) -> None:
    lw = max(2, round(s * 0.042))
    blink = st not in ("sleep", "fall", "celebrate") and (fidx % 4 == 3) and st == "idle"
    for ex in (lx, rx):
        if st == "sleep":
            d.arc(_clamp_box(ex - s * 0.055, y - s * 0.03, ex + s * 0.055, y + s * 0.05), 15, 165, fill=color, width=lw)
        elif st == "celebrate":
            d.arc(_clamp_box(ex - s * 0.055, y - s * 0.04, ex + s * 0.055, y + s * 0.05), 200, 340, fill=color, width=lw)
        elif blink:
            d.line([(ex - s * 0.048, y), (ex + s * 0.048, y)], fill=color, width=lw)
        elif st == "fall":
            r = s * 0.056
            d.ellipse([ex - r, y - r, ex + r, y + r], fill=color)
            gr = s * 0.022
            d.ellipse([ex - s * 0.018 - gr, y - s * 0.018 - gr, ex - s * 0.018 + gr, y - s * 0.018 + gr], fill=glint)
        else:
            ox = s * 0.015 if st == "think" else (math.sin(fidx * 1.6) * s * 0.012 if st == "code" else 0.0)
            oy = -s * 0.014 if st == "think" else 0.0
            rx_e = s * 0.046
            ry_e = s * 0.046 if st == "code" else s * 0.058
            d.ellipse([ex + ox - rx_e, y + oy - ry_e, ex + ox + rx_e, y + oy + ry_e], fill=color)
            gr = s * 0.019
            d.ellipse([ex + ox - s * 0.016 - gr, y + oy - s * 0.02 - gr, ex + ox - s * 0.016 + gr, y + oy - s * 0.02 + gr], fill=glint)


def _draw_blush(d: ImageDraw.ImageDraw, lx: float, rx: float, y: float, s: float,
                color=(255, 132, 186, 150)) -> None:
    rw, rh = s * 0.052, s * 0.026
    for bx in (lx, rx):
        d.ellipse([bx - rw, y - rh, bx + rw, y + rh], fill=color)


def _draw_smile(d: ImageDraw.ImageDraw, cx: float, y: float, s: float, st: str, color=(11, 18, 32, 255)) -> None:
    lw = max(2, round(s * 0.03))
    if st == "fall":
        r = s * 0.03
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=color)
    elif st in ("celebrate", "with_ball"):
        d.arc(_clamp_box(cx - s * 0.055, y - s * 0.05, cx + s * 0.055, y + s * 0.045), 15, 165, fill=color, width=lw)
    elif st == "think":
        d.line([(cx - s * 0.03, y + s * 0.01), (cx + s * 0.03, y - s * 0.006)], fill=color, width=lw)
    elif st != "sleep":
        d.arc(_clamp_box(cx - s * 0.04, y - s * 0.035, cx + s * 0.04, y + s * 0.032), 20, 160, fill=color, width=lw)


def _draw_deepseek(d, cx, cy, s, st, t):
    # Bubbles rising above spout
    n_bub = 3 if st in ("celebrate", "code") else (2 if st == "think" else 1)
    for i in range(n_bub):
        ph = (t * 0.8 + i * 0.35) % 1.0
        bx = cx + s * (-0.04 + math.sin(ph * 6.0 + i) * 0.06 + (i - 0.5) * 0.05)
        by = cy - s * (0.31 + ph * 0.14)
        br = s * (0.032 + (1.0 - ph) * 0.022)
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(186, 230, 253, 215), outline=(255, 255, 255, 255), width=max(1, round(s * 0.016)))

    # Wagging tail fin
    tw = math.sin(t * (10.0 if st in ("run", "celebrate") else 4.0)) * s * 0.055
    tail_pts = [
        (cx - s * 0.30, cy + s * 0.01),
        (cx - s * 0.45, cy - s * 0.14 + tw),
        (cx - s * 0.40, cy + tw * 0.5),
        (cx - s * 0.45, cy + s * 0.14 + tw),
    ]
    d.polygon(tail_pts, fill=_hex_rgba("#3B57E8"))

    # Plump whale body
    d.ellipse([cx - s * 0.36, cy - s * 0.27, cx + s * 0.36, cy + s * 0.27],
              fill=_hex_rgba("#4D6BFE"), outline=(224, 242, 254, 230), width=max(2, round(s * 0.022)))
    # Top lighter dome highlight
    d.ellipse([cx - s * 0.24, cy - s * 0.22, cx + s * 0.16, cy - s * 0.07], fill=(124, 154, 255, 200))
    # Soft belly
    d.ellipse([cx - s * 0.14, cy + s * 0.03, cx + s * 0.30, cy + s * 0.24], fill=(236, 244, 255, 245))
    # Flipper
    fw = math.sin(t * 5.0) * s * 0.025
    d.ellipse([cx - s * 0.16, cy + s * 0.09 + fw, cx + s * 0.01, cy + s * 0.21 + fw], fill=_hex_rgba("#3E5BF0"))
    # Specular sheen
    d.ellipse([cx - s * 0.18, cy - s * 0.20, cx + s * 0.04, cy - s * 0.12], fill=(255, 255, 255, 165))
    _draw_blush(d, cx + s * 0.03, cx + s * 0.25, cy + s * 0.04, s)
    _draw_eyes(d, cx + s * 0.09, cx + s * 0.22, cy - s * 0.03, s, st, int(round(t * 2)), (10, 20, 50, 255))
    _draw_smile(d, cx + s * 0.16, cy + s * 0.06, s, st, (10, 20, 50, 255))


def _draw_claude(d, cx, cy, s, st, t):
    p = s / 16.0
    step = math.sin(t * (14.0 if st == "run" else 8.0)) if st in ("walk", "run") else 0.0
    wave = math.sin(t * 9.0) * p * 0.9 if st in ("celebrate", "code") else math.sin(t * 3.0) * p * 0.3

    # 4 stubby pixel legs
    for i, lx in enumerate((-5.2, -2.4, 0.8, 3.6)):
        off = (step if i % 2 == 0 else -step) * p * 0.9
        d.rounded_rectangle([cx + lx * p, cy + 3.2 * p + off, cx + (lx + 1.8) * p, cy + 6.0 * p + off],
                            radius=p * 0.35, fill=_hex_rgba("#BA5C3D"))

    # Waving pixel claws
    d.rounded_rectangle([cx - 7.8 * p, cy - 1.8 * p - wave, cx - 5.4 * p, cy + 0.8 * p - wave],
                        radius=p * 0.35, fill=_hex_rgba("#D97757"))
    d.rounded_rectangle([cx + 5.4 * p, cy - 1.8 * p + wave, cx + 7.8 * p, cy + 0.8 * p + wave],
                        radius=p * 0.35, fill=_hex_rgba("#D97757"))
    d.rounded_rectangle([cx - 8.1 * p, cy - 3.3 * p - wave, cx - 6.6 * p, cy - 1.6 * p - wave],
                        radius=p * 0.25, fill=_hex_rgba("#EA8F6F"))
    d.rounded_rectangle([cx + 6.6 * p, cy - 3.3 * p + wave, cx + 8.1 * p, cy - 1.6 * p + wave],
                        radius=p * 0.25, fill=_hex_rgba("#EA8F6F"))

    # Boxy terracotta Clawd torso
    d.rounded_rectangle([cx - 5.8 * p, cy - 4.6 * p, cx + 5.8 * p, cy + 4.0 * p],
                        radius=p * 1.0, fill=_hex_rgba("#D97757"),
                        outline=(255, 232, 218, 220), width=max(2, round(p * 0.35)))
    d.rounded_rectangle([cx - 4.4 * p, cy - 3.9 * p, cx + 4.4 * p, cy - 2.3 * p],
                        radius=p * 0.4, fill=(255, 240, 230, 145))

    # Iconic dark rectangular pixel eyes
    eye_col = (30, 20, 16, 255)
    if st == "sleep":
        for ex in (-3.5, 1.7):
            d.rounded_rectangle([cx + ex * p, cy - 0.8 * p, cx + (ex + 2.0) * p, cy - 0.05 * p], radius=p * 0.2, fill=eye_col)
    elif st == "celebrate":
        for ex in (-3.5, 1.7):
            d.rounded_rectangle([cx + ex * p, cy - 1.8 * p, cx + (ex + 1.9) * p, cy - 0.5 * p], radius=p * 0.25, fill=eye_col)
    else:
        for ex in (-3.4, 1.6):
            d.rounded_rectangle([cx + ex * p, cy - 1.9 * p, cx + (ex + 1.9) * p, cy + 0.45 * p], radius=p * 0.25, fill=eye_col)
            d.rectangle([cx + (ex + 0.3) * p, cy - 1.55 * p, cx + (ex + 0.95) * p, cy - 0.85 * p], fill=(255, 255, 255, 240))
    _draw_blush(d, cx - 3.6 * p, cx + 3.6 * p, cy + 1.5 * p, s, (255, 214, 198, 175))


def _draw_gemini(d, cx, cy, s, st, t):
    # Back prism halo arc
    d.arc([cx - s * 0.43, cy - s * 0.14, cx + s * 0.43, cy + s * 0.14], 180, 360, fill=(186, 230, 253, 210), width=max(2, round(s * 0.032)))
    # Outer aura & layered prismatic 4-point star
    d.polygon(_four_point_star(cx, cy, s * 0.41, s * 0.16), fill=_hex_rgba("#4285F4"), outline=(255, 255, 255, 245))
    d.polygon(_four_point_star(cx + s * 0.03, cy + s * 0.03, s * 0.33, s * 0.13), fill=_hex_rgba("#9B72CB"))
    d.polygon(_four_point_star(cx + s * 0.05, cy + s * 0.05, s * 0.22, s * 0.09), fill=_hex_rgba("#D96570"))
    d.polygon(_four_point_star(cx - s * 0.02, cy - s * 0.02, s * 0.18, s * 0.08), fill=(255, 255, 255, 130))
    # Front halo & orbiting spark
    d.arc([cx - s * 0.43, cy - s * 0.14, cx + s * 0.43, cy + s * 0.14], 0, 180, fill=(255, 255, 255, 235), width=max(2, round(s * 0.03)))
    ang = t * (3.6 if st in ("code", "think") else 1.8)
    sx, sy = cx + math.cos(ang) * s * 0.42, cy + math.sin(ang) * s * 0.14
    sr = s * 0.045
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 255, 255, 255))
    _draw_blush(d, cx - s * 0.10, cx + s * 0.10, cy + s * 0.06, s * 0.85, (255, 200, 224, 190))
    _draw_eyes(d, cx - s * 0.072, cx + s * 0.072, cy - s * 0.015, s * 0.88, st, int(round(t * 2)), (12, 21, 46, 255))
    _draw_smile(d, cx, cy + s * 0.06, s * 0.82, st, (12, 21, 46, 255))


def _draw_openai(d, cx, cy, s, st, t):
    rot = t * (3.0 if st == "code" else (2.0 if st == "think" else 0.7))
    lw = max(3, round(s * 0.075))
    for i in range(6):
        a = rot + i * (math.pi / 3.0)
        px = cx + math.cos(a) * s * 0.21
        py = cy + math.sin(a) * s * 0.21
        pr = s * 0.155
        col = _hex_rgba("#34D399" if i % 2 == 0 else "#10A37F")
        d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=col, width=lw)
    d.ellipse([cx - s * 0.21, cy - s * 0.21, cx + s * 0.21, cy + s * 0.21],
              fill=_hex_rgba("#10A37F"), outline=(236, 253, 245, 240), width=max(2, round(s * 0.025)))
    d.ellipse([cx - s * 0.12, cy - s * 0.14, cx + s * 0.06, cy - s * 0.02], fill=(209, 250, 229, 175))
    _draw_blush(d, cx - s * 0.095, cx + s * 0.095, cy + s * 0.055, s * 0.75, (255, 160, 190, 150))
    _draw_eyes(d, cx - s * 0.068, cx + s * 0.068, cy - s * 0.02, s * 0.84, st, int(round(t * 2)), (5, 46, 36, 255))
    _draw_smile(d, cx, cy + s * 0.05, s * 0.8, st, (5, 46, 36, 255))


def _draw_grok(d, cx, cy, s, st, t):
    # Diagonal accretion ring back
    d.line([(cx - s * 0.42, cy + s * 0.22), (cx + s * 0.42, cy - s * 0.22)],
           fill=(56, 189, 248, 220), width=max(3, round(s * 0.06)))
    # Obsidian singularity orb
    d.ellipse([cx - s * 0.30, cy - s * 0.30, cx + s * 0.30, cy + s * 0.30],
              fill=_hex_rgba("#0F172A"), outline=(226, 232, 240, 255), width=max(2, round(s * 0.032)))
    d.ellipse([cx - s * 0.18, cy - s * 0.22, cx + s * 0.02, cy - s * 0.08], fill=(71, 85, 105, 180))
    # Front luminous slash ring
    d.arc([cx - s * 0.44, cy - s * 0.14, cx + s * 0.44, cy + s * 0.14], 0, 175, fill=_hex_rgba("#38BDF8"), width=max(3, round(s * 0.05)))
    pa = t * (4.5 if st == "code" else 2.2)
    px, py = cx + math.cos(pa) * s * 0.43, cy + math.sin(pa) * s * 0.13
    pr = s * 0.042
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(248, 250, 252, 255))
    _draw_eyes(d, cx - s * 0.09, cx + s * 0.09, cy - s * 0.035, s * 0.9, st, int(round(t * 2)), (56, 189, 248, 255), (255, 255, 255, 255))


def _draw_kimi(d, cx, cy, s, st, t):
    # Outer blue crescent disc + inner cutout built from polygon for crisp RGBA transparency
    pts = []
    for i in range(25):
        a = math.radians(40 + i * (280.0 / 24.0))
        pts.append((cx + math.cos(a) * s * 0.34, cy + math.sin(a) * s * 0.34))
    for i in range(17):
        a = math.radians(300 - i * (240.0 / 16.0))
        pts.append((cx + s * 0.13 + math.cos(a) * s * 0.23, cy + math.sin(a) * s * 0.23))
    d.polygon(pts, fill=_hex_rgba("#3B82F6"), outline=(224, 242, 254, 240))
    d.ellipse([cx - s * 0.26, cy - s * 0.22, cx - s * 0.08, cy - s * 0.04], fill=(147, 197, 253, 190))
    # Companion golden star
    sa = t * 1.9
    sx, sy = cx + s * 0.21 + math.cos(sa) * s * 0.06, cy - s * 0.04 + math.sin(sa) * s * 0.09
    d.polygon(_four_point_star(sx, sy, s * 0.11, s * 0.04, t * 0.8), fill=_hex_rgba("#FDE68A"), outline=(255, 255, 255, 220))
    _draw_blush(d, cx - s * 0.22, cx - s * 0.08, cy + s * 0.08, s * 0.68, (191, 219, 254, 185))
    _draw_eyes(d, cx - s * 0.22, cx - s * 0.10, cy - s * 0.01, s * 0.74, st, int(round(t * 2)), (12, 26, 66, 255))
    _draw_smile(d, cx - s * 0.16, cy + s * 0.08, s * 0.68, st, (12, 26, 66, 255))


def _draw_qwen(d, cx, cy, s, st, t):
    r = s * 0.35
    d.polygon(_hex_points(cx, cy, r), fill=_hex_rgba("#6366F1"), outline=(237, 233, 254, 245))
    # Top bright aurora facet
    top = [
        (cx, cy - r),
        (cx + math.cos(math.pi / 6) * r, cy - math.sin(math.pi / 6) * r),
        (cx, cy),
        (cx - math.cos(math.pi / 6) * r, cy - math.sin(math.pi / 6) * r),
    ]
    d.polygon(top, fill=_hex_rgba("#A855F7"))
    # Deep right facet
    right = [
        (cx, cy),
        (cx + math.cos(math.pi / 6) * r, cy - math.sin(math.pi / 6) * r),
        (cx + math.cos(math.pi / 6) * r, cy + math.sin(math.pi / 6) * r),
        (cx, cy + r),
    ]
    d.polygon(right, fill=_hex_rgba("#4338CA"))
    d.polygon(_four_point_star(cx + s * 0.32, cy - s * 0.26, s * 0.085, s * 0.028), fill=_hex_rgba("#F0ABFC"))
    _draw_blush(d, cx - s * 0.13, cx + s * 0.13, cy + s * 0.08, s * 0.85, (240, 171, 252, 165))
    _draw_eyes(d, cx - s * 0.092, cx + s * 0.092, cy + s * 0.005, s * 0.9, st, int(round(t * 2)), (255, 255, 255, 255), (59, 7, 100, 255))
    _draw_smile(d, cx, cy + s * 0.095, s * 0.82, st, (255, 255, 255, 255))


def _draw_openclaw(d, cx, cy, s, st, t):
    snip = math.sin(t * (9.0 if st in ("code", "celebrate") else 3.2)) * s * 0.05
    lw = max(2, round(s * 0.032))
    # Antennae
    for side in (-1, 1):
        d.line([(cx + side * s * 0.09, cy - s * 0.22), (cx + side * s * 0.25, cy - s * 0.40)], fill=_hex_rgba("#FB923C"), width=lw)
        d.line([(cx + side * s * 0.25, cy - s * 0.40), (cx + side * s * 0.36, cy - s * 0.34 + snip * 0.3)], fill=_hex_rgba("#F97316"), width=lw)
    # Twin pincer claws
    for side in (-1, 1):
        px = cx + side * s * 0.34
        py = cy - s * 0.08 - side * snip * 0.4
        pr = s * 0.13
        d.pieslice([px - pr, py - pr, px + pr, py + pr], start=(20 if side > 0 else 200), end=(310 if side > 0 else 130),
                   fill=_hex_rgba("#EF4444"), outline=(255, 237, 213, 230), width=max(1, round(s * 0.02)))
    # Segmented tail & body
    d.rounded_rectangle([cx - s * 0.16, cy + s * 0.17, cx + s * 0.16, cy + s * 0.32], radius=s * 0.07, fill=_hex_rgba("#DC2626"))
    d.rounded_rectangle([cx - s * 0.26, cy - s * 0.25, cx + s * 0.26, cy + s * 0.23],
                        radius=s * 0.20, fill=_hex_rgba("#F97316"),
                        outline=(255, 237, 213, 235), width=max(2, round(s * 0.024)))
    d.ellipse([cx - s * 0.16, cy - s * 0.20, cx + s * 0.08, cy - s * 0.09], fill=(253, 186, 116, 190))
    _draw_blush(d, cx - s * 0.13, cx + s * 0.13, cy + s * 0.05, s * 0.85, (254, 215, 170, 185))
    _draw_eyes(d, cx - s * 0.09, cx + s * 0.09, cy - s * 0.04, s * 0.9, st, int(round(t * 2)), (42, 10, 8, 255))
    _draw_smile(d, cx, cy + s * 0.06, s * 0.82, st, (42, 10, 8, 255))


def _draw_glm(d, cx, cy, s, st, t):
    # Orbiting cyan shard dots
    for i in range(2):
        a = t * 1.9 + i * math.pi
        sx, sy = cx + math.cos(a) * s * 0.42, cy + math.sin(a) * s * 0.15
        sr = s * 0.036
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=_hex_rgba("#67E8F9"))
    # Faceted diamond prism
    diamond = [(cx, cy - s * 0.39), (cx + s * 0.35, cy), (cx, cy + s * 0.37), (cx - s * 0.35, cy)]
    d.polygon(diamond, fill=_hex_rgba("#06B6D4"), outline=(236, 254, 255, 245))
    d.polygon([(cx, cy - s * 0.37), (cx + s * 0.16, cy), (cx, cy - s * 0.07), (cx - s * 0.16, cy)], fill=(59, 130, 246, 155))
    d.polygon([(cx, cy - s * 0.36), (cx + s * 0.10, cy - s * 0.08), (cx - s * 0.10, cy - s * 0.08)], fill=(255, 255, 255, 110))
    _draw_blush(d, cx - s * 0.12, cx + s * 0.12, cy + s * 0.07, s * 0.8, (165, 243, 252, 180))
    _draw_eyes(d, cx - s * 0.085, cx + s * 0.085, cy - s * 0.01, s * 0.86, st, int(round(t * 2)), (8, 47, 73, 255))
    _draw_smile(d, cx, cy + s * 0.075, s * 0.82, st, (8, 47, 73, 255))


def _draw_minimax(d, cx, cy, s, st, t):
    amp = 0.45 if st == "sleep" else (1.25 if st in ("code", "celebrate") else 0.9)
    for i in range(-2, 3):
        wave = 0.55 + 0.45 * math.sin(t * 7.5 + i * 1.15)
        bh = s * (0.19 + (0.17 if i == 0 else (0.12 if abs(i) == 1 else 0.06))) * (0.65 + wave * 0.4 * amp)
        bx = cx + i * s * 0.132
        d.rounded_rectangle([bx - s * 0.042, cy - s * 0.12 - bh * 0.65, bx + s * 0.042, cy - s * 0.12 + bh * 0.35],
                            radius=s * 0.04, fill=_hex_rgba("#F43F5E" if i % 2 == 0 else "#FB7185"))
    d.ellipse([cx - s * 0.31, cy - s * 0.20, cx + s * 0.31, cy + s * 0.30],
              fill=_hex_rgba("#FB7185"), outline=(255, 228, 230, 240), width=max(2, round(s * 0.024)))
    d.ellipse([cx - s * 0.16, cy - s * 0.15, cx + s * 0.06, cy - s * 0.05], fill=(253, 164, 175, 200))
    _draw_blush(d, cx - s * 0.13, cx + s * 0.13, cy + s * 0.11, s * 0.82, (255, 241, 242, 180))
    _draw_eyes(d, cx - s * 0.09, cx + s * 0.09, cy + s * 0.03, s * 0.88, st, int(round(t * 2)), (76, 5, 25, 255))
    _draw_smile(d, cx, cy + s * 0.115, s * 0.82, st, (76, 5, 25, 255))


def _draw_doubao(d, cx, cy, s, st, t):
    # Top hair-drop
    d.ellipse([cx - s * 0.04, cy - s * 0.38, cx + s * 0.08, cy - s * 0.22], fill=_hex_rgba("#0EA5E9"))
    # Headset band
    d.arc([cx - s * 0.34, cy - s * 0.34, cx + s * 0.34, cy + s * 0.30], 190, 350, fill=_hex_rgba("#E0F2FE"), width=max(3, round(s * 0.052)))
    # Ear-cups
    for side in (-1, 1):
        ex = cx + side * s * 0.31
        d.rounded_rectangle([ex - s * 0.06, cy - s * 0.10, ex + s * 0.06, cy + s * 0.12],
                            radius=s * 0.05, fill=(255, 255, 255, 255), outline=_hex_rgba("#0284C7"), width=max(2, round(s * 0.024)))
    # Round sky-blue bean body
    d.ellipse([cx - s * 0.30, cy - s * 0.29, cx + s * 0.30, cy + s * 0.31],
              fill=_hex_rgba("#38BDF8"), outline=(255, 255, 255, 240), width=max(2, round(s * 0.025)))
    d.ellipse([cx - s * 0.20, cy - s * 0.21, cx + s * 0.04, cy - s * 0.08], fill=(186, 230, 253, 210))
    _draw_blush(d, cx - s * 0.14, cx + s * 0.14, cy + s * 0.075, s * 0.88, (255, 143, 171, 175))
    _draw_eyes(d, cx - s * 0.095, cx + s * 0.095, cy - s * 0.015, s * 0.94, st, int(round(t * 2)), (8, 47, 73, 255))
    _draw_smile(d, cx, cy + s * 0.075, s * 0.88, st, (8, 47, 73, 255))


def _draw_copilot(d, cx, cy, s, st, t):
    # Antenna
    d.line([(cx, cy - s * 0.26), (cx, cy - s * 0.37)], fill=_hex_rgba("#22C55E"), width=max(2, round(s * 0.032)))
    d.ellipse([cx - s * 0.042, cy - s * 0.43, cx + s * 0.042, cy - s * 0.345], fill=_hex_rgba("#58A6FF"))
    # Side ear bolts
    for side in (-1, 1):
        ex = cx + side * s * 0.31
        d.rounded_rectangle([ex - s * 0.05, cy - s * 0.07, ex + s * 0.05, cy + s * 0.10], radius=s * 0.04, fill=_hex_rgba("#1E293B"))
    # Emerald helmet head
    d.rounded_rectangle([cx - s * 0.29, cy - s * 0.26, cx + s * 0.29, cy + s * 0.25],
                        radius=s * 0.20, fill=_hex_rgba("#22C55E"), outline=(220, 252, 231, 240), width=max(2, round(s * 0.025)))
    # Dual-lens aviator visor frame
    d.rounded_rectangle([cx - s * 0.26, cy - s * 0.11, cx + s * 0.26, cy + s * 0.11], radius=s * 0.095, fill=_hex_rgba("#0F172A"))
    for lx in (-s * 0.115, s * 0.115):
        d.rounded_rectangle([cx + lx - s * 0.095, cy - s * 0.078, cx + lx + s * 0.095, cy + s * 0.078],
                            radius=s * 0.06, fill=_hex_rgba("#58A6FF" if lx < 0 else "#34D399"))
    _draw_eyes(d, cx - s * 0.115, cx + s * 0.115, cy, s * 0.84, st, int(round(t * 2)), (5, 25, 45, 255))
    _draw_smile(d, cx, cy + s * 0.155, s * 0.72, st, (5, 46, 22, 255))


_DRAWERS = {
    "deepseek": _draw_deepseek,
    "claude": _draw_claude,
    "gemini": _draw_gemini,
    "openai": _draw_openai,
    "grok": _draw_grok,
    "kimi": _draw_kimi,
    "qwen": _draw_qwen,
    "openclaw": _draw_openclaw,
    "glm": _draw_glm,
    "minimax": _draw_minimax,
    "doubao": _draw_doubao,
    "copilot": _draw_copilot,
}


def _draw_state_overlay(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, st: str, fidx: int) -> None:
    lw = max(2, round(s * 0.028))
    if st == "sleep":
        # Portable crisp vector "z" marks (zero font dependencies)
        fy = (fidx % 4) * s * 0.032
        for off_x, off_y, zsize in ((0.22, -0.28, 0.075), (0.33, -0.39, 0.055)):
            zx, zy = cx + s * off_x, cy + s * off_y - fy
            zw = s * zsize
            col = (186, 230, 253, 255)
            d.line([(zx - zw, zy - zw), (zx + zw, zy - zw), (zx - zw, zy + zw), (zx + zw, zy + zw)], fill=col, width=lw)
    elif st == "think":
        for i in range(3):
            a = fidx * 1.1 + i * (2 * math.pi / 3)
            dx, dy = cx + s * 0.27 + math.cos(a) * s * 0.07, cy - s * 0.35 + math.sin(a) * s * 0.045
            dr = s * 0.036
            d.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=(253, 230, 138, 255) if i % 2 == 0 else (125, 211, 252, 255))
    elif st == "code":
        # Portable vector </> glyph badge above head
        gy = cy - s * 0.40 - (fidx % 2) * s * 0.025
        col = (106, 227, 255, 255)
        d.line([(cx - s * 0.09, gy - s * 0.04), (cx - s * 0.14, gy), (cx - s * 0.09, gy + s * 0.04)], fill=col, width=lw)
        d.line([(cx - s * 0.025, gy + s * 0.05), (cx + s * 0.025, gy - s * 0.05)], fill=col, width=lw)
        d.line([(cx + s * 0.09, gy - s * 0.04), (cx + s * 0.14, gy), (cx + s * 0.09, gy + s * 0.04)], fill=col, width=lw)
    elif st == "celebrate":
        for i in range(4):
            a = -math.pi * 0.85 + i * math.pi * 0.24
            dist = s * (0.37 + (0.03 if (fidx + i) % 2 == 0 else 0.0))
            sx = cx + math.cos(a) * dist
            sy = max(s * 0.09, cy + math.sin(a) * dist)
            col = _hex_rgba("#FDE047" if i % 2 == 0 else "#F472B6")
            d.polygon(_four_point_star(sx, sy, s * 0.055, s * 0.02), fill=col)
    elif st == "with_ball":
        bx, by, br = cx + s * 0.24, cy + s * 0.14, s * 0.105
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(125, 211, 252, 255), outline=(255, 255, 255, 255), width=max(1, round(s * 0.02)))
        d.ellipse([bx - br * 0.45, by - br * 0.45, bx + br * 0.05, by + br * 0.05], fill=(255, 255, 255, 235))


def _apply_chroma_safety_rgba(img: Image.Image, alpha_threshold: int = ALPHA_THRESHOLD) -> Image.Image:
    """Threshold semi-transparent edge fringe and guard opaque pixels from #010203 chroma holes."""
    rgba = img.convert("RGBA")
    buf = bytearray(rgba.tobytes())
    for i in range(0, len(buf), 4):
        if buf[i + 3] < alpha_threshold:
            buf[i] = 0
            buf[i + 1] = 0
            buf[i + 2] = 0
            buf[i + 3] = 0
        else:
            if buf[i] == 1 and buf[i + 1] == 2 and buf[i + 2] == 3:
                buf[i + 2] = 4
            buf[i + 3] = 255
    return Image.frombytes("RGBA", rgba.size, bytes(buf))


def rgba_to_chroma_rgb(img: Image.Image) -> Image.Image:
    """Convert chroma-safe RGBA mascot sprite to RGB over exact #010203 transparent key."""
    safe = _apply_chroma_safety_rgba(img)
    bg = Image.new("RGB", safe.size, CHROMA_RGB)
    bg.paste(safe, (0, 0), safe)
    return bg


def render_ai_mascot_image(species: str, state: str = "idle", frame_idx: int = 0, facing: int = 1, size: int = 64) -> Image.Image:
    """Render a crisp 2x-supersampled chroma-safe RGBA PIL Image for any of the 12 AI mascots."""
    sp = species if species in _DRAWERS else "gemini"
    st = _norm_state(state)
    sz = max(24, min(256, int(size)))
    fidx = int(frame_idx) % _OCTANTS
    t = fidx * 0.45
    ss = 2
    W = sz * ss
    s = W * 0.92
    cx = W * 0.5
    bob = {
        "idle": math.sin(t * 2.2) * s * 0.03,
        "walk": -abs(math.sin(t * 4.0)) * s * 0.06,
        "run": -abs(math.sin(t * 5.0)) * s * 0.09,
        "think": math.sin(t * 2.4) * s * 0.03,
        "code": -abs(math.sin(t * 5.0)) * s * 0.035,
        "celebrate": -abs(math.sin(t * 4.0)) * s * 0.11,
        "sleep": s * 0.06,
        "fall": -s * 0.02,
        "with_ball": -abs(math.sin(t * 3.5)) * s * 0.045,
    }[st]
    cy = W * 0.54 + bob

    body = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body, "RGBA")
    _DRAWERS[sp](bd, cx, cy, s, st, t)
    if facing < 0:
        body = body.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # Draw unmirrored state badges (zZz, </>, sparkles, crystal ball)
    od = ImageDraw.Draw(body, "RGBA")
    _draw_state_overlay(od, cx, cy, s, st, fidx)

    scaled = body.resize((sz, sz), Image.Resampling.LANCZOS)
    return _apply_chroma_safety_rgba(scaled)


_EMOJI_FALLBACK = {
    "🎉": "★",
    "✨": "★",
    "💖": "☆",
    "❤️": "☆",
    "🫧": "○",
    "🔮": "◆",
    "⚡": "★",
}
_FONT_CACHE: dict[int, object] = {}


def sanitize_bubble_text(text: str) -> str:
    """Replace monochrome-unfriendly color emoji with crisp symbols and clamp length."""
    if not isinstance(text, str):
        return ""
    out = []
    for ch in text.strip():
        if ch in _EMOJI_FALLBACK:
            out.append(_EMOJI_FALLBACK[ch])
        elif ord(ch) <= 0xFFFF and ch not in ("\ufe0f", "\u200d"):
            out.append(ch)
    cleaned = "".join(out).strip()
    return cleaned[:28]


def _load_cjk_font(px_size: int):
    cached = _FONT_CACHE.get(px_size)
    if cached is not None:
        return cached
    candidates = [
        "msyh.ttc",
        "msyhbd.ttc",
        "simhei.ttf",
        "segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    if sys.platform == "win32":
        windir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        candidates = [str(windir / name) for name in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "segoeui.ttf")] + candidates
    for path in candidates:
        try:
            font = ImageFont.truetype(path, px_size)
            _FONT_CACHE[px_size] = font
            return font
        except Exception:
            continue
    font = ImageFont.load_default()
    _FONT_CACHE[px_size] = font
    return font


def render_speech_bubble_image(text: str) -> Image.Image:
    """Render a 2x-supersampled frosted Liquid Glass rounded pill sized strictly to measured text bbox."""
    clean = sanitize_bubble_text(text) or "..."
    ss = 2
    font = _load_cjk_font(12 * ss)
    probe = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    pd = ImageDraw.Draw(probe, "RGBA")
    bbox = pd.textbbox((0, 0), clean, font=font)
    tw = max(16 * ss, bbox[2] - bbox[0])
    th = max(12 * ss, bbox[3] - bbox[1])

    pad_x = 16 * ss
    pad_y = 7 * ss
    W = tw + pad_x * 2
    H = max(28 * ss, th + pad_y * 2)
    rad = H // 2

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # Crisp Liquid Glass frosted pearl pill with soft cyan specular border
    d.rounded_rectangle([1, 1, W - 2, H - 2], radius=rad, fill=(246, 251, 255, 255), outline=(125, 200, 245, 255), width=max(2, ss))
    # Subtle top glass sheen highlight
    d.rounded_rectangle([4, 3, W - 5, max(6, H // 2)], radius=max(4, rad - 3), fill=(255, 255, 255, 190))
    # Center measured glyph bbox cleanly inside pill (zero overflow, zero ClearType chroma fringe)
    tx = (W - tw) * 0.5 - bbox[0]
    ty = (H - th) * 0.5 - bbox[1]
    d.text((tx, ty), clean, font=font, fill=(15, 28, 52, 255))

    out_w = max(44, (W + 1) // ss)
    out_h = max(26, (H + 1) // ss)
    scaled = img.resize((out_w, out_h), Image.Resampling.LANCZOS)
    return _apply_chroma_safety_rgba(scaled)


def separate_pets_horizontally(pets: list[dict], width: float, min_gap: float = 92.0, margin: float = 44.0) -> None:
    """Gently separate pets sharing the same vertical band so mascots never visually collide."""
    if len(pets) <= 1:
        return
    ordered = sorted(pets, key=lambda p: p["x"])
    for i in range(len(ordered) - 1):
        a, b = ordered[i], ordered[i + 1]
        if abs(a["y"] - b["y"]) > 42.0:
            continue
        dx = b["x"] - a["x"]
        if dx < min_gap:
            push = (min_gap - dx) * 0.5
            a["x"] = max(margin, min(width - margin, a["x"] - push))
            b["x"] = max(margin, min(width - margin, b["x"] + push))


def render_glass_ball_image(radius: int = 12) -> Image.Image:
    r = max(6, min(32, int(radius)))
    W = r * 4 + 4
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx = cy = W * 0.5
    rr = r * 2
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(125, 211, 252, 235), outline=(255, 255, 255, 255), width=3)
    d.ellipse([cx - rr * 0.72, cy - rr * 0.72, cx + rr * 0.55, cy + rr * 0.55], fill=(129, 140, 248, 190))
    d.ellipse([cx - rr * 0.58, cy - rr * 0.62, cx + rr * 0.06, cy - rr * 0.14], fill=(255, 255, 255, 240))
    d.ellipse([cx + rr * 0.15, cy + rr * 0.18, cx + rr * 0.45, cy + rr * 0.42], fill=(224, 242, 254, 220))
    scaled = img.resize((r * 2 + 2, r * 2 + 2), Image.Resampling.LANCZOS)
    return _apply_chroma_safety_rgba(scaled)


def compute_safe_bubble_pos(
    pet_x: float,
    pet_y: float,
    pet_size: float,
    bubble_w: float,
    bubble_h: float,
    work_rect: tuple[int, int, int, int],
    other_rects: list[tuple[int, int, int, int]] | None = None,
) -> dict:
    """Compute a clipped-free, auto-flipping, non-overlapping speech bubble position."""
    left, top, right, bottom = work_rect
    pad_x = 8
    pad_y = 6
    max_w = max(24, (right - left) - pad_x * 2)
    max_h = max(20, (bottom - top) - pad_y * 2)
    w = int(round(max(24, min(bubble_w, max_w))))
    h = int(round(max(20, min(bubble_h, max_h))))

    min_x = left + pad_x
    max_x = max(min_x, right - pad_x - w)
    min_y = top + pad_y
    max_y = max(min_y, bottom - pad_y - h)

    pref_y = pet_y - pet_size - h - 10
    flipped = False
    if pref_y < min_y:
        flipped = True
        y = int(round(pet_y + 8))
        if y > max_y:
            y = max_y
    else:
        y = int(round(min(pref_y, max_y)))
    y = max(min_y, min(max_y, y))
    x = int(round(max(min_x, min(max_x, pet_x - w * 0.5))))

    if other_rects:
        def _overlaps(ax, ay, aw, ah):
            for ox0, oy0, ox1, oy1 in other_rects:
                if ax < ox1 + 6 and ax + aw + 6 > ox0 and ay < oy1 + 4 and ay + ah + 4 > oy0:
                    return True
            return False

        if _overlaps(x, y, w, h):
            # Try stacking vertically or nudging horizontally while staying inside work_rect
            step_y = h + 6
            step_x = max(48, w // 2 + 12)
            candidates = [
                (x, y - step_y), (x, y + step_y),
                (x - step_x, y), (x + step_x, y),
                (x, y - 2 * step_y), (x, y + 2 * step_y),
                (x - w - 10, y), (x + w + 10, y),
            ]
            for cx, cy in candidates:
                tx = max(min_x, min(max_x, cx))
                ty = max(min_y, min(max_y, cy))
                if not _overlaps(tx, ty, w, h):
                    x, y = tx, ty
                    break

    tail_x = int(round(max(10, min(w - 10, pet_x - x))))
    return {"x": x, "y": y, "w": w, "h": h, "tail_x": tail_x, "flipped": flipped}


def _check_zero_chroma_holes(img: Image.Image) -> bool:
    raw = img.tobytes()
    for i in range(0, len(raw), 4):
        if raw[i + 3] > 0 and raw[i] == 1 and raw[i + 1] == 2 and raw[i + 2] == 3:
            return False
    return True


def _has_opaque_pixels(img: Image.Image) -> bool:
    raw = img.tobytes()
    return any(raw[i + 3] > 0 for i in range(0, len(raw), 4))


def _initial_cmd_to_dispatch(state: dict) -> tuple[str, int]:
    """Return (cmd, cmd_seq) to execute on cold start, or ('', cmd_seq) when none."""
    if not isinstance(state, dict):
        return "", 0
    try:
        cmd_seq = max(0, int(state.get("cmdSeq", 0)))
    except (TypeError, ValueError):
        cmd_seq = 0
    cmd = state.get("overlayCmd", "")
    if isinstance(cmd, str) and cmd in OVERLAY_ACTION_SET and cmd_seq > 0:
        return cmd, cmd_seq
    return "", cmd_seq


def _is_pid_owner(pid_file: Path, own_pid: int) -> bool:
    """Return False if pid_file exists with a valid integer PID different from own_pid."""
    try:
        if not pid_file.is_file():
            return True
        raw = pid_file.read_text("utf-8").strip()
        if not raw:
            return True
        recorded = int(raw)
        if recorded > 0 and recorded != own_pid:
            return False
        return True
    except (OSError, ValueError):
        return True


def _compute_target_floor_y(
    x: float,
    dock_edge: str,
    height: int,
    pet_size: int,
    fg_ledge: tuple[int, int, int] | None,
    perched: bool = False,
) -> float:
    if dock_edge == "top":
        return float(pet_size + 14)
    if fg_ledge is not None:
        x0, x1, fy = fg_ledge
        if fy >= pet_size + 8:
            if perched and x0 <= x <= x1:
                return float(fy)
            if dock_edge == "window-top" and x0 + 18 <= x <= x1 - 18:
                return float(fy)
    return float(height - 4)


def run_self_test() -> None:
    assert len(MASCOT_ORDER) == 12 and set(MASCOT_ORDER) == AI_MASCOT_SET
    tested = 0
    for sp in MASCOT_ORDER:
        for st in ALL_STATES:
            for facing in (1, -1):
                img = render_ai_mascot_image(sp, st, frame_idx=tested % 4, facing=facing, size=64)
                assert img.mode == "RGBA" and img.size == (64, 64), f"Bad image for {sp}/{st}: {img.mode} {img.size}"
                assert _has_opaque_pixels(img), f"Empty render for {sp}/{st}"
                assert _check_zero_chroma_holes(img), f"Chroma hole (#010203) found in opaque pixel of {sp}/{st}"
                rgb = rgba_to_chroma_rgb(img)
                assert rgb.mode == "RGB" and rgb.size == (64, 64)
                tested += 1

    ball = render_glass_ball_image(12)
    assert ball.mode == "RGBA" and _check_zero_chroma_holes(ball) and _has_opaque_pixels(ball)

    # Verify Liquid Glass speech bubble renderer handles CJK, ASCII, and emoji without overflow or chroma holes
    for sample in ("本轮任务完成 🎉", "星环发出微光 ~", "执行 edit_file...", "A" * 40):
        bimg = render_speech_bubble_image(sample)
        assert bimg.mode == "RGBA" and bimg.size[0] >= 44 and bimg.size[1] >= 26
        assert _check_zero_chroma_holes(bimg) and _has_opaque_pixels(bimg)
        # Rounded corners must remain transparent outside the pill silhouette
        assert bimg.getpixel((0, 0))[3] == 0 and bimg.getpixel((bimg.size[0] - 1, 0))[3] == 0

    # Verify horizontal pet separation invariant prevents overlapping mascots
    crowded = [{"x": 500.0, "y": 700.0}, {"x": 505.0, "y": 700.0}, {"x": 510.0, "y": 700.0}]
    for _ in range(12):
        separate_pets_horizontally(crowded, 1280.0, min_gap=92.0)
    xs = sorted(p["x"] for p in crowded)
    assert xs[1] - xs[0] >= 88.0 and xs[2] - xs[1] >= 88.0, f"Pets stayed overlapped: {xs}"

    # Property check compute_safe_bubble_pos across corners, top-docked flips, and neighbor collisions
    work = (0, 0, 1280, 720)
    rng = random.Random(123)
    for _ in range(200):
        px = rng.uniform(-100, 1400)
        py = rng.uniform(-50, 800)
        bw = rng.uniform(60, 260)
        bh = rng.uniform(24, 64)
        placed = []
        for _k in range(3):
            b = compute_safe_bubble_pos(px, py, 64, bw, bh, work, placed)
            assert b["x"] >= work[0] + 8 and b["x"] + b["w"] <= work[2] - 8, f"X out of bounds: {b}"
            assert b["y"] >= work[1] + 6 and b["y"] + b["h"] <= work[3] - 6, f"Y out of bounds: {b}"
            placed.append((b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]))

    top_b = compute_safe_bubble_pos(640, 48, 64, 160, 32, work)
    assert top_b["flipped"] is True and top_b["y"] >= 56, f"Top-docked bubble did not flip downward: {top_b}"

    # Verify cold-start overlayCmd dispatch helper
    assert _initial_cmd_to_dispatch({"overlayCmd": "ball", "cmdSeq": 1}) == ("ball", 1)
    assert _initial_cmd_to_dispatch({"overlayCmd": "feed", "cmdSeq": 7}) == ("feed", 7)
    assert _initial_cmd_to_dispatch({"overlayCmd": "", "cmdSeq": 3}) == ("", 3)
    assert _initial_cmd_to_dispatch({"overlayCmd": "ball", "cmdSeq": 0}) == ("", 0)
    assert _initial_cmd_to_dispatch({"overlayCmd": "invalid", "cmdSeq": 2}) == ("", 2)

    # Verify single-instance PID ownership check helper
    own_pid = os.getpid()
    with tempfile.TemporaryDirectory() as tmpdir:
        pf = Path(tmpdir) / "overlay.pid"
        assert _is_pid_owner(pf, own_pid) is True
        pf.write_text(f"{own_pid}\n", "utf-8")
        assert _is_pid_owner(pf, own_pid) is True
        pf.write_text(f"{own_pid + 1000}\n", "utf-8")
        assert _is_pid_owner(pf, own_pid) is False
        pf.write_text("corrupt\n", "utf-8")
        assert _is_pid_owner(pf, own_pid) is True

    # Verify perched floor honors foreground window top even when dockEdge == "bottom"
    ledge = (100, 900, 240)
    assert _compute_target_floor_y(400, "bottom", 720, 64, ledge, perched=True) == 240.0
    assert _compute_target_floor_y(50, "bottom", 720, 64, ledge, perched=True) == 716.0
    assert _compute_target_floor_y(400, "bottom", 720, 64, ledge, perched=False) == 716.0
    assert _compute_target_floor_y(400, "window-top", 720, 64, ledge, perched=False) == 240.0
    assert _compute_target_floor_y(400, "top", 720, 64, ledge, perched=True) == 78.0

    print(
        f"PASS: Self-test verified {tested} AI mascot frames, chroma safety, glass ball, "
        "600 bubble bounds checks, cold-start overlayCmd dispatch, PID ownership, and window-top perching"
    )


def _get_work_area() -> tuple[int, int, int, int]:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            return (rect.left, rect.top, rect.right, rect.bottom)
    return (0, 0, 1280, 720)


def _enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _configure_win32_overlay(hwnd: int) -> None:
    if sys.platform != "win32":
        return
    import ctypes

    user32 = ctypes.windll.user32
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    HWND_TOPMOST = -1
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOACTIVATE = 0x0010

    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)


def _get_cursor_pos() -> tuple[int, int] | None:
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    pt = wintypes.POINT()
    if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
        return (pt.x, pt.y)
    return None


def _get_foreground_window_rect(own_hwnd: int) -> tuple[int, int, int, int] | None:
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    fg = user32.GetForegroundWindow()
    if not fg or fg == own_hwnd:
        return None
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(fg, buf, 64)
    if buf.value in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW"):
        return None

    rect = wintypes.RECT()
    DWMWA_EXTENDED_FRAME_BOUNDS = 9
    try:
        hr = ctypes.windll.dwmapi.DwmGetWindowAttribute(fg, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect))
        if hr == 0:
            return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:
        pass
    if user32.GetWindowRect(fg, ctypes.byref(rect)):
        return (rect.left, rect.top, rect.right, rect.bottom)
    return None


class DesktopOverlayApp:
    def __init__(self, data_dir: Path):
        import tkinter as tk
        from PIL import ImageTk

        self.tk = tk
        self.ImageTk = ImageTk
        self.data_dir = data_dir
        self.store = PetStore(data_dir)
        self.pid_file = data_dir / "overlay.pid"
        self.pet_size = 64
        self.running = True

        _enable_dpi_awareness()
        self.work_left, self.work_top, self.work_right, self.work_bottom = _get_work_area()
        self.width = max(320, self.work_right - self.work_left)
        self.height = max(240, self.work_bottom - self.work_top)

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.width}x{self.height}+{self.work_left}+{self.work_top}")
        self.root.configure(bg=CHROMA_HEX)
        self.root.wm_attributes("-topmost", True)
        if sys.platform == "win32":
            self.root.wm_attributes("-transparentcolor", CHROMA_HEX)

        self.canvas = tk.Canvas(
            self.root, width=self.width, height=self.height,
            bg=CHROMA_HEX, highlightthickness=0, bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.root.update_idletasks()
        self.hwnd = self._resolve_hwnd()
        _configure_win32_overlay(self.hwnd)

        self._write_own_pid()

        self._sprite_cache: dict[tuple, object] = {}
        self._bubble_cache: dict[str, tuple[object, int, int]] = {}
        self.ball_photo = ImageTk.PhotoImage(rgba_to_chroma_rgb(render_glass_ball_image(12)))
        self.ball_item = self.canvas.create_image(-100, -100, image=self.ball_photo, state="hidden")
        self.ball = {"active": False, "x": self.width * 0.5, "y": 80.0, "vx": 220.0, "vy": -80.0, "r": 13.0}

        self.state = self.store.load()
        self.last_mtime_ns = self._state_mtime_ns()
        self.last_agent_msg = self.state.get("agentMessage", "").strip()
        init_cmd, self.last_cmd_seq = _initial_cmd_to_dispatch(self.state)
        self.last_fg_poll = 0.0
        self.last_file_poll = 0.0
        self.fg_ledge: tuple[int, int, int] | None = None  # (x0, x1, y)
        self.last_cursor: tuple[int, int] | None = None
        self.cursor_idle_s = 0.0
        self.drag_pet_id: str | None = None
        self.drag_offset = (0.0, 0.0)
        self.drag_start_pos = (0.0, 0.0)
        self.drag_moved = False

        self.pets: dict[str, dict] = {}
        self.hearts: list[dict] = []
        self._sync_roster(self.state["roster"])
        if init_cmd:
            self._dispatch_overlay_cmd(init_cmd)

        self.root.protocol("WM_DELETE_WINDOW", self.shutdown)
        self.canvas.bind("<ButtonPress-1>", self._on_left_down)
        self.canvas.bind("<B1-Motion>", self._on_left_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_left_up)
        self.canvas.bind("<Button-3>", self._on_right_click)

        self.last_tick = time.monotonic()
        self.root.after(33, self._tick)

    def _resolve_hwnd(self) -> int:
        if sys.platform == "win32":
            import ctypes

            wid = self.root.winfo_id()
            parent = ctypes.windll.user32.GetParent(wid)
            return int(parent or wid)
        return 0

    def _write_own_pid(self) -> None:
        tmp = self.pid_file.with_suffix(f".{os.getpid()}.{time.monotonic_ns()}.tmp")
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            tmp.write_text(f"{os.getpid()}\n", "utf-8")
            os.replace(tmp, self.pid_file)
        except OSError:
            pass
        finally:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass

    def _cleanup_pid(self) -> None:
        try:
            if self.pid_file.is_file() and self.pid_file.read_text("utf-8").strip() == str(os.getpid()):
                self.pid_file.unlink()
        except OSError:
            pass

    def _state_mtime_ns(self) -> int:
        try:
            return self.store.file.stat().st_mtime_ns
        except OSError:
            return 0

    def _get_photo(self, species: str, pose: str, fidx: int, facing: int):
        key = (species, _norm_state(pose), fidx % 4, -1 if facing < 0 else 1, self.pet_size)
        photo = self._sprite_cache.get(key)
        if photo is None:
            rgba = render_ai_mascot_image(key[0], key[1], key[2], key[3], key[4])
            photo = self.ImageTk.PhotoImage(rgba_to_chroma_rgb(rgba))
            self._sprite_cache[key] = photo
        return key, photo

    def _get_bubble_photo(self, text: str):
        clean = sanitize_bubble_text(text) or "..."
        cached = self._bubble_cache.get(clean)
        if cached is not None:
            return cached
        if len(self._bubble_cache) >= 48:
            self._bubble_cache.clear()
        rgba = render_speech_bubble_image(clean)
        photo = self.ImageTk.PhotoImage(rgba_to_chroma_rgb(rgba))
        entry = (photo, rgba.size[0], rgba.size[1])
        self._bubble_cache[clean] = entry
        return entry

    def _sync_roster(self, roster: list[dict]) -> None:
        keep_ids = {p["id"] for p in roster}
        for pid in list(self.pets):
            if pid not in keep_ids:
                item = self.pets.pop(pid)
                for cid in (item["img_id"], item["bub_img"]):
                    self.canvas.delete(cid)

        # Spawn calmly in the lower-right quiet margin away from Antigravity's centered composer
        spacing = 104.0
        right_anchor = max(120.0, self.width - 76.0)
        start_x = max(56.0, right_anchor - spacing * (len(roster) - 1))
        for idx, entry in enumerate(roster):
            pid = entry["id"]
            if pid in self.pets:
                self.pets[pid]["species"] = entry["species"]
                self.pets[pid]["name"] = entry["name"]
                continue
            x = min(self.width - 56.0, start_x + idx * spacing)
            y = self._target_floor_y(x)
            key, photo = self._get_photo(entry["species"], "idle", 0, 1)
            img_id = self.canvas.create_image(x, y - self.pet_size * 0.5, image=photo)
            bub_img = self.canvas.create_image(-200, -200, state="hidden")
            self.pets[pid] = {
                "id": pid,
                "species": entry["species"],
                "name": entry["name"],
                "x": float(x),
                "y": float(y),
                "vx": 0.0,
                "vy": 0.0,
                "facing": 1 if idx % 2 == 0 else -1,
                "pose": "idle",
                "timer": 1.4 + idx * 0.7,
                "frame_t": idx * 0.2,
                "frame_idx": 0,
                "ball_timer": 0.0,
                "perched": self.state["dockEdge"] == "window-top",
                "speech": "",
                "speech_timer": 0.0,
                "bub_key": "",
                "img_id": img_id,
                "img_key": key,
                "bub_img": bub_img,
            }

    def _target_floor_y(self, x: float, pet: dict | None = None) -> float:
        return _compute_target_floor_y(
            x,
            self.state.get("dockEdge", "bottom"),
            self.height,
            self.pet_size,
            self.fg_ledge,
            perched=bool(pet and pet.get("perched")),
        )

    def _spawn_hearts(self, x: float, y: float, count: int = 3) -> None:
        for i in range(count):
            hx = x + random.uniform(-18, 18)
            hy = y - self.pet_size * 0.8 + random.uniform(-8, 6)
            cid = self.canvas.create_text(hx, hy, text="♥", fill="#FB7185", font=("Segoe UI", 12, "bold"))
            self.hearts.append({"id": cid, "x": hx, "y": hy, "vy": -38 - i * 10, "life": 1.15})

    def _set_speech(self, pet: dict, text: str, duration: float = 3.2) -> None:
        pet["speech"] = text[:32]
        pet["speech_timer"] = duration

    def _launch_ball(self) -> None:
        self.ball["active"] = True
        self.ball["x"] = random.uniform(self.width * 0.22, self.width * 0.78)
        self.ball["y"] = 48.0
        self.ball["vx"] = random.choice((-1, 1)) * random.uniform(220, 360)
        self.ball["vy"] = -90.0
        self.canvas.itemconfigure(self.ball_item, state="normal")

    def _dispatch_overlay_cmd(self, cmd: str) -> None:
        if cmd == "ball":
            self._launch_ball()
        elif cmd in ("feed", "pet"):
            for pet in self.pets.values():
                self._spawn_hearts(pet["x"], pet["y"], 3)
                pet["pose"] = "celebrate"
                pet["timer"] = 1.6
                msg = "晶露真甜 ✨" if cmd == "feed" else AI_MASCOT_CATCHPHRASES.get(pet["species"], {}).get("pet", "开心～")
                self._set_speech(pet, msg, 2.8)
        elif cmd == "gather":
            n = max(1, len(self.pets))
            cx = self.width * 0.5
            for i, pet in enumerate(self.pets.values()):
                pet["x"] = max(48, min(self.width - 48, cx + (i - (n - 1) * 0.5) * 90))
                pet["y"] = self._target_floor_y(pet["x"], pet)
                pet["vy"] = 0.0
                self._set_speech(pet, "集合啦！", 2.0)
        elif cmd == "dodge":
            cur = _get_cursor_pos()
            cx = (cur[0] - self.work_left) if cur else self.width * 0.5
            for pet in self.pets.values():
                shift = -160 if pet["x"] <= cx else 160
                pet["x"] = max(48, min(self.width - 48, pet["x"] + shift))
                self._set_speech(pet, "闪避！", 1.5)

    def _hit_test_pet(self, mx: float, my: float) -> dict | None:
        half = self.pet_size * 0.55
        for pet in reversed(list(self.pets.values())):
            if abs(mx - pet["x"]) <= half and pet["y"] - self.pet_size - 8 <= my <= pet["y"] + 8:
                return pet
        return None

    def _on_left_down(self, event) -> None:
        pet = self._hit_test_pet(event.x, event.y)
        if pet is None:
            return
        self.drag_pet_id = pet["id"]
        self.drag_offset = (pet["x"] - event.x, pet["y"] - event.y)
        self.drag_start_pos = (event.x, event.y)
        self.drag_moved = False
        pet["pose"] = "fall"
        pet["vy"] = 0.0

    def _on_left_drag(self, event) -> None:
        if not self.drag_pet_id or self.drag_pet_id not in self.pets:
            return
        if math.hypot(event.x - self.drag_start_pos[0], event.y - self.drag_start_pos[1]) > 5:
            self.drag_moved = True
        pet = self.pets[self.drag_pet_id]
        pet["x"] = max(36, min(self.width - 36, event.x + self.drag_offset[0]))
        pet["y"] = max(self.pet_size + 6, min(self.height - 4, event.y + self.drag_offset[1]))
        pet["pose"] = "fall"

    def _on_left_up(self, event) -> None:
        if not self.drag_pet_id or self.drag_pet_id not in self.pets:
            return
        pet = self.pets[self.drag_pet_id]
        self.drag_pet_id = None
        if not self.drag_moved:
            self._spawn_hearts(pet["x"], pet["y"], 3)
            pet["pose"] = "celebrate"
            pet["timer"] = 1.6
            self._set_speech(pet, AI_MASCOT_CATCHPHRASES.get(pet["species"], {}).get("pet", "嘿嘿～"), 2.8)
            self.store.save({"affection": min(100, self.state["affection"] + 4), "xp": self.state["xp"] + 5})
        else:
            # Allow perching if released near the foreground window top edge
            if self.fg_ledge is not None:
                x0, x1, fy = self.fg_ledge
                pet["perched"] = (x0 + 16 <= pet["x"] <= x1 - 16 and abs(pet["y"] - fy) <= 52)
                if pet["perched"]:
                    pet["y"] = float(fy)
                    pet["vy"] = 0.0
            else:
                pet["perched"] = False
            pet["pose"] = "idle"

    def _on_right_click(self, event) -> None:
        pet = self._hit_test_pet(event.x, event.y)
        menu = self.tk.Menu(self.root, tearoff=0, bg="#1E293B", fg="#F8FAFC", activebackground="#3B82F6", activeforeground="#FFFFFF")
        menu.add_command(label="全屏抛折射球", command=self._launch_ball)
        menu.add_command(label="喂晶露", command=lambda: self._dispatch_overlay_cmd("feed"))

        cc_label = "追鼠开关：开 ✓" if self.state["cursorChase"] else "追鼠开关：关"
        menu.add_command(label=cc_label, command=self._toggle_cursor_chase)

        dock_menu = self.tk.Menu(menu, tearoff=0, bg="#1E293B", fg="#F8FAFC", activebackground="#3B82F6")
        for key, label in (("bottom", "任务栏顶面"), ("window-top", "活动窗口顶边"), ("top", "屏幕顶边")):
            mark = "✓ " if self.state["dockEdge"] == key else ""
            dock_menu.add_command(label=f"{mark}{label}", command=lambda k=key: self._set_dock_edge(k))
        menu.add_cascade(label="切换停靠边（任务栏 / 窗口顶边）", menu=dock_menu)

        summon = self.tk.Menu(menu, tearoff=0, bg="#1E293B", fg="#F8FAFC", activebackground="#3B82F6")
        target_id = pet["id"] if pet else None
        for sp in MASCOT_ORDER:
            summon.add_command(label=f"{AI_MASCOT_LABELS[sp]} ({sp})", command=lambda s=sp, tid=target_id: self._summon_mascot(s, tid))
        menu.add_cascade(label="召唤 AI 形象（12 选 1）", menu=summon)

        menu.add_separator()
        menu.add_command(label="退出全屏桌宠", command=self.request_exit)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _toggle_cursor_chase(self) -> None:
        nxt = not self.state["cursorChase"]
        self.state = self.store.save({"cursorChase": nxt})
        self.last_mtime_ns = self._state_mtime_ns()

    def _set_dock_edge(self, edge: str) -> None:
        self.state = self.store.save({"dockEdge": edge})
        self.last_mtime_ns = self._state_mtime_ns()
        for pet in self.pets.values():
            pet["perched"] = (edge == "window-top")
            if edge == "top":
                pet["y"] = float(self.pet_size + 14)
                pet["vy"] = 0.0

    def _summon_mascot(self, species: str, replace_id: str | None) -> None:
        roster = [dict(p) for p in self.state["roster"]]
        if len(roster) < 4:
            used = {p["id"] for p in roster}
            n = len(roster) + 1
            while f"p{n}" in used:
                n += 1
            roster.append({"id": f"p{n}", "species": species, "name": AI_MASCOT_LABELS[species]})
        else:
            idx = next((i for i, p in enumerate(roster) if p["id"] == replace_id), len(roster) - 1)
            roster[idx]["species"] = species
            roster[idx]["name"] = AI_MASCOT_LABELS[species]
        self.state = self.store.save({"roster": roster})
        self.last_mtime_ns = self._state_mtime_ns()
        self._sync_roster(self.state["roster"])

    def request_exit(self) -> None:
        try:
            self.store.save({"overlayEnabled": False})
        except Exception:
            pass
        self.shutdown()

    def shutdown(self) -> None:
        if not self.running:
            return
        self.running = False
        self._cleanup_pid()
        try:
            self.root.destroy()
        except Exception:
            pass

    def _poll_external(self, now: float) -> None:
        if now - self.last_file_poll >= 0.25:
            self.last_file_poll = now
            if not _is_pid_owner(self.pid_file, os.getpid()):
                self.shutdown()
                return
            mt = self._state_mtime_ns()
            if mt != self.last_mtime_ns:
                self.last_mtime_ns = mt
                st = self.store.load()
                if not st["overlayEnabled"]:
                    self.shutdown()
                    return
                prev_act = self.state["agentActivity"]
                if st["roster"] != self.state["roster"]:
                    self._sync_roster(st["roster"])
                self.state = st
                if st["agentActivity"] != prev_act:
                    for pet in self.pets.values():
                        pet["timer"] = 0.0
                new_agent_msg = st.get("agentMessage", "").strip()
                if new_agent_msg and new_agent_msg != self.last_agent_msg:
                    self.last_agent_msg = new_agent_msg
                    first_pet = next(iter(self.pets.values()), None)
                    if first_pet is not None:
                        self._set_speech(first_pet, new_agent_msg, 2.8)
                elif not new_agent_msg:
                    self.last_agent_msg = ""
                if st["cmdSeq"] > self.last_cmd_seq or (st["cmdSeq"] != self.last_cmd_seq and st["overlayCmd"]):
                    self.last_cmd_seq = st["cmdSeq"]
                    self._dispatch_overlay_cmd(st["overlayCmd"])

        if now - self.last_fg_poll >= 0.40:
            self.last_fg_poll = now
            rect = _get_foreground_window_rect(self.hwnd)
            if rect:
                rx0 = rect[0] - self.work_left
                ry0 = rect[1] - self.work_top
                rx1 = rect[2] - self.work_left
                if (rx1 - rx0) >= 220 and self.pet_size + 12 <= ry0 <= self.height - 40:
                    self.fg_ledge = (max(0, rx0), min(self.width, rx1), ry0)
                else:
                    self.fg_ledge = None
            else:
                self.fg_ledge = None

    def _step_ball(self, dt: float) -> None:
        if not self.ball["active"]:
            return
        b = self.ball
        r = b["r"]
        b["vy"] += 920.0 * dt
        b["x"] += b["vx"] * dt
        b["y"] += b["vy"] * dt
        if b["x"] < r:
            b["x"], b["vx"] = r, abs(b["vx"]) * 0.80
        elif b["x"] > self.width - r:
            b["x"], b["vx"] = self.width - r, -abs(b["vx"]) * 0.80
        if b["y"] < r:
            b["y"], b["vy"] = r, abs(b["vy"]) * 0.80
        elif b["y"] > self.height - r:
            spd = abs(b["vy"])
            b["y"] = self.height - r
            b["vy"] = 0.0 if spd < 45 else -spd * 0.78
            b["vx"] *= 0.96 if b["vy"] == 0 else 0.992
        if self.state["dockEdge"] == "window-top" and self.fg_ledge is not None and b["vy"] > 0:
            x0, x1, fy = self.fg_ledge
            if x0 <= b["x"] <= x1 and b["y"] + r >= fy >= b["y"] - 8:
                b["y"] = fy - r
                b["vy"] = -abs(b["vy"]) * 0.76
        self.canvas.coords(self.ball_item, b["x"], b["y"])

    def _tick(self) -> None:
        if not self.running:
            return
        now = time.monotonic()
        dt = max(0.008, min(0.06, now - self.last_tick))
        self.last_tick = now

        self._poll_external(now)
        if not self.running:
            return

        cur = _get_cursor_pos()
        if cur is not None:
            if self.last_cursor is None or math.hypot(cur[0] - self.last_cursor[0], cur[1] - self.last_cursor[1]) > 2:
                self.last_cursor = cur
                self.cursor_idle_s = 0.0
            else:
                self.cursor_idle_s += dt
        rel_cursor = (cur[0] - self.work_left, cur[1] - self.work_top) if cur else None

        self._step_ball(dt)

        agent_pose = _ACTIVITY_TO_POSE.get(self.state["agentActivity"], "idle")
        agent_msg = self.state["agentMessage"].strip()
        placed_bubbles: list[tuple[int, int, int, int]] = []
        work_rel = (0, 0, self.width, self.height)

        pet_list = list(self.pets.values())
        free_pets = [p for p in pet_list if self.drag_pet_id != p["id"]]
        if not self.state["cursorChase"]:
            separate_pets_horizontally(free_pets, self.width, min_gap=96.0, margin=48.0)

        # Show at most ONE active speech bubble at a time (freshest timer) so screen stays clutter-free
        for p in pet_list:
            if p["speech_timer"] > 0:
                p["speech_timer"] = max(0.0, p["speech_timer"] - dt)
        bubble_owner = max(
            (p for p in pet_list if p["speech_timer"] > 0 and p["speech"]),
            key=lambda p: p["speech_timer"],
            default=None,
        )

        for idx, pet in enumerate(pet_list):
            if self.drag_pet_id == pet["id"]:
                pass
            elif self.state["cursorChase"] and rel_cursor is not None:
                # Keep >= 54px standoff from cursor tip so mascots never block mouse clicks!
                dx = rel_cursor[0] - pet["x"]
                dy = rel_cursor[1] - (pet["y"] - self.pet_size * 0.45)
                dist = math.hypot(dx, dy)
                if self.cursor_idle_s > 4.0:
                    pet["vx"] = pet["vy"] = 0.0
                    pet["pose"] = "sleep"
                elif dist > 62.0:
                    # Target point stands off by 54px along approach vector
                    step = min(dist - 54.0, 185.0 * dt)
                    pet["facing"] = 1 if dx >= 0 else -1
                    pet["x"] = max(36, min(self.width - 36, pet["x"] + (dx / dist) * step))
                    pet["y"] = max(self.pet_size + 6, min(self.height - 4, pet["y"] + (dy / dist) * step))
                    pet["pose"] = "run"
                else:
                    pet["pose"] = agent_pose if agent_pose != "idle" else "idle"
            else:
                floor_y = self._target_floor_y(pet["x"], pet)
                if self.state["dockEdge"] == "top":
                    pet["y"] = floor_y
                    pet["vy"] = 0.0
                elif pet["y"] < floor_y - 1 or pet["vy"] < 0:
                    pet["vy"] += 920.0 * dt
                    pet["y"] += pet["vy"] * dt
                    if pet["y"] >= floor_y:
                        pet["y"] = floor_y
                        pet["vy"] = 0.0
                        pet["pose"] = agent_pose
                    else:
                        pet["pose"] = "fall"
                elif pet["ball_timer"] > 0:
                    pet["ball_timer"] = max(0.0, pet["ball_timer"] - dt)
                    pet["pose"] = "with_ball"
                    if pet["ball_timer"] == 0:
                        pet["pose"] = agent_pose
                elif self.ball["active"]:
                    bdx = self.ball["x"] - pet["x"]
                    bdy = self.ball["y"] - (pet["y"] - self.pet_size * 0.4)
                    if math.hypot(bdx, bdy) <= 34:
                        self.ball["active"] = False
                        self.canvas.itemconfigure(self.ball_item, state="hidden")
                        pet["ball_timer"] = 2.0
                        pet["pose"] = "with_ball"
                        self._set_speech(pet, f"{pet['name']} 接住折射球啦", 2.6)
                    else:
                        pet["facing"] = 1 if bdx >= 0 else -1
                        pet["x"] = max(36, min(self.width - 36, pet["x"] + pet["facing"] * 175.0 * dt))
                        pet["pose"] = "run"
                else:
                    pet["timer"] -= dt
                    if pet["timer"] <= 0:
                        roll = random.random()
                        if agent_pose in ("think", "code", "celebrate") and roll < 0.72:
                            pet["pose"] = agent_pose
                            pet["vx"] = 0.0
                            pet["timer"] = 1.6 + random.random() * 1.4
                        elif roll < 0.45:
                            pet["pose"] = "walk"
                            pet["facing"] = random.choice((-1, 1))
                            pet["vx"] = pet["facing"] * 52.0
                            pet["timer"] = 1.8 + random.random() * 2.0
                        else:
                            pet["pose"] = agent_pose
                            pet["vx"] = 0.0
                            pet["timer"] = 1.5 + random.random() * 1.8
                    if pet["pose"] == "walk":
                        min_x, max_x = 40.0, self.width - 40.0
                        if (
                            (self.state["dockEdge"] == "window-top" or pet.get("perched"))
                            and self.fg_ledge is not None
                            and abs(pet["y"] - self.fg_ledge[2]) <= 4
                        ):
                            min_x, max_x = self.fg_ledge[0] + 32.0, self.fg_ledge[1] - 32.0
                        pet["x"] += pet["vx"] * dt
                        if pet["x"] <= min_x:
                            pet["x"], pet["facing"], pet["vx"] = min_x, 1, abs(pet["vx"])
                        elif pet["x"] >= max_x:
                            pet["x"], pet["facing"], pet["vx"] = max_x, -1, -abs(pet["vx"])

            # Update cached animation frame (O(1) lookup)
            pet["frame_t"] += dt
            if pet["frame_t"] >= 0.22:
                pet["frame_t"] = 0.0
                pet["frame_idx"] = (pet["frame_idx"] + 1) % 4
            key, photo = self._get_photo(pet["species"], pet["pose"], pet["frame_idx"], pet["facing"])
            if key != pet["img_key"]:
                pet["img_key"] = key
                self.canvas.itemconfigure(pet["img_id"], image=photo)
            self.canvas.coords(pet["img_id"], pet["x"], pet["y"] - self.pet_size * 0.5)

            # Clean frosted Liquid Glass pill bubble (at most 1 visible on screen, exact measured bbox)
            if bubble_owner is pet:
                clean_txt = sanitize_bubble_text(pet["speech"])
                bphoto, bw, bh = self._get_bubble_photo(clean_txt)
                bpos = compute_safe_bubble_pos(pet["x"], pet["y"], self.pet_size, bw, bh, work_rel, placed_bubbles)
                placed_bubbles.append((bpos["x"], bpos["y"], bpos["x"] + bpos["w"], bpos["y"] + bpos["h"]))
                if pet["bub_key"] != clean_txt:
                    pet["bub_key"] = clean_txt
                    self.canvas.itemconfigure(pet["bub_img"], image=bphoto)
                self.canvas.coords(pet["bub_img"], bpos["x"] + bw * 0.5, bpos["y"] + bh * 0.5)
                self.canvas.itemconfigure(pet["bub_img"], state="normal")
            else:
                self.canvas.itemconfigure(pet["bub_img"], state="hidden")

        # Update floating heart particles
        alive_hearts = []
        for h in self.hearts:
            h["life"] -= dt
            if h["life"] <= 0:
                self.canvas.delete(h["id"])
                continue
            h["y"] += h["vy"] * dt
            self.canvas.coords(h["id"], h["x"], h["y"])
            alive_hearts.append(h)
        self.hearts = alive_hearts

        self.root.after(33, self._tick)

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            self._cleanup_pid()


def main() -> None:
    parser = argparse.ArgumentParser(description="Native Windows full-screen click-through AI mascot overlay")
    parser.add_argument("--data-dir", default=str(Path.home() / ".gemini" / "antigravity" / "plugin_data" / "liquid-glass"))
    parser.add_argument("--self-test", action="store_true", help="Headlessly verify all 12 mascot renders and bubble invariants")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    app = DesktopOverlayApp(Path(args.data_dir))
    app.run()


if __name__ == "__main__":
    main()
