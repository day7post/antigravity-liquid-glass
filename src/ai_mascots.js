// Pure ES module rendering engine for all 12 mainstream AI official mascots.
// Zero external assets, zero DOM globals; safe in browser Canvas 2D and Node.js.

export const AI_MASCOT_CATALOG = {
  deepseek: {
    id: "deepseek",
    name: "大肥鱼",
    brand: "DeepSeek",
    shortLabel: "DeepSeek",
    accent: "#4D6BFE",
    tagline: "深蓝泡泡鲸 · 开源推理巨兽",
    catchphrases: {
      idle: "咕噜咕噜～今天推演什么？",
      think: "深度思考中，水柱蓄能…",
      code: "蓝鲸游进代码海，高效输出中！",
      celebrate: "噗哈！喷出一串完美泡泡！",
      pet: "尾巴摇起来啦，好舒服～",
    },
  },
  claude: {
    id: "claude",
    name: "小克",
    brand: "Anthropic",
    shortLabel: "Claude",
    accent: "#D97757",
    tagline: "陶土橙像素 Clawd · 终端老伙计",
    catchphrases: {
      idle: "Clawd 已就位，随时开工！",
      think: "像素钳子敲桌琢磨架构…",
      code: "稳步编辑 diff，一丝不苟。",
      celebrate: "咔哒！全部测试绿灯！",
      pet: "小钳子害羞地晃了两下。",
    },
  },
  gemini: {
    id: "gemini",
    name: "星灵",
    brand: "Google DeepMind",
    shortLabel: "Gemini",
    accent: "#4285F4",
    tagline: "四芒棱镜星灵 · Antigravity 首席向导",
    catchphrases: {
      idle: "折射星轨已对齐，准备出发！",
      think: "棱镜光环正在检索多模态上下文…",
      code: "星光连缀，并行编织代码中！",
      celebrate: "闪耀！任务如星轨般顺滑！",
      pet: "星环轻轻颤了一下，发出微光～",
    },
  },
  openai: {
    id: "openai",
    name: "螺旋花",
    brand: "OpenAI",
    shortLabel: "Codex",
    accent: "#10A37F",
    tagline: "六瓣几何螺旋花 · Codex 精密内核",
    catchphrases: {
      idle: "六瓣花环低速巡航中。",
      think: "齿轮加速旋转，推演边界条件…",
      code: "精密拆解，快速交付补丁！",
      celebrate: "花芯闪亮，收工完美！",
      pet: "轻轻转一圈向你致意。",
    },
  },
  grok: {
    id: "grok",
    name: "奇点环",
    brand: "xAI",
    shortLabel: "Grok",
    accent: "#38BDF8",
    tagline: "斜环奇点球 · 直击本质星体",
    catchphrases: {
      idle: "引力稳定，环轨清晰。",
      think: "正在拉直时空，寻找第一性原理…",
      code: "剔除冗余，直出锋利实现！",
      celebrate: "奇点跃迁完成！",
      pet: "星环微偏，光子闪烁了一下。",
    },
  },
  kimi: {
    id: "kimi",
    name: "月影",
    brand: "Moonshot AI",
    shortLabel: "Kimi",
    accent: "#60A5FA",
    tagline: "深蓝新月伴星 · 长记忆守夜人",
    catchphrases: {
      idle: "弯月静悬，陪你慢慢读文档。",
      think: "把整片星海的上下文都串联起来…",
      code: "长程伏案，细节一颗不漏。",
      celebrate: "伴星点亮！大功告成。",
      pet: "月光变得更柔和了。",
    },
  },
  qwen: {
    id: "qwen",
    name: "星云",
    brand: "Alibaba",
    shortLabel: "Qwen",
    accent: "#8B5CF6",
    tagline: "紫靛星立方 · 通义全能晶灵",
    catchphrases: {
      idle: "星立方折面微闪，静候指令。",
      think: "多面折射，综合最优解…",
      code: "通义引擎全开，丝滑构建！",
      celebrate: "极光扩散，满分通过！",
      pet: "晶面流过一道紫蓝色光泽。",
    },
  },
  openclaw: {
    id: "openclaw",
    name: "小龙虾",
    brand: "OpenClaw",
    shortLabel: "OpenClaw",
    accent: "#F97316",
    tagline: "元气红橙龙虾 · 开源实干先锋",
    catchphrases: {
      idle: "双钳咔咔，随时上场！",
      think: "触须晃一晃，嗅到 bug 线索啦…",
      code: "左右开弓，工具流光速执行！",
      celebrate: "高举双钳欢呼！耶！",
      pet: "虾须开心得打了个卷儿。",
    },
  },
  glm: {
    id: "glm",
    name: "智谱星",
    brand: "Zhipu AI",
    shortLabel: "GLM",
    accent: "#06B6D4",
    tagline: "青蓝菱晶核 · 冷静理性棱镜",
    catchphrases: {
      idle: "菱镜切面已校准，清澈透亮。",
      think: "正交分解问题，逐层推理…",
      code: "结构严谨，零废话交付！",
      celebrate: "棱光聚焦，精准命中！",
      pet: "发出清脆的晶体叮鸣声。",
    },
  },
  minimax: {
    id: "minimax",
    name: "声波灵",
    brand: "MiniMax",
    shortLabel: "MiniMax",
    accent: "#F43F5E",
    tagline: "珊瑚红律动声灵 · 多模态韵律体",
    catchphrases: {
      idle: "音浪轻轻起伏，节奏刚好。",
      think: "频谱扫描中，捕捉微妙情绪…",
      code: "踩着节拍把功能一一谱好！",
      celebrate: "高音爆发，全场喝彩！",
      pet: "音柱跳起了一段暖呼呼的和弦。",
    },
  },
  doubao: {
    id: "doubao",
    name: "豆包",
    brand: "ByteDance",
    shortLabel: "Doubao",
    accent: "#0EA5E9",
    tagline: "天蓝耳机萌豆 · 贴心快响应伙伴",
    catchphrases: {
      idle: "戴好耳机啦，有什么想聊的？",
      think: "嗯哼～让我飞快整理一下思路…",
      code: "敲键盘飞起，马上手到擒来！",
      celebrate: "太棒啦！击个掌！",
      pet: "圆鼓鼓晃了晃，笑眯了眼～",
    },
  },
  copilot: {
    id: "copilot",
    name: "护目镜",
    brand: "GitHub",
    shortLabel: "Copilot",
    accent: "#22C55E",
    tagline: "双镜飞行员小机 · 结对副驾",
    catchphrases: {
      idle: "副驾就绪，护目镜拭亮！",
      think: "扫视仓库航线与提交历史…",
      code: "双引擎协同，补全无缝衔接！",
      celebrate: "安全着陆，CI 全绿！",
      pet: "镜片泛起两道翠绿高光。",
    },
  },
};

export const AI_MASCOT_IDS = Object.freeze(Object.keys(AI_MASCOT_CATALOG));

const MODEL_MATCHERS = [
  [/openclaw/, "openclaw"],
  [/deepseek|\bdsh\b|deep-seek|\br1\b|deepseek-v3/, "deepseek"],
  [/claude|opus|sonnet|haiku|anthropic|clawd/, "claude"],
  [/gpt|codex|openai|\bo1\b|\bo3\b|\bo4\b/, "openai"],
  [/grok|xai/, "grok"],
  [/kimi|moonshot/, "kimi"],
  [/qwen|tongyi|qwq/, "qwen"],
  [/\bglm[-_\d]*\b|zhipu|chatglm/, "glm"],
  [/minimax|\babab\b/, "minimax"],
  [/doubao|\bseed\b|bytedance/, "doubao"],
  [/copilot|github/, "copilot"],
  [/gemini|neon|carbon|hydrogen|helium|antigravity|orchestrator|gemma|flash|\bpro\b/, "gemini"],
  [/claw/, "openclaw"],
];

export function detectMascotFromModel(modelName) {
  if (typeof modelName !== "string") return "gemini";
  const norm = modelName.trim().toLowerCase();
  if (!norm) return "gemini";
  for (const [re, id] of MODEL_MATCHERS) {
    if (re.test(norm)) return id;
  }
  return "gemini";
}

function normState(state) {
  switch (state) {
    case "sleeping":
    case "lie":
      return "sleep";
    case "alert":
      return "think";
    case "swipe":
      return "celebrate";
    case "jump":
      return "fall";
    case "wallclimb":
      return "walk";
    case "idle":
    case "walk":
    case "run":
    case "think":
    case "code":
    case "celebrate":
    case "sleep":
    case "fall":
    case "with_ball":
      return state;
    default:
      return "idle";
  }
}

function rrect(ctx, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r, w * 0.5, h * 0.5));
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.lineTo(x + w - rr, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
  ctx.lineTo(x + w, y + h - rr);
  ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
  ctx.lineTo(x + rr, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
  ctx.lineTo(x, y + rr);
  ctx.quadraticCurveTo(x, y, x + rr, y);
  ctx.closePath();
}

function makeLinear(ctx, x0, y0, x1, y1, stops) {
  if (typeof ctx.createLinearGradient !== "function") return stops[0][1];
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  for (const [off, col] of stops) g.addColorStop(off, col);
  return g;
}

function makeRadial(ctx, x0, y0, r0, x1, y1, r1, stops) {
  if (typeof ctx.createRadialGradient !== "function") return stops[0][1];
  const g = ctx.createRadialGradient(x0, y0, r0, x1, y1, r1);
  for (const [off, col] of stops) g.addColorStop(off, col);
  return g;
}

function drawEyes(ctx, lx, rx, y, s, st, t, color = "#0B1220", glint = "#FFFFFF") {
  const blink = st !== "sleep" && st !== "fall" && Math.sin(t * 1.15 + lx * 0.1) > 0.985;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineCap = "round";
  ctx.lineWidth = Math.max(1.5, s * 0.042);

  if (st === "sleep") {
    for (const ex of [lx, rx]) {
      ctx.beginPath();
      ctx.arc(ex, y + s * 0.015, s * 0.055, Math.PI * 0.15, Math.PI * 0.85);
      ctx.stroke();
    }
  } else if (st === "celebrate") {
    for (const ex of [lx, rx]) {
      ctx.beginPath();
      ctx.arc(ex, y + s * 0.02, s * 0.055, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
    }
  } else if (blink) {
    for (const ex of [lx, rx]) {
      ctx.beginPath();
      ctx.moveTo(ex - s * 0.05, y);
      ctx.lineTo(ex + s * 0.05, y);
      ctx.stroke();
    }
  } else if (st === "fall") {
    for (const ex of [lx, rx]) {
      ctx.beginPath();
      ctx.arc(ex, y, s * 0.06, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = glint;
      ctx.beginPath();
      ctx.arc(ex - s * 0.018, y - s * 0.02, s * 0.024, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = color;
    }
  } else {
    const lookX = st === "think" ? s * 0.016 : st === "code" ? Math.sin(t * 6) * s * 0.012 : 0;
    const lookY = st === "think" ? -s * 0.014 : 0;
    const ry = st === "code" ? s * 0.048 : s * 0.062;
    for (const ex of [lx, rx]) {
      ctx.beginPath();
      ctx.ellipse(ex + lookX, y + lookY, s * 0.048, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = glint;
      ctx.beginPath();
      ctx.arc(ex + lookX - s * 0.016, y + lookY - s * 0.02, s * 0.02, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = color;
    }
  }
  ctx.restore();
}

function drawBlush(ctx, lx, rx, y, s, color = "rgba(255,126,182,0.52)") {
  ctx.save();
  ctx.fillStyle = color;
  for (const bx of [lx, rx]) {
    ctx.beginPath();
    ctx.ellipse(bx, y, s * 0.056, s * 0.028, 0, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawSmile(ctx, x, y, s, st, color = "#0B1220") {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = Math.max(1.2, s * 0.03);
  ctx.lineCap = "round";
  if (st === "fall") {
    ctx.beginPath();
    ctx.arc(x, y + s * 0.01, s * 0.032, 0, Math.PI * 2);
    ctx.fill();
  } else if (st === "celebrate" || st === "with_ball") {
    ctx.beginPath();
    ctx.arc(x, y - s * 0.01, s * 0.055, 0.1 * Math.PI, 0.9 * Math.PI);
    ctx.stroke();
  } else if (st === "think") {
    ctx.beginPath();
    ctx.moveTo(x - s * 0.03, y + s * 0.01);
    ctx.quadraticCurveTo(x, y - s * 0.012, x + s * 0.032, y + s * 0.006);
    ctx.stroke();
  } else if (st !== "sleep") {
    ctx.beginPath();
    ctx.arc(x, y - s * 0.008, s * 0.04, 0.18 * Math.PI, 0.82 * Math.PI);
    ctx.stroke();
  }
  ctx.restore();
}

function drawDeepseek(ctx, s, st, t) {
  const tailWag = Math.sin(t * (st === "run" || st === "celebrate" ? 11 : st === "sleep" ? 1.8 : 4.2)) * 0.24;
  const finFlap = Math.sin(t * 5.2) * 0.18;

  // Water spout & rising bubbles
  const bubCount = st === "celebrate" || st === "code" ? 3 : st === "think" ? 2 : 1;
  ctx.save();
  for (let i = 0; i < bubCount; i++) {
    const phase = (t * (st === "think" ? 1.1 : 0.75) + i * 0.34) % 1;
    const bx = s * (-0.06 + Math.sin(phase * 6 + i * 2) * 0.08 + (i - 0.5) * 0.05);
    const by = s * (-0.36 - phase * 0.24);
    const br = s * (0.035 + (1 - phase) * 0.03);
    ctx.globalAlpha = Math.max(0, 1 - phase) * 0.85;
    ctx.fillStyle = "rgba(186,230,253,0.72)";
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = Math.max(1, s * 0.016);
    ctx.beginPath();
    ctx.arc(bx, by, br, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();

  // Wagging tail fin
  ctx.save();
  ctx.translate(-s * 0.34, s * 0.02);
  ctx.rotate(tailWag);
  ctx.fillStyle = "#3B57E8";
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.quadraticCurveTo(-s * 0.18, -s * 0.16, -s * 0.22, -s * 0.08);
  ctx.quadraticCurveTo(-s * 0.12, 0, -s * 0.22, s * 0.09);
  ctx.quadraticCurveTo(-s * 0.14, s * 0.16, 0, s * 0.04);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Chunky blue whale body
  const bodyGrad = makeRadial(ctx, s * 0.06, -s * 0.16, s * 0.06, 0, 0, s * 0.44, [
    [0, "#7C9AFF"],
    [0.52, "#4D6BFE"],
    [1, "#2D42BA"],
  ]);
  ctx.fillStyle = bodyGrad;
  ctx.beginPath();
  ctx.ellipse(0, 0, s * 0.39, s * 0.30, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "rgba(224,242,254,0.68)";
  ctx.lineWidth = Math.max(1.2, s * 0.022);
  ctx.stroke();

  // Soft white belly curve
  ctx.fillStyle = "rgba(236,244,255,0.92)";
  ctx.beginPath();
  ctx.ellipse(s * 0.08, s * 0.14, s * 0.25, s * 0.125, -0.08, 0, Math.PI * 2);
  ctx.fill();

  // Specular top highlight
  ctx.fillStyle = "rgba(255,255,255,0.34)";
  ctx.beginPath();
  ctx.ellipse(-s * 0.04, -s * 0.18, s * 0.18, s * 0.06, -0.18, 0, Math.PI * 2);
  ctx.fill();

  // Side flipper
  ctx.save();
  ctx.translate(-s * 0.02, s * 0.11);
  ctx.rotate(finFlap);
  ctx.fillStyle = "#3E5BF0";
  ctx.beginPath();
  ctx.ellipse(-s * 0.06, s * 0.05, s * 0.09, s * 0.048, -0.45, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  drawBlush(ctx, s * 0.05, s * 0.27, s * 0.04, s);
  drawEyes(ctx, s * 0.10, s * 0.23, -s * 0.03, s, st, t, "#0A1432");
  drawSmile(ctx, s * 0.17, s * 0.06, s, st, "#0A1432");
}

function drawClaude(ctx, s, st, t) {
  const step = st === "walk" || st === "run" ? Math.sin(t * (st === "run" ? 16 : 9)) : 0;
  const clawWave = st === "celebrate" || st === "code" ? Math.sin(t * 10) * s * 0.06 : Math.sin(t * 3) * s * 0.02;
  const p = s / 16;

  // Pixel legs (4 stubby terracotta blocks)
  const legXs = [-5.2, -2.4, 0.8, 3.6];
  ctx.fillStyle = "#BA5C3D";
  legXs.forEach((lx, i) => {
    const off = (i % 2 === 0 ? step : -step) * p * 1.1;
    rrect(ctx, lx * p, 3.6 * p + off, 1.8 * p, 2.5 * p, p * 0.28);
    ctx.fill();
  });

  // Stubby waving pixel claws/arms
  ctx.fillStyle = "#D97757";
  rrect(ctx, -8.0 * p, -1.6 * p - clawWave, 2.4 * p, 2.4 * p, p * 0.35);
  ctx.fill();
  rrect(ctx, 5.6 * p, -1.6 * p + clawWave, 2.4 * p, 2.4 * p, p * 0.35);
  ctx.fill();
  // Top-side pixel pincer tips
  ctx.fillStyle = "#EA8F6F";
  rrect(ctx, -8.2 * p, -3.2 * p - clawWave, 1.4 * p, 1.6 * p, p * 0.25);
  ctx.fill();
  rrect(ctx, 6.8 * p, -3.2 * p + clawWave, 1.4 * p, 1.6 * p, p * 0.25);
  ctx.fill();

  // Iconic boxy Clawd pixel torso
  const bodyGrad = makeLinear(ctx, -6 * p, -5.5 * p, 6 * p, 4.5 * p, [
    [0, "#E98E70"],
    [0.55, "#D97757"],
    [1, "#BD5E40"],
  ]);
  ctx.fillStyle = bodyGrad;
  rrect(ctx, -5.9 * p, -4.6 * p, 11.8 * p, 8.8 * p, p * 1.0);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,232,218,0.58)";
  ctx.lineWidth = Math.max(1.2, p * 0.35);
  ctx.stroke();

  // Top blocky crown highlight pixels
  ctx.fillStyle = "rgba(255,244,238,0.36)";
  rrect(ctx, -4.4 * p, -3.8 * p, 8.8 * p, 1.4 * p, p * 0.4);
  ctx.fill();

  // Iconic dark rectangular pixel eyes
  ctx.fillStyle = "#1E1410";
  if (st === "sleep") {
    rrect(ctx, -3.6 * p, -0.8 * p, 2.0 * p, 0.7 * p, p * 0.2);
    ctx.fill();
    rrect(ctx, 1.6 * p, -0.8 * p, 2.0 * p, 0.7 * p, p * 0.2);
    ctx.fill();
  } else if (st === "celebrate") {
    rrect(ctx, -3.5 * p, -1.8 * p, 1.8 * p, 1.1 * p, p * 0.2);
    ctx.fill();
    rrect(ctx, 1.7 * p, -1.8 * p, 1.8 * p, 1.1 * p, p * 0.2);
    ctx.fill();
  } else {
    const blink = Math.sin(t * 1.2 + 1) > 0.985;
    const eh = blink ? 0.65 * p : 2.3 * p;
    const ey = blink ? -0.8 * p : -1.9 * p;
    rrect(ctx, -3.4 * p, ey, 1.8 * p, eh, p * 0.25);
    ctx.fill();
    rrect(ctx, 1.6 * p, ey, 1.8 * p, eh, p * 0.25);
    ctx.fill();
    if (!blink) {
      ctx.fillStyle = "rgba(255,255,255,0.85)";
      ctx.fillRect(-3.1 * p, ey + 0.35 * p, 0.65 * p, 0.65 * p);
      ctx.fillRect(1.9 * p, ey + 0.35 * p, 0.65 * p, 0.65 * p);
    }
  }
  drawBlush(ctx, -3.6 * p, 3.6 * p, 1.5 * p, s, "rgba(255,214,198,0.45)");
}

function drawFourPointStar(ctx, rOuter, rInner) {
  ctx.beginPath();
  ctx.moveTo(0, -rOuter);
  ctx.quadraticCurveTo(rInner, -rInner, rOuter, 0);
  ctx.quadraticCurveTo(rInner, rInner, 0, rOuter);
  ctx.quadraticCurveTo(-rInner, rInner, -rOuter, 0);
  ctx.quadraticCurveTo(-rInner, -rInner, 0, -rOuter);
  ctx.closePath();
}

function drawGemini(ctx, s, st, t) {
  const pulse = 1 + Math.sin(t * (st === "code" ? 7 : 3.2)) * 0.05;

  // Soft outer luminous glow
  ctx.fillStyle = makeRadial(ctx, 0, 0, s * 0.08, 0, 0, s * 0.56, [
    [0, "rgba(155,114,203,0.42)"],
    [0.55, "rgba(66,133,244,0.16)"],
    [1, "rgba(217,101,112,0)"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0, s * 0.56, 0, Math.PI * 2);
  ctx.fill();

  // Orbiting prism halo ring (back arc)
  ctx.save();
  ctx.rotate(-0.34);
  ctx.strokeStyle = "rgba(186,230,253,0.68)";
  ctx.lineWidth = Math.max(1.4, s * 0.032);
  ctx.beginPath();
  ctx.ellipse(0, 0, s * 0.44, s * 0.14, 0, Math.PI, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  // Luminous 4-point Gemini star spirit
  ctx.save();
  ctx.scale(pulse, pulse);
  drawFourPointStar(ctx, s * 0.42, s * 0.14);
  ctx.fillStyle = makeLinear(ctx, -s * 0.36, -s * 0.36, s * 0.36, s * 0.36, [
    [0, "#4285F4"],
    [0.5, "#9B72CB"],
    [1, "#D96570"],
  ]);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.82)";
  ctx.lineWidth = Math.max(1.2, s * 0.024);
  ctx.stroke();

  // Inner specular highlight
  ctx.fillStyle = "rgba(255,255,255,0.34)";
  drawFourPointStar(ctx, s * 0.20, s * 0.07);
  ctx.fill();
  ctx.restore();

  // Front prism halo arc + orbiting mini spark
  ctx.save();
  ctx.rotate(-0.34);
  ctx.strokeStyle = "rgba(255,255,255,0.82)";
  ctx.lineWidth = Math.max(1.4, s * 0.03);
  ctx.beginPath();
  ctx.ellipse(0, 0, s * 0.44, s * 0.14, 0, 0, Math.PI);
  ctx.stroke();
  const ang = t * (st === "code" || st === "think" ? 3.8 : 1.7);
  ctx.fillStyle = "#FFFFFF";
  ctx.beginPath();
  ctx.arc(Math.cos(ang) * s * 0.44, Math.sin(ang) * s * 0.14, s * 0.045, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  drawBlush(ctx, -s * 0.11, s * 0.11, s * 0.07, s * 0.85, "rgba(255,200,220,0.62)");
  drawEyes(ctx, -s * 0.075, s * 0.075, -s * 0.01, s * 0.9, st, t, "#0C152E");
  drawSmile(ctx, 0, s * 0.065, s * 0.85, st, "#0C152E");
}

function drawOpenAI(ctx, s, st, t) {
  const spinSpeed = st === "code" ? 3.2 : st === "think" ? 2.2 : st === "sleep" ? 0.15 : 0.7;
  ctx.save();
  ctx.rotate(t * spinSpeed);
  ctx.strokeStyle = makeLinear(ctx, -s * 0.34, -s * 0.34, s * 0.34, s * 0.34, [
    [0, "#34D399"],
    [0.5, "#10A37F"],
    [1, "#059669"],
  ]);
  ctx.lineWidth = Math.max(2.6, s * 0.088);
  ctx.lineJoin = "round";

  for (let i = 0; i < 6; i++) {
    ctx.save();
    ctx.rotate((i * Math.PI) / 3);
    rrect(ctx, -s * 0.105, -s * 0.36, s * 0.21, s * 0.29, s * 0.105);
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();

  // Glowing inner hexagonal core
  ctx.fillStyle = makeRadial(ctx, 0, -s * 0.05, s * 0.04, 0, 0, s * 0.23, [
    [0, "#D1FAE5"],
    [0.65, "#10A37F"],
    [1, "#047857"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0, s * 0.21, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "rgba(236,253,245,0.85)";
  ctx.lineWidth = Math.max(1.2, s * 0.022);
  ctx.stroke();

  drawBlush(ctx, -s * 0.10, s * 0.10, s * 0.055, s * 0.75, "rgba(255,160,190,0.45)");
  drawEyes(ctx, -s * 0.07, s * 0.07, -s * 0.02, s * 0.85, st, t, "#052E24");
  drawSmile(ctx, 0, s * 0.05, s * 0.82, st, "#052E24");
}

function drawGrok(ctx, s, st, t) {
  const tilt = -0.52 + Math.sin(t * 2.2) * 0.06;

  // Back accretion ring arc
  ctx.save();
  ctx.rotate(tilt);
  ctx.strokeStyle = "rgba(56,189,248,0.52)";
  ctx.lineWidth = Math.max(2, s * 0.055);
  ctx.beginPath();
  ctx.ellipse(0, 0, s * 0.48, s * 0.145, 0, Math.PI, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  // Sleek black-hole orb
  ctx.fillStyle = makeRadial(ctx, -s * 0.10, -s * 0.12, s * 0.04, 0, 0, s * 0.34, [
    [0, "#334155"],
    [0.45, "#0F172A"],
    [1, "#020617"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0, s * 0.31, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#E2E8F0";
  ctx.lineWidth = Math.max(1.6, s * 0.032);
  ctx.stroke();

  // Front ring slash crossing diagonally
  ctx.save();
  ctx.rotate(tilt);
  ctx.strokeStyle = makeLinear(ctx, -s * 0.46, 0, s * 0.46, 0, [
    [0, "#38BDF8"],
    [0.5, "#F8FAFC"],
    [1, "#38BDF8"],
  ]);
  ctx.lineWidth = Math.max(2.2, s * 0.06);
  ctx.beginPath();
  ctx.ellipse(0, 0, s * 0.48, s * 0.145, 0, 0, Math.PI);
  ctx.stroke();
  const pa = t * (st === "code" ? 5 : 2.2);
  ctx.fillStyle = "#38BDF8";
  ctx.beginPath();
  ctx.arc(Math.cos(pa) * s * 0.48, Math.sin(pa) * s * 0.145, s * 0.042, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Cool glowing cyan eyes
  drawEyes(ctx, -s * 0.09, s * 0.09, -s * 0.04, s * 0.92, st, t, "#38BDF8", "#FFFFFF");
}

function drawKimi(ctx, s, st, t) {
  // Soft moon glow
  ctx.fillStyle = makeRadial(ctx, 0, 0, s * 0.08, 0, 0, s * 0.50, [
    [0, "rgba(96,165,250,0.34)"],
    [1, "rgba(37,99,235,0)"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0, s * 0.5, 0, Math.PI * 2);
  ctx.fill();

  // Crescent moon buddy path
  ctx.save();
  ctx.fillStyle = makeLinear(ctx, -s * 0.3, -s * 0.35, s * 0.25, s * 0.35, [
    [0, "#93C5FD"],
    [0.5, "#60A5FA"],
    [1, "#2563EB"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0, s * 0.34, Math.PI * 0.22, Math.PI * 1.78, false);
  ctx.quadraticCurveTo(-s * 0.06, 0, Math.cos(Math.PI * 0.22) * s * 0.34, Math.sin(Math.PI * 0.22) * s * 0.34);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = "rgba(224,242,254,0.8)";
  ctx.lineWidth = Math.max(1.2, s * 0.025);
  ctx.stroke();
  ctx.restore();

  // Orbiting mini star
  const sa = t * 1.9;
  const sx = s * 0.20 + Math.cos(sa) * s * 0.08;
  const sy = -s * 0.05 + Math.sin(sa) * s * 0.12;
  ctx.save();
  ctx.translate(sx, sy);
  ctx.rotate(t * 1.5);
  ctx.fillStyle = "#FDE68A";
  drawFourPointStar(ctx, s * 0.105, s * 0.036);
  ctx.fill();
  ctx.restore();

  drawBlush(ctx, -s * 0.20, -s * 0.04, s * 0.08, s * 0.72, "rgba(191,219,254,0.62)");
  drawEyes(ctx, -s * 0.20, -s * 0.08, -s * 0.01, s * 0.76, st, t, "#0C1A42");
  drawSmile(ctx, -s * 0.14, s * 0.08, s * 0.72, st, "#0C1A42");
}

function drawHexPath(ctx, r) {
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 3;
    const x = Math.cos(a) * r;
    const y = Math.sin(a) * r;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.closePath();
}

function drawQwen(ctx, s, st, t) {
  // Violet aurora hex-cube body
  drawHexPath(ctx, s * 0.36);
  ctx.fillStyle = makeLinear(ctx, -s * 0.32, -s * 0.36, s * 0.32, s * 0.36, [
    [0, "#A855F7"],
    [0.52, "#6366F1"],
    [1, "#4338CA"],
  ]);
  ctx.fill();
  ctx.strokeStyle = "rgba(237,233,254,0.82)";
  ctx.lineWidth = Math.max(1.4, s * 0.026);
  ctx.stroke();

  // Isometric cube inner facet lines
  ctx.save();
  ctx.strokeStyle = "rgba(255,255,255,0.28)";
  ctx.lineWidth = Math.max(1, s * 0.02);
  ctx.beginPath();
  ctx.moveTo(0, -s * 0.36);
  ctx.lineTo(0, 0);
  ctx.moveTo(Math.cos(Math.PI / 6) * s * 0.36, Math.sin(Math.PI / 6) * s * 0.36);
  ctx.lineTo(0, 0);
  ctx.moveTo(-Math.cos(Math.PI / 6) * s * 0.36, Math.sin(Math.PI / 6) * s * 0.36);
  ctx.lineTo(0, 0);
  ctx.stroke();

  // Top shimmering facet highlight
  ctx.fillStyle = "rgba(255,255,255,0.22)";
  ctx.beginPath();
  ctx.moveTo(0, -s * 0.34);
  ctx.lineTo(s * 0.29, -s * 0.17);
  ctx.lineTo(0, -s * 0.01);
  ctx.lineTo(-s * 0.29, -s * 0.17);
  ctx.closePath();
  ctx.fill();
  ctx.restore();

  // Floating corner sparkle
  const sp = 0.75 + Math.sin(t * 4) * 0.25;
  ctx.save();
  ctx.translate(s * 0.33, -s * 0.28);
  ctx.scale(sp, sp);
  ctx.fillStyle = "#F0ABFC";
  drawFourPointStar(ctx, s * 0.09, s * 0.028);
  ctx.fill();
  ctx.restore();

  drawBlush(ctx, -s * 0.13, s * 0.13, s * 0.09, s * 0.85, "rgba(240,171,252,0.52)");
  drawEyes(ctx, -s * 0.095, s * 0.095, s * 0.01, s * 0.92, st, t, "#FFFFFF", "#3B0764");
  drawSmile(ctx, 0, s * 0.10, s * 0.85, st, "#FFFFFF");
}

function drawOpenClaw(ctx, s, st, t) {
  const snip = Math.sin(t * (st === "code" || st === "celebrate" ? 10 : 3.2)) * 0.22;

  // Sweeping antennae
  ctx.save();
  ctx.strokeStyle = "#FB923C";
  ctx.lineWidth = Math.max(1.6, s * 0.032);
  ctx.lineCap = "round";
  for (const dir of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(dir * s * 0.09, -s * 0.24);
    ctx.quadraticCurveTo(dir * s * 0.22, -s * 0.44, dir * s * 0.34, -s * 0.38 + Math.sin(t * 4 + dir) * s * 0.04);
    ctx.stroke();
  }
  ctx.restore();

  // Twin waving pincer claws
  for (const dir of [-1, 1]) {
    ctx.save();
    ctx.translate(dir * s * 0.30, -s * 0.02);
    ctx.rotate(dir * (0.35 + snip));
    ctx.fillStyle = makeLinear(ctx, -s * 0.1, -s * 0.18, s * 0.1, s * 0.1, [
      [0, "#FB923C"],
      [1, "#EF4444"],
    ]);
    ctx.beginPath();
    ctx.arc(0, -s * 0.08, s * 0.135, 0.25 * Math.PI, 1.75 * Math.PI);
    ctx.lineTo(0, -s * 0.08);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "rgba(255,237,213,0.7)";
    ctx.lineWidth = Math.max(1.1, s * 0.02);
    ctx.stroke();
    ctx.restore();
  }

  // Segmented cute tail
  ctx.fillStyle = "#DC2626";
  rrect(ctx, -s * 0.16, s * 0.18, s * 0.32, s * 0.14, s * 0.07);
  ctx.fill();

  // Plump red-orange lobster body
  ctx.fillStyle = makeRadial(ctx, -s * 0.06, -s * 0.14, s * 0.04, 0, 0, s * 0.32, [
    [0, "#FDBA74"],
    [0.45, "#F97316"],
    [1, "#DC2626"],
  ]);
  rrect(ctx, -s * 0.26, -s * 0.26, s * 0.52, s * 0.48, s * 0.21);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,237,213,0.72)";
  ctx.lineWidth = Math.max(1.2, s * 0.024);
  ctx.stroke();

  drawBlush(ctx, -s * 0.13, s * 0.13, s * 0.05, s * 0.85, "rgba(254,215,170,0.58)");
  drawEyes(ctx, -s * 0.09, s * 0.09, -s * 0.04, s * 0.92, st, t, "#2A0A08");
  drawSmile(ctx, 0, s * 0.06, s * 0.82, st, "#2A0A08");
}

function drawGlm(ctx, s, st, t) {
  // Orbiting micro diamond shards
  for (let i = 0; i < 2; i++) {
    const a = t * 1.8 + i * Math.PI;
    ctx.fillStyle = "#67E8F9";
    ctx.beginPath();
    ctx.arc(Math.cos(a) * s * 0.42, Math.sin(a) * s * 0.16, s * 0.036, 0, Math.PI * 2);
    ctx.fill();
  }

  // Faceted diamond prism star core
  ctx.beginPath();
  ctx.moveTo(0, -s * 0.40);
  ctx.lineTo(s * 0.36, 0);
  ctx.lineTo(0, s * 0.38);
  ctx.lineTo(-s * 0.36, 0);
  ctx.closePath();
  ctx.fillStyle = makeLinear(ctx, -s * 0.32, -s * 0.36, s * 0.32, s * 0.36, [
    [0, "#3B82F6"],
    [0.5, "#06B6D4"],
    [1, "#22D3EE"],
  ]);
  ctx.fill();
  ctx.strokeStyle = "rgba(236,254,255,0.88)";
  ctx.lineWidth = Math.max(1.4, s * 0.026);
  ctx.stroke();

  // Crisp inner prism facets
  ctx.fillStyle = "rgba(255,255,255,0.28)";
  ctx.beginPath();
  ctx.moveTo(0, -s * 0.38);
  ctx.lineTo(s * 0.16, 0);
  ctx.lineTo(0, -s * 0.08);
  ctx.lineTo(-s * 0.16, 0);
  ctx.closePath();
  ctx.fill();

  drawBlush(ctx, -s * 0.12, s * 0.12, s * 0.075, s * 0.8, "rgba(165,243,252,0.55)");
  drawEyes(ctx, -s * 0.085, s * 0.085, -s * 0.005, s * 0.86, st, t, "#082F49");
  drawSmile(ctx, 0, s * 0.075, s * 0.82, st, "#082F49");
}

function drawMinimax(ctx, s, st, t) {
  const ampScale = st === "sleep" ? 0.35 : st === "code" || st === "celebrate" ? 1.25 : 0.85;

  // 5 bouncing soundwave equalizer bars crowning behind/above
  ctx.fillStyle = makeLinear(ctx, -s * 0.32, -s * 0.34, s * 0.32, s * 0.18, [
    [0, "#FB7185"],
    [1, "#F43F5E"],
  ]);
  for (let i = -2; i <= 2; i++) {
    const wave = 0.55 + 0.45 * Math.sin(t * 7.5 + i * 1.15);
    const bh = s * (0.18 + (i === 0 ? 0.18 : Math.abs(i) === 1 ? 0.13 : 0.07)) * (0.65 + wave * 0.45 * ampScale);
    rrect(ctx, i * s * 0.135 - s * 0.042, -s * 0.12 - bh * 0.62, s * 0.084, bh, s * 0.042);
    ctx.fill();
  }

  // Soft coral multimodal spirit body
  ctx.fillStyle = makeRadial(ctx, -s * 0.06, -s * 0.12, s * 0.04, 0, s * 0.04, s * 0.34, [
    [0, "#FDA4AF"],
    [0.5, "#FB7185"],
    [1, "#E11D48"],
  ]);
  ctx.beginPath();
  ctx.ellipse(0, s * 0.05, s * 0.31, s * 0.25, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,228,230,0.82)";
  ctx.lineWidth = Math.max(1.3, s * 0.024);
  ctx.stroke();

  drawBlush(ctx, -s * 0.13, s * 0.13, s * 0.11, s * 0.82, "rgba(255,241,242,0.58)");
  drawEyes(ctx, -s * 0.09, s * 0.09, s * 0.03, s * 0.88, st, t, "#4C0519");
  drawSmile(ctx, 0, s * 0.115, s * 0.82, st, "#4C0519");
}

function drawDoubao(ctx, s, st, t) {
  // Bouncy top hair-drop
  ctx.fillStyle = "#0EA5E9";
  ctx.beginPath();
  ctx.ellipse(s * 0.02, -s * 0.30, s * 0.07, s * 0.09, 0.35 + Math.sin(t * 4) * 0.12, 0, Math.PI * 2);
  ctx.fill();

  // Headset band arc
  ctx.strokeStyle = "#E0F2FE";
  ctx.lineWidth = Math.max(2.2, s * 0.055);
  ctx.beginPath();
  ctx.arc(0, -s * 0.02, s * 0.33, Math.PI * 1.06, Math.PI * 1.94);
  ctx.stroke();

  // Side headset ear-cups
  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = "#0284C7";
  ctx.lineWidth = Math.max(1.3, s * 0.024);
  for (const dir of [-1, 1]) {
    rrect(ctx, dir * s * 0.31 - s * 0.055, -s * 0.09, s * 0.11, s * 0.21, s * 0.055);
    ctx.fill();
    ctx.stroke();
  }

  // Round sky-blue bubbly chibi body
  ctx.fillStyle = makeRadial(ctx, -s * 0.08, -s * 0.14, s * 0.05, 0, 0, s * 0.36, [
    [0, "#BAE6FD"],
    [0.42, "#38BDF8"],
    [1, "#0EA5E9"],
  ]);
  ctx.beginPath();
  ctx.arc(0, 0.01 * s, s * 0.30, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.82)";
  ctx.lineWidth = Math.max(1.4, s * 0.024);
  ctx.stroke();

  // Specular bubble sheen
  ctx.fillStyle = "rgba(255,255,255,0.44)";
  ctx.beginPath();
  ctx.ellipse(-s * 0.10, -s * 0.14, s * 0.11, s * 0.05, -0.4, 0, Math.PI * 2);
  ctx.fill();

  drawBlush(ctx, -s * 0.14, s * 0.14, s * 0.075, s * 0.88, "rgba(255,143,171,0.52)");
  drawEyes(ctx, -s * 0.095, s * 0.095, -s * 0.015, s * 0.96, st, t, "#082F49");
  drawSmile(ctx, 0, s * 0.075, s * 0.9, st, "#082F49");
}

function drawCopilot(ctx, s, st, t) {
  // Small aviator antennae
  ctx.strokeStyle = "#22C55E";
  ctx.lineWidth = Math.max(1.6, s * 0.032);
  ctx.beginPath();
  ctx.moveTo(0, -s * 0.27);
  ctx.lineTo(0, -s * 0.37);
  ctx.stroke();
  ctx.fillStyle = "#58A6FF";
  ctx.beginPath();
  ctx.arc(0, -s * 0.39, s * 0.04, 0, Math.PI * 2);
  ctx.fill();

  // Side ear-bolts
  ctx.fillStyle = "#1E293B";
  for (const dir of [-1, 1]) {
    rrect(ctx, dir * s * 0.31 - s * 0.05, -s * 0.06, s * 0.10, s * 0.16, s * 0.04);
    ctx.fill();
  }

  // Helmet head body
  ctx.fillStyle = makeLinear(ctx, -s * 0.28, -s * 0.28, s * 0.28, s * 0.26, [
    [0, "#4ADE80"],
    [0.52, "#22C55E"],
    [1, "#16A34A"],
  ]);
  rrect(ctx, -s * 0.29, -s * 0.26, s * 0.58, s * 0.50, s * 0.22);
  ctx.fill();
  ctx.strokeStyle = "rgba(220,252,231,0.78)";
  ctx.lineWidth = Math.max(1.3, s * 0.025);
  ctx.stroke();

  // Dual-lens aviator goggles visor frame
  ctx.fillStyle = "#0F172A";
  rrect(ctx, -s * 0.26, -s * 0.11, s * 0.52, s * 0.22, s * 0.10);
  ctx.fill();

  // Dual luminous lenses
  const lensGrad = makeLinear(ctx, -s * 0.2, -s * 0.08, s * 0.2, s * 0.08, [
    [0, "#58A6FF"],
    [1, "#22C55E"],
  ]);
  ctx.fillStyle = lensGrad;
  for (const lx of [-s * 0.115, s * 0.115]) {
    rrect(ctx, lx - s * 0.095, -s * 0.078, s * 0.19, s * 0.156, s * 0.065);
    ctx.fill();
  }

  // Goggle reflection strips & animated pupils
  drawEyes(ctx, -s * 0.115, s * 0.115, 0, s * 0.84, st, t, "#05192D", "#FFFFFF");
  drawSmile(ctx, 0, s * 0.155, s * 0.72, st, "#052E16");
}

const DRAWERS = {
  deepseek: drawDeepseek,
  claude: drawClaude,
  gemini: drawGemini,
  openai: drawOpenAI,
  grok: drawGrok,
  kimi: drawKimi,
  qwen: drawQwen,
  openclaw: drawOpenClaw,
  glm: drawGlm,
  minimax: drawMinimax,
  doubao: drawDoubao,
  copilot: drawCopilot,
};

function drawStateOverlay(ctx, st, s, t) {
  ctx.save();
  if (st === "sleep") {
    ctx.font = `700 ${Math.max(8, Math.round(s * 0.18))}px ui-sans-serif, system-ui, sans-serif`;
    ctx.fillStyle = "rgba(186,230,253,0.92)";
    ctx.textAlign = "center";
    const floatY = (t * 0.6) % 1;
    ctx.globalAlpha = Math.max(0.25, 1 - floatY * 0.7);
    ctx.fillText("z", s * 0.24, -s * 0.28 - floatY * s * 0.16);
    ctx.globalAlpha = Math.max(0.2, 0.85 - floatY * 0.5);
    ctx.fillText("z", s * 0.35, -s * 0.40 - floatY * s * 0.14);
  } else if (st === "think") {
    for (let i = 0; i < 3; i++) {
      const a = t * 4 + i * ((Math.PI * 2) / 3);
      ctx.fillStyle = i % 2 === 0 ? "#FDE68A" : "#7DD3FC";
      ctx.beginPath();
      ctx.arc(s * 0.28 + Math.cos(a) * s * 0.08, -s * 0.36 + Math.sin(a) * s * 0.05, s * 0.036, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (st === "code") {
    ctx.font = `700 ${Math.max(8, Math.round(s * 0.16))}px ui-monospace, monospace`;
    ctx.fillStyle = "#6AE3FF";
    ctx.textAlign = "center";
    ctx.fillText("</>", 0, -s * 0.46 + Math.sin(t * 6) * s * 0.035);
  } else if (st === "celebrate") {
    for (let i = 0; i < 4; i++) {
      const a = -Math.PI * 0.85 + i * Math.PI * 0.24;
      const dist = s * (0.44 + 0.06 * Math.sin(t * 9 + i));
      ctx.save();
      ctx.translate(Math.cos(a) * dist, Math.sin(a) * dist - s * 0.06);
      ctx.fillStyle = i % 2 === 0 ? "#FDE047" : "#F472B6";
      drawFourPointStar(ctx, s * 0.065, s * 0.02);
      ctx.fill();
      ctx.restore();
    }
  } else if (st === "with_ball") {
    const bx = s * 0.25;
    const by = s * 0.10;
    ctx.fillStyle = makeRadial(ctx, bx - s * 0.03, by - s * 0.03, s * 0.01, bx, by, s * 0.12, [
      [0, "#FFFFFF"],
      [0.45, "#7DD3FC"],
      [1, "#818CF8"],
    ]);
    ctx.beginPath();
    ctx.arc(bx, by, s * 0.11, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.85)";
    ctx.lineWidth = Math.max(1, s * 0.018);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawAiMascot(ctx, id, state = "idle", t = 0, facing = 1, size = 56) {
  if (!ctx) return;
  const safeId = Object.prototype.hasOwnProperty.call(DRAWERS, id) ? id : "gemini";
  const st = normState(state);
  const time = typeof t === "number" && Number.isFinite(t) ? t : 0;
  const dir = facing < 0 ? -1 : 1;
  const s = typeof size === "number" && Number.isFinite(size) && size > 0 ? size : 56;

  // Grounded kinetic body transform per state
  let bobY = 0;
  let tilt = 0;
  let sx = 1;
  let sy = 1;
  if (st === "idle") {
    bobY = Math.sin(time * 2.6) * s * 0.035;
    sy = 1 + Math.sin(time * 2.6) * 0.025;
    sx = 1 - Math.sin(time * 2.6) * 0.02;
  } else if (st === "walk") {
    bobY = -Math.abs(Math.sin(time * 7.5)) * s * 0.08;
    tilt = Math.sin(time * 7.5) * 0.08;
  } else if (st === "run") {
    bobY = -Math.abs(Math.sin(time * 13)) * s * 0.12;
    tilt = 0.14 * dir;
    sx = 1.05;
    sy = 0.96;
  } else if (st === "think") {
    bobY = Math.sin(time * 3.0) * s * 0.04;
    tilt = -0.10 * dir + Math.sin(time * 1.9) * 0.05;
  } else if (st === "code") {
    bobY = -Math.abs(Math.sin(time * 11)) * s * 0.045;
    tilt = 0.06 * dir;
  } else if (st === "celebrate") {
    bobY = -Math.abs(Math.sin(time * 9.5)) * s * 0.18;
    tilt = Math.sin(time * 9.5) * 0.14;
    sx = 1.04;
    sy = 1.04;
  } else if (st === "sleep") {
    bobY = s * 0.08;
    sx = 1.08;
    sy = 0.84;
  } else if (st === "fall") {
    tilt = Math.sin(time * 12) * 0.18;
    sx = 0.92;
    sy = 1.10;
  } else if (st === "with_ball") {
    bobY = -Math.abs(Math.sin(time * 5.2)) * s * 0.06;
  }

  ctx.save();
  // Soft contact shadow directly below mascot feet
  const shadowScale = st === "fall" ? 0.65 : st === "celebrate" ? 0.78 : st === "sleep" ? 1.12 : 1;
  ctx.fillStyle = "rgba(4, 12, 28, 0.28)";
  ctx.beginPath();
  ctx.ellipse(0, s * 0.34, s * 0.26 * shadowScale, s * 0.065 * shadowScale, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.translate(0, bobY);
  ctx.rotate(tilt);
  ctx.scale(dir * sx, sy);
  DRAWERS[safeId](ctx, s, st, time);
  ctx.restore();

  // Unmirrored expressive state indicators (zZz, </>, sparkles, crystal ball)
  ctx.save();
  ctx.translate(0, bobY);
  drawStateOverlay(ctx, st, s, time);
  ctx.restore();
}
