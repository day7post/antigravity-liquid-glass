import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";
import {
  AI_MASCOT_CATALOG,
  AI_MASCOT_IDS,
  detectMascotFromModel,
  drawAiMascot,
} from "./ai_mascots.js";
import {
  DEFAULT_ROSTER,
  clampRoster,
  resolvePlatformOverlap,
  computeSafeBubbleRect,
  stepPlatformSpring,
  stepBall,
  stepPet,
} from "./physics.js";

// Keep identifiers discoverable for offline bundle diagnostics.
globalThis.AI_MASCOT_CATALOG = AI_MASCOT_CATALOG;

const CHIP_BRAND_LABELS = {
  deepseek: "DeepSeek",
  claude: "Clawd",
  gemini: "Gemini",
  openai: "OpenAI",
  grok: "Grok",
  kimi: "Kimi",
  qwen: "Qwen",
  openclaw: "OpenClaw",
  glm: "GLM",
  minimax: "MiniMax",
  doubao: "Doubao",
  copilot: "Copilot",
};

const ACTIVITY_TEXT = {
  idle: "待机",
  thinking: "思考中",
  coding: "编码中",
  celebrating: "庆祝中",
  resting: "小憩中",
};

const ACTIVITY_TO_POSE = {
  idle: "idle",
  thinking: "think",
  coding: "code",
  celebrating: "celebrate",
  resting: "sleep",
};

const DOCK_LABELS = {
  bottom: "任务栏底边",
  "window-top": "当前窗口顶边",
  top: "屏幕顶边",
};

const STORAGE_KEY = "liquid_glass_ai_mascots_v3";
const VALID_ACTIVITIES = new Set(Object.keys(ACTIVITY_TEXT));
const VALID_DOCK_EDGES = new Set(Object.keys(DOCK_LABELS));
const PLATFORM_GAP = 14;
const HEADER_SAFE_Y = 48;

const state = {
  roster: DEFAULT_ROSTER.map((p) => ({ ...p })),
  cursorChase: false,
  autoMatchModel: true,
  agentActivity: "idle",
  agentMessage: "",
  activeModel: "",
  overlayEnabled: false,
  dockEdge: "bottom",
  energy: 88,
  affection: 92,
  xp: 40,
  level: 1,
  refraction: 26,
  blur: 14,
  dispersion: 8,
  speed: 100,
  treats: 12,
  theme: "dark",
  focusSec: 25 * 60,
  focusRunning: false,
};

const clampNum = (v, lo, hi, fb) => {
  if (typeof v === "boolean") return fb;
  const n = Number(v);
  return Number.isFinite(n) ? Math.max(lo, Math.min(hi, Math.round(n))) : fb;
};

let mcpApp = null;
let mcpConnected = false;
let saveTimer = null;

function mergeServerState(patch) {
  if (!patch || typeof patch !== "object") return;
  if (Array.isArray(patch.roster)) state.roster = clampRoster(patch.roster, 4);
  if (typeof patch.cursorChase === "boolean") state.cursorChase = patch.cursorChase;
  if (typeof patch.autoMatchModel === "boolean") state.autoMatchModel = patch.autoMatchModel;
  if (typeof patch.overlayEnabled === "boolean") state.overlayEnabled = patch.overlayEnabled;
  if (typeof patch.dockEdge === "string" && VALID_DOCK_EDGES.has(patch.dockEdge)) {
    state.dockEdge = patch.dockEdge;
  }
  if (typeof patch.agentActivity === "string" && VALID_ACTIVITIES.has(patch.agentActivity)) {
    state.agentActivity = patch.agentActivity;
  }
  if (typeof patch.agentMessage === "string") state.agentMessage = patch.agentMessage.trim().slice(0, 80);
  if (typeof patch.activeModel === "string") state.activeModel = patch.activeModel.trim().slice(0, 64);
  state.energy = clampNum(patch.energy, 0, 100, state.energy);
  state.affection = clampNum(patch.affection, 0, 100, state.affection);
  state.xp = clampNum(patch.xp, 0, 999999, state.xp);
  state.refraction = clampNum(patch.refraction, 0, 60, state.refraction);
  state.blur = clampNum(patch.blur, 0, 32, state.blur);
  state.dispersion = clampNum(patch.dispersion, 0, 24, state.dispersion);
  state.speed = clampNum(patch.speed, 0, 250, state.speed);
  state.treats = clampNum(patch.treats, 0, 99999, state.treats);
  state.level = Math.max(1, 1 + Math.floor(state.xp / 50));
}

function loadLocal() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw);
    mergeServerState(parsed);
    if (parsed && (parsed.theme === "light" || parsed.theme === "dark")) state.theme = parsed.theme;
  } catch {
    // Ignore restricted storage contexts.
  }
}

function buildStatePayload() {
  return {
    roster: state.roster,
    cursorChase: state.cursorChase,
    autoMatchModel: state.autoMatchModel,
    agentActivity: state.agentActivity,
    agentMessage: state.agentMessage,
    activeModel: state.activeModel,
    overlayEnabled: state.overlayEnabled,
    dockEdge: state.dockEdge,
    energy: state.energy,
    affection: state.affection,
    xp: state.xp,
    refraction: state.refraction,
    blur: state.blur,
    dispersion: state.dispersion,
    speed: state.speed,
    treats: state.treats,
  };
}

function persistState() {
  state.level = Math.max(1, 1 + Math.floor(state.xp / 50));
  const payload = buildStatePayload();
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...payload, theme: state.theme }));
  } catch {
    // Ignore storage quota / sandbox blocks.
  }
  if (!mcpConnected || !mcpApp) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    const caps = mcpApp.getHostCapabilities?.() || {};
    if (!caps.serverTools) return;
    mcpApp.callServerTool({ name: "save_pet_state", arguments: buildStatePayload() }).catch(() => {});
  }, 240);
}

function setTheme(theme) {
  state.theme = theme === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = state.theme;
  const btn = document.getElementById("themeToggle");
  if (btn) btn.textContent = state.theme === "light" ? "晴空水银" : "深海极光";
}

function syncOptics() {
  const dispMap = document.getElementById("svgDispMap");
  if (dispMap) dispMap.setAttribute("scale", String(state.refraction));
  document.documentElement.style.setProperty("--lg-blur", `${state.blur}px`);
  document.documentElement.style.setProperty("--lg-disp", `${state.dispersion}px`);
  const pairs = [
    ["refractRange", "refractVal", state.refraction, "px"],
    ["blurRange", "blurVal", state.blur, "px"],
    ["dispRange", "dispVal", state.dispersion, "px"],
    ["speedRange", "speedVal", state.speed, "%"],
  ];
  for (const [inputId, valId, val, unit] of pairs) {
    const inp = document.getElementById(inputId);
    const out = document.getElementById(valId);
    if (inp) inp.value = String(val);
    if (out) out.textContent = `${val}${unit}`;
  }
}

function updateSpeech(text) {
  const el = document.getElementById("petSpeech");
  if (el && text) el.textContent = text;
}

function updateHud(speech) {
  state.level = Math.max(1, 1 + Math.floor(state.xp / 50));
  const setText = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  setText("petLevel", `Lv.${state.level}`);
  setText("energyText", `${state.energy}%`);
  setText("affectionText", `${state.affection}%`);
  setText("treatsText", String(state.treats));
  setText("rosterCount", String(state.roster.length));
  setText("platLensMeta", `${state.roster.length} 位 AI 伙伴 · 落地触发弹簧波纹`);
  setText("activityLabel", ACTIVITY_TEXT[state.agentActivity] || "待机");
  setText("platSyncState", state.agentActivity);
  setText("platSyncMsg", state.agentMessage || (state.activeModel ? `模型 ${state.activeModel}` : "等待 Antigravity Agent 状态同步"));

  const modelBadge = document.getElementById("activeModelBadge");
  if (modelBadge) {
    if (state.activeModel) {
      const matched = detectMascotFromModel(state.activeModel);
      modelBadge.style.display = "inline-flex";
      modelBadge.textContent = `${state.activeModel} · ${AI_MASCOT_CATALOG[matched].name}`;
    } else {
      modelBadge.style.display = "none";
    }
  }

  const dot = document.getElementById("activityDot");
  if (dot) dot.dataset.act = state.agentActivity;
  const eBar = document.getElementById("energyBar");
  const aBar = document.getElementById("affectionBar");
  if (eBar) eBar.style.width = `${state.energy}%`;
  if (aBar) aBar.style.width = `${state.affection}%`;

  const chaseBtn = document.getElementById("cursorChaseBtn");
  if (chaseBtn) {
    chaseBtn.classList.toggle("is-active", state.cursorChase);
    chaseBtn.setAttribute("aria-pressed", String(state.cursorChase));
  }
  const autoBtn = document.getElementById("autoMatchBtn");
  if (autoBtn) {
    autoBtn.classList.toggle("is-active", state.autoMatchModel);
    autoBtn.setAttribute("aria-pressed", String(state.autoMatchModel));
  }
  const ovBtn = document.getElementById("overlayToggleBtn");
  if (ovBtn) {
    ovBtn.textContent = state.overlayEnabled ? "关闭全屏桌宠" : "开启全屏透明桌宠";
    ovBtn.classList.toggle("is-active", state.overlayEnabled);
    ovBtn.setAttribute("aria-pressed", String(state.overlayEnabled));
  }
  const dockSel = document.getElementById("dockEdgeSelect");
  if (dockSel && dockSel.value !== state.dockEdge) dockSel.value = state.dockEdge;

  if (speech) updateSpeech(speech);
}

function drawRoundedRect(ctx, x, y, w, h, r) {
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

function bubbleOverlap(a, b) {
  return a.x < b.x + b.w + 6 && a.x + a.w + 6 > b.x && a.y < b.y + b.h + 4 && a.y + a.h + 4 > b.y;
}

function nudgeBubbleFree(rect, placed, bounds, topSafeY) {
  if (!placed.some((p) => bubbleOverlap(rect, p))) return rect;
  const minX = 8;
  const maxX = Math.max(minX, bounds.width - rect.w - 8);
  const minY = topSafeY;
  const maxY = Math.max(minY, bounds.height - rect.h - 8);
  const stepY = rect.h + 6;
  const stepX = Math.max(36, Math.round(rect.w * 0.55));
  const offsets = [
    [0, -stepY], [0, stepY], [-stepX, 0], [stepX, 0],
    [0, -stepY * 2], [0, stepY * 2], [-stepX, stepY], [stepX, stepY],
  ];
  for (const [dx, dy] of offsets) {
    const cand = {
      ...rect,
      x: Math.max(minX, Math.min(maxX, rect.x + dx)),
      y: Math.max(minY, Math.min(maxY, rect.y + dy)),
    };
    if (!placed.some((p) => bubbleOverlap(cand, p))) return cand;
  }
  return rect;
}

async function callOverlayTool(args, fallbackToast) {
  if (!mcpConnected || !mcpApp) {
    updateHud(fallbackToast || "请在 Antigravity 插件面板中打开，即可一键拉起原生全屏透明桌面桌宠");
    return false;
  }
  const caps = mcpApp.getHostCapabilities?.() || {};
  if (!caps.serverTools) {
    updateHud(fallbackToast || "当前宿主不支持 MCP Server Tools，已保留网页内物理互动模式");
    return false;
  }
  try {
    const res = await mcpApp.callServerTool({ name: "toggle_desktop_overlay", arguments: args });
    if (res?.structuredContent) mergeServerState(res.structuredContent);
    const msg = res?.content?.[0]?.text || "";
    updateHud(msg || undefined);
    return true;
  } catch {
    updateHud("全屏桌宠指令发送失败，请确认本机已安装 Python + Pillow");
    return false;
  }
}

function boot() {
  loadLocal();
  setTheme(state.theme);
  syncOptics();
  updateHud();

  const stage = document.getElementById("opticalStage");
  const causticCanvas = document.getElementById("causticCanvas");
  const cCtx = causticCanvas.getContext("2d");
  const mascotCanvas = document.getElementById("mascotCanvas");
  const mCtx = mascotCanvas.getContext("2d");
  const hitLayer = document.getElementById("petHitLayer");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const platforms = [
    {
      id: "platform-lens",
      el: document.getElementById("platform-lens"),
      baseW: 202,
      x: 28,
      y: 170,
      w: 202,
      h: 58,
      dx: 0,
      dy: 0,
      dipY: 0,
      dipVy: 0,
      dragging: false,
    },
    {
      id: "platform-sync",
      el: document.getElementById("platform-sync"),
      baseW: 224,
      x: 340,
      y: 248,
      w: 224,
      h: 58,
      dx: 0,
      dy: 0,
      dipY: 0,
      dipVy: 0,
      dragging: false,
    },
  ];

  const bounds = {
    width: Math.max(200, stage.clientWidth || 640),
    height: Math.max(200, stage.clientHeight || 400),
  };
  const ball = { active: false, x: 180, y: 80, vx: 0, vy: 0, radius: 12 };
  const pointer = { x: bounds.width * 0.5, y: bounds.height * 0.5 };
  let slingStart = null;
  let slingCurr = null;
  const particles = [];
  const ripples = [];
  const actors = new Map();
  let focusedActorId = null;

  function applyPlatformDOM() {
    for (const p of platforms) {
      p.el.style.left = `${p.x.toFixed(1)}px`;
      p.el.style.top = `${p.y.toFixed(1)}px`;
      p.el.style.width = `${p.w.toFixed(1)}px`;
      p.el.style.height = `${p.h.toFixed(1)}px`;
    }
  }

  function resolveAndSyncPlatforms(prevOverride = null) {
    const prev = prevOverride || platforms.map((p) => ({ x: p.x, y: p.y }));
    resolvePlatformOverlap(platforms, bounds, PLATFORM_GAP);
    platforms.forEach((p, idx) => {
      p.dx += p.x - prev[idx].x;
      p.dy += p.y - prev[idx].y;
    });
    applyPlatformDOM();
  }

  function spawnRipple(x, y, accent = null) {
    if (reducedMotion.matches) return;
    ripples.push({ x, y, life: 1, color: accent });
  }

  function spawnParticles(kind, count, x, y, color = null) {
    if (reducedMotion.matches) return;
    for (let i = 0; i < count; i++) {
      particles.push({
        kind,
        size: kind === "heart" ? 5.5 + Math.random() * 2.5 : 3.2 + Math.random() * 3.5,
        color: color || (kind === "heart" ? "#FF85C0" : "rgba(124,238,255,0.88)"),
        x: x + (Math.random() - 0.5) * 38,
        y: y + (Math.random() - 0.5) * 16,
        vx: (Math.random() - 0.5) * 110,
        vy: -52 - Math.random() * 88,
        life: 1,
      });
    }
  }

  function sayBubble(actor, text, duration = 3.1) {
    if (!actor || !text) return;
    actor.bubbleText = String(text).slice(0, 32);
    actor.bubbleTimer = duration;
  }

  function layoutStage() {
    bounds.width = Math.max(200, stage.clientWidth || 640);
    bounds.height = Math.max(200, stage.clientHeight || 400);
    for (const p of platforms) {
      p.w = Math.min(p.baseW, Math.max(128, bounds.width - 28));
      p.h = 58;
    }
    resolveAndSyncPlatforms();

    const dpr = Math.min(2, window.devicePixelRatio || 1);
    for (const [cv, ctx] of [[causticCanvas, cCtx], [mascotCanvas, mCtx]]) {
      cv.width = Math.max(1, Math.round(bounds.width * dpr));
      cv.height = Math.max(1, Math.round(bounds.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
  }

  function nextPetId(roster) {
    const used = new Set(roster.map((p) => p.id));
    let n = 1;
    while (used.has(`p${n}`)) n++;
    return `p${n}`;
  }

  function focusActor(actor) {
    if (!actor) return;
    focusedActorId = actor.id;
    actor.pulseTimer = 1.0;
    const spec = AI_MASCOT_CATALOG[actor.species];
    const moodKey = state.agentActivity === "thinking" ? "think"
      : state.agentActivity === "coding" ? "code"
      : state.agentActivity === "celebrating" ? "celebrate"
      : "idle";
    sayBubble(actor, spec.catchphrases[moodKey] || spec.catchphrases.idle, 3.2);
    spawnRipple(actor.x, actor.y, spec.accent);
    spawnParticles("bubble", 5, actor.x, actor.y - actor.height * 0.55, spec.accent);
    updateHud(`${spec.name}（${spec.brand}）：${spec.catchphrases[moodKey] || spec.catchphrases.idle}`);
  }

  function attachPetEvents(actor) {
    let downInfo = null;
    actor.el.addEventListener("pointerenter", () => { actor.hovered = true; });
    actor.el.addEventListener("pointerleave", () => { actor.hovered = false; });
    actor.el.addEventListener("focus", () => { actor.hovered = true; });
    actor.el.addEventListener("blur", () => { actor.hovered = false; });
    actor.el.addEventListener("pointerdown", (e) => {
      e.stopPropagation();
      actor.el.setPointerCapture(e.pointerId);
      actor.dragging = true;
      actor.grounded = false;
      actor.supportId = null;
      downInfo = { t: performance.now(), x: e.clientX, y: e.clientY };
    });
    actor.el.addEventListener("pointermove", (e) => {
      if (!actor.dragging) return;
      const rect = stage.getBoundingClientRect();
      actor.x = Math.max(24, Math.min(bounds.width - 24, e.clientX - rect.left));
      actor.y = Math.max(HEADER_SAFE_Y + 24, Math.min(bounds.height, e.clientY - rect.top + actor.height * 0.42));
    });
    const finishDrag = (e) => {
      if (!actor.dragging) return;
      actor.dragging = false;
      const spec = AI_MASCOT_CATALOG[actor.species];
      if (downInfo && performance.now() - downInfo.t < 240 && Math.hypot(e.clientX - downInfo.x, e.clientY - downInfo.y) < 8) {
        actor.state = "celebrate";
        actor.stateTimer = 1.25;
        actor.pulseTimer = 0.9;
        state.affection = Math.min(100, state.affection + 5);
        state.xp += 10;
        sayBubble(actor, spec.catchphrases.pet, 3.0);
        spawnParticles("heart", 5, actor.x, actor.y - actor.height * 0.6);
        updateHud(`轻抚 ${actor.name} · ${spec.catchphrases.pet}（亲密度 +5%）`);
        persistState();
      } else {
        actor.state = "fall";
        actor.vy = 110;
        spawnParticles("bubble", 3, actor.x, actor.y - 20, spec.accent);
      }
      downInfo = null;
    };
    actor.el.addEventListener("pointerup", finishDrag);
    actor.el.addEventListener("pointercancel", finishDrag);
    actor.el.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        actor.grounded = false;
        actor.supportId = null;
        actor.vy = -420;
        actor.state = "jump";
        state.affection = Math.min(100, state.affection + 3);
        sayBubble(actor, AI_MASCOT_CATALOG[actor.species].catchphrases.celebrate, 2.4);
        updateHud(`${actor.name} 开心跃起！`);
        persistState();
      }
    });
  }

  function createActor(item, idx) {
    const spec = AI_MASCOT_CATALOG[item.species] || AI_MASCOT_CATALOG.gemini;
    const drawSize = 58;
    const el = document.createElement("button");
    el.type = "button";
    el.className = "pet-hit";
    el.style.width = `${drawSize}px`;
    el.style.height = `${drawSize}px`;
    el.setAttribute("aria-label", `${item.name} (${spec.brand})，点击互动、按空格跳跃或拖拽到玻璃平台`);
    hitLayer.appendChild(el);

    const targetPlat = platforms[idx % platforms.length];
    const startX = idx < 2 && targetPlat
      ? targetPlat.x + targetPlat.w * 0.5
      : bounds.width * (0.28 + (idx % 3) * 0.22);
    const startY = idx < 2 && targetPlat ? targetPlat.y : bounds.height;

    const actor = {
      id: item.id,
      species: item.species,
      name: item.name,
      el,
      x: Math.max(40, Math.min(bounds.width - 40, startX)),
      y: startY,
      vx: 0,
      vy: 0,
      width: drawSize,
      height: drawSize,
      facing: idx % 2 === 0 ? 1 : -1,
      grounded: true,
      supportId: idx < 2 && targetPlat ? targetPlat.id : null,
      state: "idle",
      dragging: false,
      hovered: false,
      stateTimer: 1.0 + Math.random() * 1.6,
      ballTimer: 0,
      pointerIdleTime: 0,
      lastPointerX: null,
      lastPointerY: null,
      chaseKey: "idle",
      chaseFrame: 0,
      chaseFrameTimer: 0,
      tile: [3, 3],
      bubbleText: idx === 0 ? spec.catchphrases.idle : "",
      bubbleTimer: idx === 0 ? 3.8 : 0,
      pulseTimer: 0,
      animPhase: idx * 1.37,
    };
    attachPetEvents(actor);
    return actor;
  }

  function renderChipThumbs() {
    document.querySelectorAll("canvas.mascot-thumb").forEach((cv) => {
      const sid = cv.dataset.mascotId;
      const ctx = cv.getContext("2d");
      if (!ctx || !sid) return;
      ctx.clearRect(0, 0, cv.width, cv.height);
      ctx.save();
      ctx.translate(cv.width * 0.5, cv.height * 0.54);
      drawAiMascot(ctx, sid, "idle", 0.35, 1, cv.width * 0.88);
      ctx.restore();
    });
  }

  function syncRosterUI() {
    const pills = document.getElementById("rosterPills");
    const grid = document.getElementById("mascotGrid");
    const activeSpecies = new Set(state.roster.map((r) => r.species));
    const full = state.roster.length >= 4;

    if (pills) {
      pills.replaceChildren();
      for (const item of state.roster) {
        const spec = AI_MASCOT_CATALOG[item.species] || AI_MASCOT_CATALOG.gemini;
        const pill = document.createElement("span");
        pill.className = "roster-pill";
        const dot = document.createElement("span");
        dot.className = "roster-dot";
        dot.style.background = spec.accent;
        const label = document.createElement("span");
        label.textContent = item.name;
        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "roster-remove";
        rm.textContent = "×";
        rm.disabled = state.roster.length <= 1;
        rm.setAttribute("aria-label", `移除 ${item.name}`);
        rm.addEventListener("click", () => {
          if (state.roster.length <= 1) return;
          state.roster = clampRoster(state.roster.filter((p) => p.id !== item.id), 4);
          syncActorsFromRoster();
          updateHud(`已送走 ${item.name}`);
          persistState();
        });
        pill.append(dot, label, rm);
        pills.appendChild(pill);
      }
    }

    if (grid) {
      grid.replaceChildren();
      for (const sid of AI_MASCOT_IDS) {
        const spec = AI_MASCOT_CATALOG[sid];
        const isActive = activeSpecies.has(sid);
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = isActive ? "mascot-chip is-selected" : "mascot-chip";
        btn.style.setProperty("--chip-accent", spec.accent);
        btn.dataset.mascotId = sid;
        btn.disabled = full && !isActive;
        btn.setAttribute("aria-pressed", String(isActive));
        btn.setAttribute(
          "aria-label",
          isActive ? `聚焦 ${spec.name} ${CHIP_BRAND_LABELS[sid]}` : full ? "阵容已满 4 位" : `添加 ${spec.name} ${CHIP_BRAND_LABELS[sid]}`,
        );

        const cv = document.createElement("canvas");
        cv.className = "mascot-thumb";
        cv.width = 56;
        cv.height = 56;
        cv.dataset.mascotId = sid;

        const meta = document.createElement("span");
        meta.className = "mascot-chip-meta";
        const nameEl = document.createElement("span");
        nameEl.className = "mascot-chip-name";
        nameEl.textContent = spec.name;
        const brandEl = document.createElement("span");
        brandEl.className = "mascot-chip-brand";
        brandEl.textContent = CHIP_BRAND_LABELS[sid] || spec.shortLabel;
        meta.append(nameEl, brandEl);

        btn.append(cv, meta);
        btn.addEventListener("click", () => {
          const existing = [...actors.values()].find((a) => a.species === sid);
          if (existing) {
            focusActor(existing);
            return;
          }
          if (state.roster.length >= 4) {
            updateHud("阵容已满 4 位，先点 × 移除一位即可召唤新伙伴");
            return;
          }
          const newId = nextPetId(state.roster);
          state.roster = clampRoster([...state.roster, { id: newId, species: sid, name: spec.name }], 4);
          syncActorsFromRoster();
          const created = actors.get(newId);
          focusActor(created);
          persistState();
        });
        grid.appendChild(btn);
      }
      renderChipThumbs();
    }
  }

  function syncActorsFromRoster() {
    state.roster = clampRoster(state.roster, 4);
    const keepIds = new Set(state.roster.map((r) => r.id));
    for (const [id, act] of actors) {
      if (!keepIds.has(id)) {
        act.el.remove();
        actors.delete(id);
      }
    }
    state.roster.forEach((item, idx) => {
      const existing = actors.get(item.id);
      if (existing && existing.species === item.species) {
        existing.name = item.name;
      } else {
        if (existing) existing.el.remove();
        actors.set(item.id, createActor(item, idx));
      }
    });
    syncRosterUI();
    updateHud();
  }

  // Draggable Liquid Glass platforms with strict real-time non-overlap resolution
  for (const p of platforms) {
    let grabOffset = null;
    p.el.addEventListener("pointerdown", (e) => {
      e.stopPropagation();
      p.el.setPointerCapture(e.pointerId);
      p.dragging = true;
      grabOffset = { x: e.clientX - p.x, y: e.clientY - p.y };
    });
    p.el.addEventListener("pointermove", (e) => {
      if (!p.dragging || !grabOffset) return;
      const prev = platforms.map((pl) => ({ x: pl.x, y: pl.y }));
      p.x = e.clientX - grabOffset.x;
      p.y = e.clientY - grabOffset.y;
      resolveAndSyncPlatforms(prev);
    });
    const endPlat = () => {
      p.dragging = false;
      grabOffset = null;
      resolveAndSyncPlatforms();
    };
    p.el.addEventListener("pointerup", endPlat);
    p.el.addEventListener("pointercancel", endPlat);
  }

  // Empty-stage pointer slingshot for tossing the refractive glass ball
  stage.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".glass-platform, .pet-hit, button, input, select")) return;
    const rect = stage.getBoundingClientRect();
    slingStart = { x: e.clientX - rect.left, y: Math.max(HEADER_SAFE_Y + 12, e.clientY - rect.top) };
    slingCurr = { ...slingStart };
    stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener("pointermove", (e) => {
    const rect = stage.getBoundingClientRect();
    pointer.x = e.clientX - rect.left;
    pointer.y = e.clientY - rect.top;
    if (slingStart) slingCurr = { x: pointer.x, y: pointer.y };
  });
  const releaseSling = () => {
    if (!slingStart || !slingCurr) return;
    const vx = Math.max(-1600, Math.min(1600, (slingStart.x - slingCurr.x) * 5.8));
    const vy = Math.max(-1600, Math.min(1200, (slingStart.y - slingCurr.y) * 5.8));
    if (Math.hypot(vx, vy) > 90) {
      ball.active = true;
      ball.x = slingStart.x;
      ball.y = slingStart.y;
      ball.vx = vx;
      ball.vy = vy;
      state.xp += 12;
      state.affection = Math.min(100, state.affection + 4);
      updateHud("弹射折射球！全员追逐中");
      persistState();
    }
    slingStart = null;
    slingCurr = null;
  };
  stage.addEventListener("pointerup", releaseSling);
  stage.addEventListener("pointercancel", releaseSling);

  document.addEventListener("pointermove", (e) => {
    document.querySelectorAll(".glass-card, .glass-platform").forEach((card) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${(e.clientX - r.left).toFixed(1)}px`);
      card.style.setProperty("--my", `${(e.clientY - r.top).toFixed(1)}px`);
    });
  });

  // Topbar & Action Dock Controls
  document.getElementById("overlayToggleBtn")?.addEventListener("click", async () => {
    const targetEnabled = !state.overlayEnabled;
    const ok = await callOverlayTool(
      { enabled: targetEnabled, dockEdge: state.dockEdge },
      "当前为独立网页预览模式（GitHub Pages）。在 Antigravity 中启用插件即可一键拉起原生 Windows 全屏透明桌宠！",
    );
    if (ok) persistState();
  });

  document.getElementById("dockEdgeSelect")?.addEventListener("change", async (e) => {
    const nextEdge = e.target.value;
    if (!VALID_DOCK_EDGES.has(nextEdge)) return;
    state.dockEdge = nextEdge;
    updateHud(`停靠位置已切换为：${DOCK_LABELS[nextEdge]}`);
    persistState();
    if (state.overlayEnabled && mcpConnected) {
      await callOverlayTool({ enabled: true, dockEdge: nextEdge });
    }
  });

  document.getElementById("autoMatchBtn")?.addEventListener("click", () => {
    state.autoMatchModel = !state.autoMatchModel;
    updateHud(state.autoMatchModel ? "已开启自动匹配对话模型（切换模型时自动上场对应官方桌宠）" : "已关闭自动匹配，保留当前自定义阵容");
    persistState();
  });

  document.getElementById("throwBallBtn")?.addEventListener("click", () => {
    const fromLeft = Math.random() < 0.5;
    ball.active = true;
    ball.x = fromLeft ? 56 : Math.max(80, bounds.width - 56);
    ball.y = Math.max(HEADER_SAFE_Y + 34, 88);
    ball.vx = (fromLeft ? 1 : -1) * (340 + Math.random() * 240);
    ball.vy = -240 - Math.random() * 140;
    state.energy = Math.max(10, state.energy - 4);
    state.affection = Math.min(100, state.affection + 8);
    state.xp += 16;
    spawnRipple(ball.x, ball.y);
    updateHud(state.overlayEnabled ? "已向舞台与全屏桌宠同步抛出折射球！" : "抛出一颗折射球，看哪位 AI 伙伴先接住");
    persistState();
    if (state.overlayEnabled && mcpConnected) {
      callOverlayTool({ enabled: true, action: "ball", dockEdge: state.dockEdge });
    }
  });

  document.getElementById("feedBtn")?.addEventListener("click", () => {
    state.energy = Math.min(100, state.energy + 14);
    state.affection = Math.min(100, state.affection + 6);
    state.xp += 15;
    state.treats += 1;
    for (const act of actors.values()) {
      act.state = "celebrate";
      act.stateTimer = 1.2;
      sayBubble(act, "晶露真甜！", 2.4);
      spawnParticles("bubble", 4, act.x, act.y - act.height * 0.5, AI_MASCOT_CATALOG[act.species].accent);
    }
    updateHud("投喂星光晶露，全员活力充盈！");
    persistState();
    if (state.overlayEnabled && mcpConnected) {
      callOverlayTool({ enabled: true, action: "feed", dockEdge: state.dockEdge });
    }
  });

  document.getElementById("cursorChaseBtn")?.addEventListener("click", () => {
    state.cursorChase = !state.cursorChase;
    updateHud(state.cursorChase ? "追鼠模式已开启，所有在场 AI 桌宠开启 8 向光标追逐（静止 >4s 自动小憩）" : "追鼠模式已关闭，伙伴回归液态玻璃平台物理");
    persistState();
  });

  document.getElementById("jumpAllBtn")?.addEventListener("click", () => {
    const list = [...actors.values()];
    list.forEach((act, idx) => {
      const target = platforms[idx % platforms.length];
      act.grounded = false;
      act.supportId = null;
      act.x = Math.max(40, Math.min(bounds.width - 40, target.x + target.w * (0.28 + (idx % 2) * 0.44)));
      act.y = Math.max(HEADER_SAFE_Y + 26, target.y - 84);
      act.vx = 0;
      act.vy = 140;
      act.state = "jump";
    });
    updateHud("全员跃上液态玻璃平台！");
  });

  document.getElementById("petAllBtn")?.addEventListener("click", () => {
    state.affection = Math.min(100, state.affection + 8);
    state.xp += 12;
    for (const act of actors.values()) {
      act.state = "celebrate";
      act.stateTimer = 1.25;
      sayBubble(act, AI_MASCOT_CATALOG[act.species].catchphrases.pet, 2.8);
      spawnParticles("heart", 4, act.x, act.y - act.height * 0.6);
    }
    updateHud("轻抚了每位 AI 伙伴，棱镜微光亮起");
    persistState();
    if (state.overlayEnabled && mcpConnected) {
      callOverlayTool({ enabled: true, action: "pet", dockEdge: state.dockEdge });
    }
  });

  document.getElementById("themeToggle")?.addEventListener("click", () => {
    setTheme(state.theme === "dark" ? "light" : "dark");
    persistState();
  });

  for (const [id, key] of [
    ["refractRange", "refraction"],
    ["blurRange", "blur"],
    ["dispRange", "dispersion"],
    ["speedRange", "speed"],
  ]) {
    document.getElementById(id)?.addEventListener("input", (e) => {
      state[key] = Number(e.target.value);
      syncOptics();
      persistState();
    });
  }

  const focusBtn = document.getElementById("focusToggleBtn");
  const focusText = document.getElementById("focusTimerText");
  setInterval(() => {
    if (!state.focusRunning) return;
    if (state.focusSec > 0) {
      state.focusSec -= 1;
      const mm = String(Math.floor(state.focusSec / 60)).padStart(2, "0");
      const ss = String(state.focusSec % 60).padStart(2, "0");
      if (focusText) focusText.textContent = `${mm}:${ss}`;
    } else {
      state.focusRunning = false;
      state.focusSec = 25 * 60;
      state.xp += 50;
      if (focusText) focusText.textContent = "25:00";
      if (focusBtn) focusBtn.textContent = "开启陪伴专注";
      for (const act of actors.values()) spawnParticles("heart", 5, act.x, act.y - 36);
      updateHud("25 分钟专注达成！全员为你喝彩");
      persistState();
    }
  }, 1000);

  focusBtn?.addEventListener("click", () => {
    state.focusRunning = !state.focusRunning;
    focusBtn.textContent = state.focusRunning ? "暂停专注计时" : "开启陪伴专注";
    updateHud(state.focusRunning ? "进入专注陪伴模式" : "休息一下，陪 AI 伙伴玩会儿球");
  });

  document.getElementById("chatPingBtn")?.addEventListener("click", async () => {
    if (!mcpApp) return;
    const names = state.roster.map((p) => p.name).join("、");
    await mcpApp.sendMessage({
      role: "user",
      content: [{ type: "text", text: `我的 AI 官方液态桌宠（${names}）Lv.${state.level}，亲密度 ${state.affection}%，当前状态：${ACTIVITY_TEXT[state.agentActivity]}！` }],
    }).catch(() => {});
  });

  layoutStage();
  syncActorsFromRoster();
  window.addEventListener("resize", layoutStage);
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(layoutStage).observe(stage);
  }

  let phase = 0;
  let elapsed = 0;
  let lastTs = performance.now();

  function drawGlassBall(ctx, light) {
    if (!ball.active) return;
    ctx.save();
    const g = ctx.createRadialGradient(
      ball.x - ball.radius * 0.32, ball.y - ball.radius * 0.34, 1,
      ball.x, ball.y, ball.radius,
    );
    g.addColorStop(0, "rgba(255,255,255,0.98)");
    g.addColorStop(0.42, light ? "rgba(14,165,233,0.68)" : "rgba(92,225,255,0.68)");
    g.addColorStop(0.76, "rgba(155,140,255,0.52)");
    g.addColorStop(1, "rgba(255,133,192,0.72)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(ball.x, ball.y, ball.radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.9)";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();
  }

  function drawBubble(ctx, rect, text, light, accent) {
    ctx.save();
    drawRoundedRect(ctx, rect.x, rect.y, rect.w, rect.h, 11);
    ctx.fillStyle = light ? "rgba(255,255,255,0.92)" : "rgba(15,23,42,0.88)";
    ctx.fill();
    ctx.strokeStyle = accent || (light ? "rgba(2,132,199,0.45)" : "rgba(92,225,255,0.50)");
    ctx.lineWidth = 1.25;
    ctx.stroke();

    // Small directional pointer tail
    const tx = rect.x + rect.tailX;
    const baseY = rect.tailSide === "top" ? rect.y : rect.y + rect.h;
    const tipY = rect.tailSide === "top" ? rect.y - 5 : rect.y + rect.h + 5;
    ctx.beginPath();
    ctx.moveTo(tx - 4, baseY);
    ctx.lineTo(tx, tipY);
    ctx.lineTo(tx + 4, baseY);
    ctx.closePath();
    ctx.fillStyle = light ? "rgba(255,255,255,0.92)" : "rgba(15,23,42,0.88)";
    ctx.fill();

    ctx.fillStyle = light ? "#0C1A2E" : "#ECF4FF";
    ctx.font = '600 11px "Inter","PingFang SC","Microsoft YaHei",system-ui,sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, rect.x + rect.w * 0.5, rect.y + rect.h * 0.5 + 0.5, rect.w - 14);
    ctx.restore();
  }

  function frame(ts) {
    const dt = Math.max(0.001, Math.min(0.05, (ts - lastTs) / 1000));
    lastTs = ts;
    const isReduced = reducedMotion.matches;
    const speedFactor = isReduced ? 0 : state.speed / 100;
    phase += dt * speedFactor;
    elapsed += isReduced ? 0 : dt;

    const light = state.theme === "light";

    // 1. Render caustic aurora ribbons behind Liquid Glass platforms so backdrop-filter refracts them
    cCtx.clearRect(0, 0, bounds.width, bounds.height);
    const ribbons = light
      ? ["rgba(2,132,199,0.22)", "rgba(99,102,241,0.18)", "rgba(236,72,153,0.14)", "rgba(16,185,129,0.12)"]
      : ["rgba(92,225,255,0.26)", "rgba(139,124,255,0.24)", "rgba(255,126,182,0.18)", "rgba(74,232,165,0.15)"];
    for (let i = 0; i < ribbons.length; i++) {
      cCtx.beginPath();
      cCtx.lineWidth = 28 - i * 4;
      cCtx.lineCap = "round";
      cCtx.strokeStyle = ribbons[i];
      for (let x = -12; x <= bounds.width + 12; x += 18) {
        const y = bounds.height * (0.28 + i * 0.16) + Math.sin(x * 0.012 + phase * (1.1 + i * 0.24) + i * 1.5) * 22;
        if (x === -12) cCtx.moveTo(x, y);
        else cCtx.lineTo(x, y);
      }
      cCtx.stroke();
    }

    // 2. Step ball physics (anti-tunneling sub-steps)
    const stepDt = isReduced ? Math.min(dt, 0.033) : dt;
    const ballRes = stepBall(ball, platforms, bounds, stepDt);
    for (const imp of ballRes.impacts) {
      if (imp.platformId !== "floor" && imp.speed > 90) spawnRipple(imp.x, imp.y);
    }

    // 3. Clear & render foreground Canvas 2D layer (mascots, ball, slingshot, ripples, particles, bubbles)
    mCtx.clearRect(0, 0, bounds.width, bounds.height);

    if (slingStart && slingCurr) {
      mCtx.save();
      mCtx.strokeStyle = light ? "rgba(0,102,178,0.65)" : "rgba(92,225,255,0.82)";
      mCtx.lineWidth = 2;
      mCtx.setLineDash([5, 5]);
      mCtx.beginPath();
      mCtx.moveTo(slingStart.x, slingStart.y);
      mCtx.lineTo(slingCurr.x, slingCurr.y);
      mCtx.stroke();
      mCtx.beginPath();
      mCtx.arc(slingStart.x, slingStart.y, 11, 0, Math.PI * 2);
      mCtx.fillStyle = "rgba(92,225,255,0.34)";
      mCtx.fill();
      mCtx.restore();
    }

    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i];
      rp.life -= dt * 1.8;
      if (rp.life <= 0) {
        ripples.splice(i, 1);
        continue;
      }
      const rad = 10 + (1 - rp.life) * 34;
      mCtx.save();
      mCtx.globalAlpha = Math.max(0, rp.life * 0.85);
      mCtx.strokeStyle = rp.color || (light ? "#0284C7" : "#5CE1FF");
      mCtx.lineWidth = 2;
      mCtx.beginPath();
      mCtx.arc(rp.x, rp.y, rad, 0, Math.PI * 2);
      mCtx.stroke();
      mCtx.restore();
    }

    const agentPose = ACTIVITY_TO_POSE[state.agentActivity] || "idle";
    const placedBubbles = [];
    const actorList = [...actors.values()];

    for (let idx = 0; idx < actorList.length; idx++) {
      const act = actorList[idx];
      const petRes = stepPet(act, platforms, ball, pointer, state.cursorChase, bounds, stepDt, { reducedMotion: isReduced });
      const spec = AI_MASCOT_CATALOG[act.species] || AI_MASCOT_CATALOG.gemini;
      if (petRes.landedPlatformId && petRes.landedPlatformId !== "floor") {
        spawnRipple(act.x, act.y, spec.accent);
      }
      if (petRes.caughtBall) {
        state.xp += 20;
        state.affection = Math.min(100, state.affection + 8);
        sayBubble(act, petRes.speech, 2.8);
        spawnParticles("heart", 7, act.x, act.y - act.height * 0.55);
        updateHud(petRes.speech);
        persistState();
      }
      if (act.bubbleTimer > 0) act.bubbleTimer = Math.max(0, act.bubbleTimer - dt);
      if (act.pulseTimer > 0) act.pulseTimer = Math.max(0, act.pulseTimer - dt);

      const sup = act.supportId ? platforms.find((p) => p.id === act.supportId) : null;
      const visualDip = sup && !isReduced ? sup.dipY : 0;
      const drawY = act.y + visualDip;

      // Keep invisible hit button aligned for pointer drag/click & keyboard accessibility
      act.el.style.transform = `translate3d(${(act.x - act.width * 0.5).toFixed(1)}px, ${(drawY - act.height).toFixed(1)}px, 0)`;

      // Soft refractive accent glow grounded under mascot
      const centerY = drawY - act.height * 0.44;
      const auraGrad = mCtx.createRadialGradient(act.x, centerY, 4, act.x, centerY, act.width * 0.62);
      auraGrad.addColorStop(0, `${spec.accent}${focusedActorId === act.id || act.pulseTimer > 0 ? "55" : "2E"}`);
      auraGrad.addColorStop(1, `${spec.accent}00`);
      mCtx.fillStyle = auraGrad;
      mCtx.beginPath();
      mCtx.arc(act.x, centerY, act.width * 0.62, 0, Math.PI * 2);
      mCtx.fill();

      const drawPose = act.state === "idle" && agentPose !== "idle" && !state.cursorChase ? agentPose : act.state;
      const pulseScale = act.pulseTimer > 0 ? 1 + Math.sin(act.pulseTimer * Math.PI) * 0.14 : 1;
      mCtx.save();
      mCtx.translate(act.x, centerY);
      mCtx.scale(pulseScale, pulseScale);
      drawAiMascot(mCtx, act.species, drawPose, elapsed + act.animPhase, act.facing, act.width * 0.94);
      mCtx.restore();

      // Determine non-overlapping safe speech bubble or hover badge
      const bubbleMsg = act.bubbleTimer > 0
        ? act.bubbleText
        : (idx === 0 && state.agentMessage ? state.agentMessage : (act.hovered || focusedActorId === act.id ? `${act.name} · ${CHIP_BRAND_LABELS[act.species]}` : ""));
      if (bubbleMsg) {
        mCtx.font = '600 11px "Inter","PingFang SC","Microsoft YaHei",system-ui,sans-serif';
        const textW = Math.ceil(mCtx.measureText(bubbleMsg).width);
        const bw = Math.max(66, Math.min(240, textW + 22));
        const bh = 24;
        const baseRect = computeSafeBubbleRect(
          { x: act.x, y: drawY, height: act.height },
          bw,
          bh,
          bounds,
          HEADER_SAFE_Y,
        );
        const safeRect = nudgeBubbleFree(baseRect, placedBubbles, bounds, HEADER_SAFE_Y);
        placedBubbles.push(safeRect);
        drawBubble(mCtx, safeRect, bubbleMsg, light, spec.accent);
      }
    }

    drawGlassBall(mCtx, light);

    for (let i = particles.length - 1; i >= 0; i--) {
      const pt = particles[i];
      pt.x += pt.vx * dt;
      pt.y += pt.vy * dt;
      pt.life -= dt * 1.45;
      if (pt.life <= 0) {
        particles.splice(i, 1);
        continue;
      }
      mCtx.save();
      mCtx.globalAlpha = Math.max(0, pt.life);
      mCtx.fillStyle = pt.color;
      mCtx.beginPath();
      mCtx.arc(pt.x, pt.y, pt.size, 0, Math.PI * 2);
      mCtx.fill();
      mCtx.restore();
    }

    // 4. Step damped Hookean springs on Liquid Glass platforms & clear drag deltas
    for (const p of platforms) {
      stepPlatformSpring(p, dt);
      p.el.style.transform = isReduced ? "none" : `translate3d(0, ${p.dipY.toFixed(2)}px, 0)`;
      p.dx = 0;
      p.dy = 0;
    }

    requestAnimationFrame(frame);
  }

  requestAnimationFrame(frame);

  const rtInput = document.getElementById("rtInput");
  const rtStartBtn = document.getElementById("rtStartBtn");
  const rtReplyBtn = document.getElementById("rtReplyBtn");
  const rtClearBtn = document.getElementById("rtClearBtn");
  const rtFeed = document.getElementById("rtFeed");
  const rtBridgeStatus = document.getElementById("rtBridgeStatus");
  let rtBusy = false;

  function renderRoundtable(rt) {
    if (!rtFeed || !rt) return;
    if (rtBridgeStatus && typeof rt.clawdBridgeOnline === "boolean") {
      rtBridgeStatus.textContent = rt.clawdBridgeOnline ? "Clawd on Desk 联动在线" : "本地独立群聊模式";
    }
    const msgs = Array.isArray(rt.messages) ? rt.messages : [];
    rtFeed.textContent = "";
    if (!msgs.length) {
      const empty = document.createElement("div");
      empty.className = "rt-msg";
      empty.style.opacity = "0.75";
      empty.textContent = "输入话题点击「发起多 AI 互聊」，让大肥鱼、小克、哈希仙人、星灵互相讨论。";
      rtFeed.appendChild(empty);
      return;
    }
    for (const m of msgs) {
      const box = document.createElement("div");
      box.className = "rt-msg";
      const spInfo = AI_MASCOT_CATALOG[m.speaker];
      if (spInfo) box.style.borderLeft = `3px solid ${spInfo.accent}`;
      const head = document.createElement("div");
      head.className = "rt-msg-head";
      const nameSpan = document.createElement("span");
      nameSpan.textContent = m.name || m.speaker || "AI";
      if (spInfo) nameSpan.style.color = spInfo.accent;
      const engSpan = document.createElement("span");
      engSpan.className = "rt-engine";
      engSpan.textContent = m.engine || "";
      head.append(nameSpan, engSpan);
      const body = document.createElement("div");
      body.textContent = m.text || "";
      box.append(head, body);
      rtFeed.appendChild(box);
    }
    rtFeed.scrollTop = rtFeed.scrollHeight;
    const latest = msgs[msgs.length - 1];
    if (latest && latest.speaker && latest.speaker !== "user") {
      for (const act of actors.values()) {
        if (act.species === latest.speaker) {
          act.state = "celebrate";
          sayBubble(act, latest.text.slice(0, 26), 4.0);
          spawnParticles("heart", 4, act.x, act.y - 32, AI_MASCOT_CATALOG[act.species]?.accent);
        }
      }
    }
  }

  async function triggerRoundtable(mode) {
    if (rtBusy) return;
    const txt = (rtInput?.value || "").trim();
    const speakers = [...new Set(state.roster.map((p) => p.species))];
    if (speakers.length < 2) {
      for (const id of ["deepseek", "claude", "openai"]) {
        if (!speakers.includes(id)) speakers.push(id);
        if (speakers.length >= 2) break;
      }
    }
    if (!mcpConnected || !mcpApp) {
      updateHud("请在 Antigravity 内打开面板以调用本机多 AI 互聊引擎");
      return;
    }
    const caps = mcpApp.getHostCapabilities?.() || {};
    if (!caps.serverTools) return;
    rtBusy = true;
    if (rtStartBtn) rtStartBtn.disabled = true;
    if (rtReplyBtn) rtReplyBtn.disabled = true;
    updateHud("正在调度本机多个真实 AI 轮流发言并联动桌面宠物...");
    try {
      const args = mode === "reply"
        ? { speakers, rounds: 1, userMessage: txt || "请继续补充并互相点评！" }
        : { topic: txt || "聊聊如何打造零重叠、高颜值的液态玻璃 AI 桌面伴侣", speakers, rounds: 1, reset: mode === "start" };
      const res = await mcpApp.callServerTool({ name: "ai_group_chat", arguments: args });
      if (res?.structuredContent?.roundtable) {
        renderRoundtable(res.structuredContent.roundtable);
        if (rtInput) rtInput.value = "";
        updateHud("多 AI 本轮互聊完成！");
      }
    } catch {
      updateHud("多 AI 调度超时，请重试或精简在场人数");
    } finally {
      rtBusy = false;
      if (rtStartBtn) rtStartBtn.disabled = false;
      if (rtReplyBtn) rtReplyBtn.disabled = false;
    }
  }

  rtStartBtn?.addEventListener("click", () => triggerRoundtable("start"));
  rtReplyBtn?.addEventListener("click", () => triggerRoundtable("reply"));
  rtClearBtn?.addEventListener("click", async () => {
    renderRoundtable({ messages: [] });
    if (mcpConnected && mcpApp?.getHostCapabilities?.()?.serverTools) {
      await mcpApp.callServerTool({ name: "ai_group_chat", arguments: { reset: true, topic: "", rounds: 1 } }).catch(() => {});
    }
  });

  return {
    applyHostPatch(sc) {
      if (sc?.roundtable) {
        renderRoundtable(sc.roundtable);
        return;
      }
      const prevAct = state.agentActivity;
      mergeServerState(sc);
      syncOptics();
      syncActorsFromRoster();
      const speech = sc.agentMessage || (state.agentActivity !== prevAct ? `Agent 状态切换：${ACTIVITY_TEXT[state.agentActivity]}` : null);
      updateHud(speech);
      const first = [...actors.values()][0];
      if (speech && first) sayBubble(first, speech, 3.4);
      if (state.agentActivity === "celebrating" && prevAct !== "celebrating") {
        for (const act of actors.values()) spawnParticles("heart", 5, act.x, act.y - 36);
      }
    },
    renderRoundtable,
  };
}

async function init() {
  const ui = boot();
  if (window.parent === window) return;
  try {
    const app = new App({ name: "AI Official Mascots Liquid Glass Studio", version: "2.0.0" }, {});
    app.ontoolresult = (result) => {
      if (result?.structuredContent) ui.applyHostPatch(result.structuredContent);
    };
    app.onhostcontextchanged = (ctx) => {
      if (ctx.theme) {
        applyDocumentTheme(ctx.theme);
        setTheme(ctx.theme);
      }
      if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
    };
    await Promise.race([
      app.connect(),
      new Promise((_, reject) => setTimeout(() => reject(new Error("standalone")), 900)),
    ]);
    mcpApp = app;
    mcpConnected = true;
    const hostCtx = app.getHostContext();
    if (hostCtx?.theme) {
      applyDocumentTheme(hostCtx.theme);
      setTheme(hostCtx.theme);
    }
    if (hostCtx?.styles?.variables) applyHostStyleVariables(hostCtx.styles.variables);
    const caps = app.getHostCapabilities() || {};
    const pingBtn = document.getElementById("chatPingBtn");
    if (pingBtn && caps.message) pingBtn.style.display = "";
    if (caps.serverTools) {
      app.callServerTool({ name: "get_ai_group_chat", arguments: {} }).then((r) => {
        if (r?.structuredContent?.roundtable) ui.renderRoundtable(r.structuredContent.roundtable);
      }).catch(() => {});
    }
  } catch {
    // Running standalone in a regular browser or GitHub Pages preview.
  }
}

init();
