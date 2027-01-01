import assert from "node:assert/strict";
import {
  AI_MASCOT_CATALOG,
  detectMascotFromModel,
  drawAiMascot,
} from "../src/ai_mascots.js";
import {
  AI_MASCOT_IDS,
  SPECIES_IDS,
  DEFAULT_ROSTER,
  ONEKO_TILES,
  clampRoster,
  clampPlatform,
  resolvePlatformOverlap,
  computeSafeBubbleRect,
  stepPlatformSpring,
  stepBall,
  stepPet,
} from "../src/physics.js";

const EXPECTED_MASCOTS = [
  "deepseek", "claude", "gemini", "openai", "grok", "kimi",
  "qwen", "openclaw", "glm", "minimax", "doubao", "copilot",
];
const ALL_STATES = ["idle", "walk", "run", "think", "code", "celebrate", "sleep", "fall", "with_ball"];
const REQUIRED_TILE_KEYS = [
  "idle", "alert", "scratchSelf", "scratchWallN", "scratchWallS",
  "scratchWallE", "scratchWallW", "tired", "sleeping",
  "N", "NE", "E", "SE", "S", "SW", "W", "NW",
];

function assertFiniteCoords(obj, label) {
  for (const key of ["x", "y", "vx", "vy"]) {
    if (key in obj) {
      assert.equal(Number.isFinite(obj[key]), true, `${label}.${key} must be finite, got ${obj[key]}`);
    }
  }
}

function assertValidTile(tile, label) {
  assert.ok(Array.isArray(tile) && tile.length === 2, `${label} tile must be [col, row]`);
  const [col, row] = tile;
  assert.ok(Number.isInteger(col) && col >= 0 && col < 8, `${label} col out of 0..7: ${col}`);
  assert.ok(Number.isInteger(row) && row >= 0 && row < 4, `${label} row out of 0..3: ${row}`);
}

function interArea(a, b) {
  const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  const iy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return ix > 0 && iy > 0 ? ix * iy : 0;
}

function makeMockCtx() {
  let depth = 0;
  let maxDepth = 0;
  const noop = () => {};
  const grad = { addColorStop: noop };
  const ctx = {
    save() { depth++; if (depth > maxDepth) maxDepth = depth; },
    restore() { depth--; assert.ok(depth >= 0, "ctx.restore() called without matching save()"); },
    beginPath: noop, closePath: noop, moveTo: noop, lineTo: noop,
    quadraticCurveTo: noop, arc: noop, ellipse: noop, fill: noop,
    stroke: noop, fillRect: noop, fillText: noop,
    translate: noop, rotate: noop, scale: noop,
    createLinearGradient: () => grad,
    createRadialGradient: () => grad,
    getBalance: () => depth,
    getMaxDepth: () => maxDepth,
  };
  return ctx;
}

function makePet(overrides = {}) {
  return {
    id: "p1",
    species: "deepseek",
    name: "大肥鱼",
    x: 190,
    y: 180,
    vx: 0,
    vy: 0,
    width: 64,
    height: 64,
    facing: 1,
    grounded: true,
    supportId: "platform-lens",
    state: "idle",
    dragging: false,
    stateTimer: 2,
    ballTimer: 0,
    pointerIdleTime: 0,
    lastPointerX: null,
    lastPointerY: null,
    chaseKey: "idle",
    chaseFrame: 0,
    chaseFrameTimer: 0,
    ...overrides,
  };
}

// 1. All 12 AI mascots catalog, exports, draw routines & detectMascotFromModel mappings
assert.deepEqual([...AI_MASCOT_IDS], EXPECTED_MASCOTS);
assert.equal(SPECIES_IDS, AI_MASCOT_IDS, "SPECIES_IDS must alias AI_MASCOT_IDS");
assert.deepEqual(
  DEFAULT_ROSTER.map((p) => p.species),
  ["deepseek", "claude", "gemini"],
);
for (const k of REQUIRED_TILE_KEYS) {
  assert.ok(Array.isArray(ONEKO_TILES[k]) && ONEKO_TILES[k].length > 0, `ONEKO_TILES.${k} missing`);
  for (const tile of ONEKO_TILES[k]) assertValidTile(tile, `ONEKO_TILES.${k}`);
}

for (const id of AI_MASCOT_IDS) {
  const entry = AI_MASCOT_CATALOG[id];
  assert.ok(entry && entry.id === id, `Catalog entry missing for ${id}`);
  for (const key of ["name", "brand", "shortLabel", "accent", "tagline"]) {
    assert.ok(typeof entry[key] === "string" && entry[key].trim().length > 0, `${id}.${key} invalid`);
  }
  assert.ok(/^#[0-9a-fA-F]{6}$/.test(entry.accent), `${id}.accent must be #RRGGBB`);
  for (const ck of ["idle", "think", "code", "celebrate", "pet"]) {
    assert.ok(typeof entry.catchphrases?.[ck] === "string" && entry.catchphrases[ck].length > 0, `${id}.catchphrases.${ck} missing`);
  }
  // Smoke-test canvas draw across all 9 states and both facing directions with balanced save/restore
  for (const st of ALL_STATES) {
    for (const facing of [-1, 1]) {
      const ctx = makeMockCtx();
      drawAiMascot(ctx, id, st, 1.25, facing, 56);
      assert.equal(ctx.getBalance(), 0, `Unbalanced save/restore for ${id}/${st}/${facing}`);
      assert.ok(ctx.getMaxDepth() >= 1);
    }
  }
}

const modelCases = [
  ["claude-3-7-sonnet", "claude"],
  ["Claude Opus 4", "claude"],
  ["anthropic/haiku", "claude"],
  ["deepseek-r1", "deepseek"],
  ["dsh", "deepseek"],
  ["gemini-2.5-pro", "gemini"],
  ["Gemini Neon (High)", "gemini"],
  ["Gemini Carbon (Medium)", "gemini"],
  ["antigravity-orchestrator", "gemini"],
  ["gpt-4o", "openai"],
  ["codex-cli", "openai"],
  ["o3-mini", "openai"],
  ["grok-3", "grok"],
  ["kimi-k2", "kimi"],
  ["moonshot-v1", "kimi"],
  ["qwen3-coder", "qwen"],
  ["openclaw-agent", "openclaw"],
  ["glm-4.5", "glm"],
  ["glm4", "glm"],
  ["zhipu-chatglm", "glm"],
  ["minimax-01", "minimax"],
  ["doubao-pro", "doubao"],
  ["seed-thinking", "doubao"],
  ["github-copilot", "copilot"],
  ["", "gemini"],
  [null, "gemini"],
  [undefined, "gemini"],
];
for (const [input, expected] of modelCases) {
  assert.equal(detectMascotFromModel(input), expected, `detectMascotFromModel(${String(input)}) expected ${expected}`);
}

// 2. resolvePlatformOverlap property test across 200 random overlapping layouts & narrow viewports
{
  let s = 4242;
  const rng = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  for (let trial = 0; trial < 200; trial++) {
    const bounds = {
      width: 320 + Math.floor(rng() * 881), // [320..1200]
      height: 240 + Math.floor(rng() * 480),
    };
    const count = 2 + Math.floor(rng() * 4); // 2..5 platforms
    const platforms = Array.from({ length: count }, (_, idx) => ({
      id: `plat-${idx}`,
      x: (rng() - 0.25) * bounds.width,
      y: (rng() - 0.2) * bounds.height,
      w: 70 + Math.floor(rng() * 210),
      h: 16 + Math.floor(rng() * 64),
      dx: 0, dy: 0, dipY: 0, dipVy: 0,
    }));
    resolvePlatformOverlap(platforms, bounds, 14);
    for (let i = 0; i < platforms.length; i++) {
      const p = platforms[i];
      assertFiniteCoords(p, `trial ${trial} plat ${i}`);
      assert.ok(p.x >= 10 - 1e-6, `trial ${trial} plat ${i} x=${p.x} < 10`);
      assert.ok(p.x + p.w <= bounds.width - 10 + 1e-6, `trial ${trial} plat ${i} x+w=${p.x + p.w} > ${bounds.width - 10}`);
      assert.ok(p.y >= 54 - 1e-6, `trial ${trial} plat ${i} y=${p.y} < 54`);
      assert.ok(p.y + p.h <= bounds.height - 28 + 1e-6, `trial ${trial} plat ${i} y+h=${p.y + p.h} > ${bounds.height - 28}`);
      for (let j = i + 1; j < platforms.length; j++) {
        const area = interArea(p, platforms[j]);
        assert.equal(area, 0, `trial ${trial} overlap between plat ${i} and ${j}: area=${area}`);
      }
    }
  }
}

// 3. computeSafeBubbleRect property test across 200 edge/corner pet positions
{
  let s = 9001;
  const rng = () => ((s = (s * 48271) % 2147483647) - 1) / 2147483646;
  const edges = [
    [0, 0], [800, 0], [0, 390], [800, 390],
    [10, 50], [790, 50], [400, 20], [400, 388],
  ];
  for (let trial = 0; trial < 200; trial++) {
    const bounds = { width: 220 + Math.floor(rng() * 1000), height: 180 + Math.floor(rng() * 520) };
    const topSafeY = 48;
    const [ex, ey] = trial < edges.length
      ? [Math.min(edges[trial][0], bounds.width), Math.min(edges[trial][1], bounds.height)]
      : [(rng() - 0.1) * bounds.width * 1.1, (rng() - 0.1) * bounds.height * 1.1];
    const pet = { x: ex, y: ey, height: 48 + Math.floor(rng() * 40) };
    const bw = 90 + Math.floor(rng() * 200);
    const bh = 28 + Math.floor(rng() * 42);
    const rect = computeSafeBubbleRect(pet, bw, bh, bounds, topSafeY);
    assert.ok(Number.isFinite(rect.x) && Number.isFinite(rect.y));
    assert.ok(rect.x >= 8 - 1e-6, `trial ${trial} bubble x=${rect.x} < 8`);
    assert.ok(rect.x + rect.w <= bounds.width - 8 + 1e-6, `trial ${trial} bubble right=${rect.x + rect.w} > ${bounds.width - 8}`);
    assert.ok(rect.y >= topSafeY - 1e-6, `trial ${trial} bubble y=${rect.y} < ${topSafeY}`);
    assert.ok(rect.y + rect.h <= bounds.height - 8 + 1e-6, `trial ${trial} bubble bottom=${rect.y + rect.h} > ${bounds.height - 8}`);
    assert.ok(rect.tailX >= 0 && rect.tailX <= rect.w);
    assert.ok(rect.tailSide === "top" || rect.tailSide === "bottom");
  }
  // Confirm auto-flip when pet is near top edge
  const topRect = computeSafeBubbleRect({ x: 300, y: 60, height: 56 }, 160, 40, { width: 800, height: 400 }, 48);
  assert.equal(topRect.flipped, true, "Bubble near top edge must flip below pet");
  assert.equal(topRect.tailSide, "top");
  assert.ok(topRect.y >= 48);
}

// 4. Review Focus Case 1: Pulling platform out from under grounded pet -> fall (vy > 0)
{
  const bounds = { width: 800, height: 390 };
  const platDirect = { id: "platform-lens", x: 100, y: 180, w: 180, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  const pet1 = makePet({ x: 190, y: 180, grounded: true, supportId: "platform-lens", state: "idle" });

  platDirect.x = 500;
  stepPet(pet1, [platDirect], null, null, false, bounds, 0.016);
  assert.equal(pet1.grounded, false, "Case 1a: pet must detach when platform moves away");
  assert.equal(pet1.supportId, null, "Case 1a: supportId must clear on detach");
  assert.equal(pet1.state, "fall", "Case 1a: state must become 'fall'");
  assert.ok(pet1.vy > 0, `Case 1a: vy must be > 0, got ${pet1.vy}`);

  const platYank = { id: "platform-lens", x: 500, y: 180, w: 180, h: 16, dx: 400, dy: 0, dipY: 0, dipVy: 0 };
  const petYank = makePet({ x: 190, y: 180, grounded: true, supportId: "platform-lens", state: "walk" });
  stepPet(petYank, [platYank], null, null, false, bounds, 0.016);
  assert.equal(petYank.grounded, false);
  assert.equal(petYank.state, "fall");
  assert.ok(petYank.vy > 0);

  const petGone = makePet({ x: 190, y: 180, grounded: true, supportId: "platform-lens", state: "idle" });
  stepPet(petGone, [], null, null, false, bounds, 0.016);
  assert.equal(petGone.grounded, false);
  assert.equal(petGone.state, "fall");
  assert.ok(petGone.vy > 0);

  const platSmooth = { id: "platform-lens", x: 112, y: 176, w: 180, h: 16, dx: 12, dy: -4, dipY: 0, dipVy: 0 };
  const petRide = makePet({ x: 190, y: 180, grounded: true, supportId: "platform-lens", state: "idle" });
  stepPet(petRide, [platSmooth], null, null, false, bounds, 0.016);
  assert.equal(petRide.grounded, true);
  assert.equal(petRide.supportId, "platform-lens");
  assert.equal(petRide.x, 202);
  assert.equal(petRide.y, 176);

  const platCatch = { id: "platform-lens", x: 100, y: 180, w: 180, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  const petFall = makePet({ x: 190, y: 165, vy: 1000, grounded: false, supportId: null, state: "fall" });
  const res = stepPet(petFall, [platCatch], null, null, false, bounds, 0.05);
  assert.equal(res.landedPlatformId, "platform-lens");
  assert.equal(petFall.grounded, true);
  assert.equal(petFall.y, 180);
  assert.ok(platCatch.dipVy > 0);
}

// 5. Review Focus Case 2: Narrowing bounds clamps pets & platforms inside [0, 260] with finite coords
{
  const narrow = { width: 260, height: 320 };
  const plat = { id: "platform-status", x: 600, y: 200, w: 200, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  clampPlatform(plat, narrow);
  assertFiniteCoords(plat, "narrow plat");
  assert.ok(plat.x >= 0 && plat.x + plat.w <= 260);

  const pet = makePet({ x: 680, y: 500, vx: 300, vy: 500, grounded: false, supportId: null, state: "fall" });
  stepPet(pet, [plat], null, null, false, narrow, 0.016);
  assertFiniteCoords(pet, "narrow pet");
  assert.ok(pet.x >= 0 && pet.x <= 260);
  assert.ok(pet.y >= 0 && pet.y <= narrow.height);

  let seed = 1337;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 250; i++) {
    const b = { width: 90 + Math.floor(rnd() * 1100), height: 140 + Math.floor(rnd() * 500) };
    const p = {
      id: "p", x: (rnd() - 0.5) * 2000, y: (rnd() - 0.5) * 1200,
      w: 50 + rnd() * 350, h: 16, dx: (rnd() - 0.5) * 200, dy: (rnd() - 0.5) * 200,
      dipY: (rnd() - 0.5) * 80, dipVy: (rnd() - 0.5) * 400,
    };
    clampPlatform(p, b);
    stepPlatformSpring(p, 0.016 + rnd() * 0.08);
    assert.ok(p.x >= 0 && p.x + p.w <= b.width + 1e-6);
    assert.ok(p.dipY >= -14 && p.dipY <= 24);
    assert.equal(Number.isFinite(p.dipVy), true);

    const a = makePet({
      species: AI_MASCOT_IDS[Math.floor(rnd() * AI_MASCOT_IDS.length)],
      x: i === 0 ? Number.NaN : (rnd() - 0.5) * 2200,
      y: i === 1 ? Number.POSITIVE_INFINITY : (rnd() - 0.5) * 1400,
      vx: (rnd() - 0.5) * 1200,
      vy: (rnd() - 0.5) * 1800,
      grounded: rnd() > 0.5,
      supportId: rnd() > 0.5 ? "p" : null,
    });
    stepPet(a, [p], null, { x: rnd() * b.width, y: rnd() * b.height }, rnd() > 0.5, b, 0.016 + rnd() * 0.08);
    assertFiniteCoords(a, `fuzz pet ${i}`);
    assert.ok(a.x >= 0 && a.x <= b.width + 1e-6);
    assert.ok(a.y >= 0 && a.y <= b.height + 1e-6);
  }
}

// 6. Review Focus Case 3: clampRoster enforces 1 <= len <= 4, defaults to [deepseek, claude, gemini]
{
  const rEmpty = clampRoster([]);
  assert.deepEqual(rEmpty.map((p) => p.species), ["deepseek", "claude", "gemini"]);

  const rNull = clampRoster(null);
  assert.equal(rNull.length, 3);

  const rNine = clampRoster(Array.from({ length: 9 }, (_, i) => ({ id: "dup", species: AI_MASCOT_IDS[i % AI_MASCOT_IDS.length], name: `Pet ${i}` })));
  assert.equal(rNine.length, 4);
  assert.equal(new Set(rNine.map((p) => p.id)).size, 4);

  const rBad = clampRoster([null, [], "dog", { species: "dog" }, { species: "totoro" }, { species: "oneko" }, { species: ["x"] }]);
  assert.deepEqual(rBad.map((p) => p.species), ["deepseek", "claude", "gemini"]);

  const rMixed = clampRoster([{ species: "dog" }, { id: "a", species: "openclaw", name: "龙虾" }, { id: "a", species: "kimi", name: "" }]);
  assert.deepEqual(rMixed.map((p) => p.species), ["openclaw", "kimi"]);
  assert.equal(new Set(rMixed.map((p) => p.id)).size, 2);
  assert.ok(rMixed[1].name.length >= 1);

  const rMax2 = clampRoster([], 2);
  assert.equal(rMax2.length, 2);

  const pool = [null, undefined, 42, "dog", "totoro", [], {}, { species: "dog" }, { species: "deepseek" }, { species: "copilot", id: "   ", name: "A".repeat(80) }];
  let s2 = 99;
  const rng = () => ((s2 = (s2 * 48271) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 200; i++) {
    const arr = rng() < 0.2 ? pool[Math.floor(rng() * pool.length)] : Array.from({ length: Math.floor(rng() * 10) }, () => pool[Math.floor(rng() * pool.length)]);
    const out = clampRoster(arr, 4);
    assert.ok(out.length >= 1 && out.length <= 4);
    assert.equal(new Set(out.map((p) => p.id)).size, out.length);
    for (const p of out) {
      assert.ok(SPECIES_IDS.includes(p.species));
      assert.ok(typeof p.name === "string" && p.name.length >= 1 && p.name.length <= 24);
    }
  }
}

// 7. Review Focus Case 4: Fast falling ball bounces off 16px glass card without tunneling
{
  const bounds = { width: 800, height: 390 };
  const plat = { id: "platform-lens", x: 80, y: 180, w: 220, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  const ball = { active: true, x: 180, y: 140, vx: 40, vy: 2400, radius: 11 };

  const out = stepBall(ball, [plat], bounds, 0.05);
  assert.equal(out.active, true);
  assert.ok(ball.vy < 0);
  assert.ok(ball.y <= 180);
  assert.ok(plat.dipVy > 0);
  assert.ok(out.impacts.some((imp) => imp.platformId === "platform-lens"));

  let s3 = 2026;
  const rng = () => ((s3 = (s3 * 16807) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 200; i++) {
    const p = { id: "glass", x: 100, y: 180, w: 200, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
    const b = { active: true, x: 120 + rng() * 160, y: 60 + rng() * 90, vx: (rng() - 0.5) * 3500, vy: 800 + rng() * 3200, radius: 10 };
    stepBall(b, [p], bounds, 0.05);
    assertFiniteCoords(b, `fuzz ball ${i}`);
    assert.ok(b.x >= b.radius - 1e-6 && b.x <= bounds.width - b.radius + 1e-6);
    assert.ok(b.y >= b.radius - 1e-6 && b.y <= bounds.height - b.radius + 1e-6);
  }
}

// 8. Review Focus Case 5: ALL 12 AI mascots support 8-direction cursor chase, ! alert, & sleep after > 4.0s
{
  const bounds = { width: 800, height: 390 };
  const octants = [
    ["N", 0, -140], ["NE", 140, -140], ["E", 140, 0], ["SE", 140, 140],
    ["S", 0, 140], ["SW", -140, 140], ["W", -140, 0], ["NW", -140, -140],
  ];
  for (const species of AI_MASCOT_IDS) {
    const seenKeys = new Set();
    for (const [expectedKey, dx, dy] of octants) {
      const m = makePet({ species, x: 400, y: 200, width: 48, height: 48, grounded: false, supportId: null });
      stepPet(m, [], null, { x: 400 + dx, y: 200 + dy }, true, bounds, 0.05);
      assert.equal(m.chaseKey, expectedKey, `${species} (${dx},${dy}) expected ${expectedKey}, got ${m.chaseKey}`);
      assertValidTile(m.tile, `${species} ${expectedKey}`);
      seenKeys.add(m.chaseKey);
    }
    assert.equal(seenKeys.size, 8);
  }

  // Stationary pointer > 4.0s transitions to sleep; moving pointer triggers ! alert first
  const sleepy = makePet({ species: "claude", name: "小克", x: 300, y: 200, width: 48, height: 48, grounded: false, supportId: null });
  const stillPtr = { x: 300, y: 200 };
  for (let i = 0; i < 45; i++) stepPet(sleepy, [], null, stillPtr, true, bounds, 0.1);
  assert.equal(sleepy.state, "sleep", `Expected sleep after 4.5s stationary pointer, got ${sleepy.state}`);
  assert.equal(sleepy.chaseKey, "sleeping");

  stepPet(sleepy, [], null, { x: 600, y: 200 }, true, bounds, 0.05);
  assert.equal(sleepy.state, "alert", "Waking from sleep must show alert state");
  assert.equal(sleepy.chaseKey, "alert");

  const sp = { id: "s", x: 0, y: 180, w: 180, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 180 };
  let peak = 0;
  for (let i = 0; i < 180; i++) {
    stepPlatformSpring(sp, 0.016);
    if (sp.dipY > peak) peak = sp.dipY;
    assert.ok(sp.dipY >= -14 && sp.dipY <= 24);
  }
  assert.ok(peak > 1);
  assert.ok(Math.abs(sp.dipY) < 0.2 && Math.abs(sp.dipVy) < 1.0);
}

// 9. Regression: Upward-scoop gating
{
  const bounds = { width: 800, height: 390 };
  for (const pdy of [0, -10]) {
    const plat = { id: "platform-lens", x: 100, y: 180, w: 180, h: 16, dx: 0, dy: pdy, dipY: 0, dipVy: 0 };
    const jumper = makePet({ x: 190, y: 196, vx: 0, vy: -490, grounded: false, supportId: null, state: "jump" });
    const jRes = stepPet(jumper, [plat], null, null, false, bounds, 0.016);
    assert.equal(jumper.grounded, false);
    assert.equal(jumper.supportId, null);
    assert.ok(jumper.vy < 0);
    assert.equal(jRes.landedPlatformId, null);
  }

  const floorPlat = { id: "platform-status", x: 100, y: 370, w: 180, h: 16, dx: 18, dy: 0, dipY: 0, dipVy: 0 };
  const floorPet = makePet({ x: 190, y: 390, vx: 0, vy: 0, grounded: true, supportId: null, state: "idle" });
  stepPet(floorPet, [floorPlat], null, null, false, bounds, 0.016);
  assert.equal(floorPet.supportId, null);
  assert.equal(floorPet.y, 390);

  const stillPlat = { id: "platform-lens", x: 100, y: 180, w: 180, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  const dropper = makePet({ x: 190, y: 195, vx: 0, vy: 120, grounded: false, supportId: null, state: "fall" });
  const dRes = stepPet(dropper, [stillPlat], null, null, false, bounds, 0.016);
  assert.equal(dropper.grounded, false);
  assert.equal(dRes.landedPlatformId, null);

  const risePlat = { id: "platform-lens", x: 100, y: 180, w: 180, h: 16, dx: 0, dy: -24, dipY: 0, dipVy: 0 };
  const falling = makePet({ x: 190, y: 192, vx: 0, vy: 160, grounded: false, supportId: null, state: "fall" });
  const cRes = stepPet(falling, [risePlat], null, null, false, bounds, 0.016);
  assert.equal(falling.grounded, true);
  assert.equal(falling.supportId, "platform-lens");
  assert.equal(falling.y, 180);
  assert.equal(falling.vy, 0);
  assert.equal(falling.state, "idle");
  assert.equal(cRes.landedPlatformId, "platform-lens");
  assert.ok(risePlat.dipVy > 0);
}

// 10. Regression: prefers-reduced-motion + resting ball zero spring pumping
{
  const bounds = { width: 800, height: 390 };
  const roamer = makePet({ x: 240, y: 390, vx: 92, vy: 0, grounded: true, supportId: null, state: "run", stateTimer: 0 });
  for (let i = 0; i < 60; i++) stepPet(roamer, [], null, null, false, bounds, 0.016, { reducedMotion: true });
  assert.equal(roamer.state, "idle");
  assert.equal(roamer.vx, 0);
  assert.equal(roamer.x, 240);

  const sleeper = makePet({ x: 240, y: 390, vx: 0, vy: 0, grounded: true, supportId: null, state: "sleep", stateTimer: 0 });
  stepPet(sleeper, [], null, null, false, bounds, 0.05, { reducedMotion: true });
  assert.equal(sleeper.state, "sleep");

  const chaser = makePet({ x: 100, y: 390, grounded: true, supportId: null, state: "idle" });
  const ball = { active: true, x: 400, y: 380, vx: 0, vy: 0, radius: 11 };
  stepPet(chaser, [], ball, null, false, bounds, 0.033, { reducedMotion: true });
  assert.ok(chaser.x > 100 && chaser.state === "run");

  const geminiPaused = makePet({ species: "gemini", name: "星灵", x: 200, y: 200, width: 48, height: 48, grounded: false, supportId: null });
  stepPet(geminiPaused, [], null, { x: 600, y: 200 }, true, bounds, 0.033, { reducedMotion: true });
  assert.equal(geminiPaused.x, 200);
  assert.equal(geminiPaused.vx, 0);
  assert.equal(geminiPaused.chaseKey, "idle");

  const geminiBall = makePet({ species: "gemini", name: "星灵", x: 220, y: 390, width: 48, height: 48, grounded: true, supportId: null, state: "idle" });
  const activeBall = { active: true, x: 80, y: 380, vx: 0, vy: 0, radius: 11 };
  stepPet(geminiBall, [], activeBall, { x: 700, y: 200 }, true, bounds, 0.033, { reducedMotion: true });
  assert.ok(geminiBall.x < 220 && geminiBall.vx < 0);
  assert.equal(geminiBall.state, "run");
  assert.equal(geminiBall.chaseKey, "W");

  const plat = { id: "platform-lens", x: 100, y: 180, w: 200, h: 16, dx: 0, dy: 0, dipY: 0, dipVy: 0 };
  const restingBall = { active: true, x: 200, y: 180 - 11, vx: 0, vy: 0, radius: 11 };
  let totalImpacts = 0;
  for (let i = 0; i < 90; i++) {
    totalImpacts += stepBall(restingBall, [plat], bounds, 0.016).impacts.length;
    stepPlatformSpring(plat, 0.016);
  }
  assert.equal(totalImpacts, 0);
  assert.ok(Math.abs(plat.dipY) < 0.2);
  assert.equal(plat.dipVy, 0);
}

console.log("PASS: All 12 AI mascots, non-overlap platform/bubble property tests & physics regressions passed.");
