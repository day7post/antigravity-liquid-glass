// Pure ES module physics & state machine for 12 Mainstream AI Official Mascots × Liquid Glass Studio.
// Zero DOM globals; safe in Node.js tests and offline browser bundles.

import { AI_MASCOT_CATALOG, AI_MASCOT_IDS } from "./ai_mascots.js";

export { AI_MASCOT_IDS };
export const SPECIES_IDS = AI_MASCOT_IDS;

export const SPECIES_LABELS = Object.freeze(
  Object.fromEntries(AI_MASCOT_IDS.map((id) => [id, AI_MASCOT_CATALOG[id].name])),
);

export const DEFAULT_ROSTER = Object.freeze([
  Object.freeze({ id: "p1", species: "deepseek", name: "大肥鱼" }),
  Object.freeze({ id: "p2", species: "claude", name: "小克" }),
  Object.freeze({ id: "p3", species: "gemini", name: "星灵" }),
]);

// Compass direction metadata for 8-way cursor chase across all 12 AI mascots.
export const COMPASS_TILES = {
  idle: [[3, 3]],
  alert: [[7, 3]],
  scratchSelf: [[5, 0], [6, 0], [7, 0]],
  scratchWallN: [[0, 0], [0, 1]],
  scratchWallS: [[7, 1], [6, 2]],
  scratchWallE: [[2, 2], [2, 3]],
  scratchWallW: [[4, 0], [4, 1]],
  tired: [[3, 2]],
  sleeping: [[2, 0], [2, 1]],
  N: [[1, 2], [1, 3]],
  NE: [[0, 2], [0, 3]],
  E: [[3, 0], [3, 1]],
  SE: [[5, 1], [5, 2]],
  S: [[6, 3], [7, 2]],
  SW: [[5, 3], [6, 1]],
  W: [[4, 2], [4, 3]],
  NW: [[1, 0], [1, 1]],
};
export const ONEKO_TILES = COMPASS_TILES;

const OCTANT_KEYS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"];
const SPECIES_SET = new Set(AI_MASCOT_IDS);
const GRAVITY = 980;
const RESTITUTION = 0.76;
const MAX_BALL_STEP = 8;
const SPRING_K = 220;
const SPRING_C = 18;
const CARRY_MAX_DX = 48;
const CARRY_MAX_DY = 32;
const CHASE_SPEED = 148;
const PLAT_PAD_X = 10;
const PLAT_TOP_MIN = 54;
const PLAT_BOTTOM_PAD = 28;

const finite = (v, fb = 0) => (typeof v === "number" && Number.isFinite(v) ? v : fb);
const clamp = (v, lo, hi) => (hi < lo ? lo : v < lo ? lo : v > hi ? hi : v);

function safeBounds(bounds) {
  const width = Math.max(80, finite(bounds?.width, 640));
  const height = Math.max(100, finite(bounds?.height, 390));
  return { width, height };
}

function interArea(a, b) {
  const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  const iy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
  return ix > 0 && iy > 0 ? ix * iy : 0;
}

export function clampRoster(list, max = 4) {
  const limit = Math.max(1, Math.min(4, Math.floor(finite(max, 4))));
  const out = [];
  const used = new Set();
  if (Array.isArray(list)) {
    for (const item of list) {
      if (!item || typeof item !== "object" || Array.isArray(item)) continue;
      const sp = item.species;
      if (typeof sp !== "string" || !SPECIES_SET.has(sp)) continue;
      let id = typeof item.id === "string" ? item.id.trim().slice(0, 24) : "";
      if (!id || used.has(id)) {
        let n = out.length + 1;
        while (used.has(`p${n}`)) n++;
        id = `p${n}`;
      }
      used.add(id);
      const rawName = typeof item.name === "string" ? item.name.trim().slice(0, 24) : "";
      out.push({ id, species: sp, name: rawName || SPECIES_LABELS[sp] });
      if (out.length >= limit) break;
    }
  }
  return out.length ? out : DEFAULT_ROSTER.slice(0, limit).map((p) => ({ ...p }));
}

export function clampPlatform(plat, bounds) {
  const b = safeBounds(bounds);
  plat.w = clamp(finite(plat.w, 180), 40, b.width);
  plat.h = clamp(finite(plat.h, 16), 8, Math.min(120, b.height * 0.5));
  plat.x = clamp(finite(plat.x, 0), 0, Math.max(0, b.width - plat.w));
  plat.y = clamp(finite(plat.y, 160), 32, Math.max(32, b.height - plat.h - 24));
  plat.dx = finite(plat.dx, 0);
  plat.dy = finite(plat.dy, 0);
  plat.dipY = clamp(finite(plat.dipY, 0), -14, 24);
  plat.dipVy = finite(plat.dipVy, 0);
  return plat;
}

function clampIntoSafeBox(p, minX, maxX, minY, maxY) {
  const spanX = Math.max(40, maxX - minX);
  const spanY = Math.max(8, maxY - minY);
  p.w = clamp(finite(p.w, 160), Math.min(40, spanX), spanX);
  p.h = clamp(finite(p.h, 16), 8, Math.min(120, spanY));
  p.x = clamp(finite(p.x, minX), minX, Math.max(minX, maxX - p.w));
  p.y = clamp(finite(p.y, minY), minY, Math.max(minY, maxY - p.h));
  p.dx = finite(p.dx, 0);
  p.dy = finite(p.dy, 0);
  p.dipY = clamp(finite(p.dipY, 0), -14, 24);
  p.dipVy = finite(p.dipVy, 0);
}

function packPlatformsInShelves(items, minX, maxX, minY, maxY, gap) {
  const sorted = items.slice().sort((a, b) => a.y - b.y || a.x - b.x);
  const spanX = Math.max(40, maxX - minX);
  const spanY = Math.max(8, maxY - minY);

  const tryPack = (g) => {
    const placements = [];
    let curX = minX;
    let curY = minY;
    let rowH = 0;
    for (const p of sorted) {
      if (curX > minX && curX + p.w > maxX) {
        curX = minX;
        curY += rowH + g;
        rowH = 0;
      }
      if (curY + p.h > maxY + 1e-6) return null;
      placements.push({ p, x: Math.min(curX, maxX - p.w), y: Math.min(curY, maxY - p.h) });
      curX += p.w + g;
      rowH = Math.max(rowH, p.h);
    }
    return placements;
  };

  let placements = tryPack(gap);
  if (!placements) placements = tryPack(0);
  if (placements) {
    for (const { p, x, y } of placements) {
      p.x = clamp(x, minX, maxX - p.w);
      p.y = clamp(y, minY, maxY - p.h);
    }
    return;
  }

  // Last-resort vertical stack scaling heights only if total cards exceed safe area.
  const n = sorted.length;
  const maxEachH = Math.max(8, Math.floor((spanY - (n - 1) * 0) / n));
  let curY = minY;
  for (const p of sorted) {
    p.w = clamp(p.w, Math.min(40, spanX), spanX);
    p.h = Math.min(p.h, maxEachH);
    p.x = clamp(p.x, minX, maxX - p.w);
    p.y = clamp(curY, minY, Math.max(minY, maxY - p.h));
    curY += p.h;
  }
}

export function resolvePlatformOverlap(platforms, bounds, gap = 14) {
  if (!Array.isArray(platforms) || platforms.length === 0) return platforms;
  const b = safeBounds(bounds);
  const g = Math.max(0, finite(gap, 14));
  const minX = PLAT_PAD_X;
  const maxX = Math.max(minX + 40, b.width - PLAT_PAD_X);
  const minY = PLAT_TOP_MIN;
  const maxY = Math.max(minY + 8, b.height - PLAT_BOTTOM_PAD);

  const items = [];
  for (const p of platforms) {
    if (!p || typeof p !== "object") continue;
    clampIntoSafeBox(p, minX, maxX, minY, maxY);
    items.push(p);
  }
  if (items.length <= 1) return platforms;

  // Iterative minimum-penetration-axis AABB separation preserving user positions.
  for (let iter = 0; iter < 28; iter++) {
    let moved = false;
    for (let i = 0; i < items.length; i++) {
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i];
        const c = items[j];
        const ovX = Math.min(a.x + a.w, c.x + c.w) - Math.max(a.x, c.x) + g;
        const ovY = Math.min(a.y + a.h, c.y + c.h) - Math.max(a.y, c.y) + g;
        if (ovX <= 0 || ovY <= 0) continue;

        moved = true;
        if (ovY <= ovX) {
          const acy = a.y + a.h * 0.5;
          const ccy = c.y + c.h * 0.5;
          const sign = acy <= ccy ? -1 : 1;
          const push = ovY * 0.5;
          a.y += sign * push;
          c.y -= sign * push;
        } else {
          const acx = a.x + a.w * 0.5;
          const ccx = c.x + c.w * 0.5;
          const sign = acx <= ccx ? -1 : 1;
          const push = ovX * 0.5;
          a.x += sign * push;
          c.x -= sign * push;
        }
        clampIntoSafeBox(a, minX, maxX, minY, maxY);
        clampIntoSafeBox(c, minX, maxX, minY, maxY);
      }
    }
    if (!moved) break;
  }

  let hasCollision = false;
  for (let i = 0; i < items.length && !hasCollision; i++) {
    for (let j = i + 1; j < items.length; j++) {
      if (interArea(items[i], items[j]) > 0) {
        hasCollision = true;
        break;
      }
    }
  }
  if (hasCollision) {
    packPlatformsInShelves(items, minX, maxX, minY, maxY, g);
  }
  return platforms;
}

export function computeSafeBubbleRect(pet, bubbleW, bubbleH, bounds, topSafeY = 48) {
  const b = safeBounds(bounds);
  const padX = 8;
  const padBottom = 8;
  const safeTop = clamp(finite(topSafeY, 48), 0, Math.max(0, b.height - 26));
  const maxW = Math.max(24, b.width - padX * 2);
  const maxH = Math.max(18, b.height - safeTop - padBottom);
  const w = clamp(finite(bubbleW, 140), 24, maxW);
  const h = clamp(finite(bubbleH, 36), 18, maxH);

  const px = finite(pet?.x, b.width * 0.5);
  const py = finite(pet?.y, b.height * 0.5);
  const ph = clamp(finite(pet?.height, 56), 24, 128);

  const prefY = py - ph - h - 10;
  let flipped = false;
  let y = prefY;
  if (prefY < safeTop) {
    flipped = true;
    y = py + 8;
    if (y + h > b.height - padBottom) {
      y = b.height - h - padBottom;
    }
  }
  y = clamp(y, safeTop, Math.max(safeTop, b.height - h - padBottom));
  const x = clamp(px - w * 0.5, padX, Math.max(padX, b.width - w - padX));
  const tailX = clamp(px - x, 10, Math.max(10, w - 10));

  return { x, y, w, h, tailX, tailSide: flipped ? "top" : "bottom", flipped };
}

export function stepPlatformSpring(plat, dt) {
  const total = clamp(finite(dt, 0.016), 0, 0.12);
  let y = clamp(finite(plat.dipY, 0), -14, 24);
  let vy = finite(plat.dipVy, 0);
  const steps = Math.max(1, Math.ceil(total / 0.016));
  const h = total / steps;
  for (let i = 0; i < steps; i++) {
    const acc = -SPRING_K * y - SPRING_C * vy;
    vy += acc * h;
    y += vy * h;
    if (y < -14) {
      y = -14;
      if (vy < 0) vy = 0;
    } else if (y > 24) {
      y = 24;
      if (vy > 0) vy = 0;
    }
  }
  if (Math.abs(y) < 0.02 && Math.abs(vy) < 0.1) {
    y = 0;
    vy = 0;
  }
  plat.dipY = y;
  plat.dipVy = vy;
  return plat;
}

export function stepBall(ball, platforms, bounds, dt) {
  if (!ball || !ball.active) return { active: false, impacts: [] };
  const b = safeBounds(bounds);
  const d = clamp(finite(dt, 0.016), 0, 0.1);
  const r = clamp(finite(ball.radius, 11), 4, Math.min(24, b.width * 0.25, b.height * 0.25));
  ball.radius = r;
  ball.x = clamp(finite(ball.x, b.width * 0.5), r, b.width - r);
  ball.y = clamp(finite(ball.y, r + 4), r, b.height - r);
  ball.vx = clamp(finite(ball.vx, 0), -4500, 4500);
  ball.vy = clamp(finite(ball.vy, 0), -4500, 4500);

  const list = Array.isArray(platforms) ? platforms : [];
  const estDist = Math.max(
    Math.abs(ball.vx * d),
    Math.abs(ball.vy * d + 0.5 * GRAVITY * d * d),
  );
  const steps = Math.min(256, Math.max(1, Math.ceil(estDist / MAX_BALL_STEP)));
  const h = d / steps;
  const impacts = [];

  for (let i = 0; i < steps; i++) {
    const prevX = ball.x;
    const prevY = ball.y;
    ball.vy += GRAVITY * h;
    ball.x += ball.vx * h;
    ball.y += ball.vy * h;

    if (ball.x < r) {
      ball.x = r;
      ball.vx = Math.abs(ball.vx) * RESTITUTION;
    } else if (ball.x > b.width - r) {
      ball.x = b.width - r;
      ball.vx = -Math.abs(ball.vx) * RESTITUTION;
    }

    if (ball.y < r) {
      ball.y = r;
      ball.vy = Math.abs(ball.vy) * RESTITUTION;
    } else if (ball.y > b.height - r) {
      const spd = Math.abs(ball.vy);
      ball.y = b.height - r;
      ball.vy = spd < 46 ? 0 : -spd * RESTITUTION;
      ball.vx *= ball.vy === 0 ? 0.96 : 0.992;
      if (spd > 60) impacts.push({ platformId: "floor", x: ball.x, y: b.height, speed: spd });
    }

    for (const p of list) {
      if (!p) continue;
      const px = finite(p.x, 0);
      const pw = Math.max(0, finite(p.w, 0));
      const ph = Math.max(4, finite(p.h, 16));
      const top = finite(p.y, 0) + clamp(finite(p.dipY, 0), -14, 24);
      const bot = top + ph;
      if (ball.x + r < px || ball.x - r > px + pw) continue;

      if (ball.vy >= 0 && prevY + r <= top + 4 && ball.y + r >= top) {
        const spd = Math.abs(ball.vy);
        ball.y = top - r;
        ball.vy = spd < 42 ? 0 : -spd * RESTITUTION;
        ball.vx *= 0.985;
        if (spd >= 42) {
          const impulse = clamp(spd * 0.16, 36, 260);
          p.dipVy = finite(p.dipVy, 0) + impulse;
          impacts.push({ platformId: p.id, x: ball.x, y: top, speed: spd });
        }
      } else if (ball.vy < 0 && prevY - r >= bot - 4 && ball.y - r <= bot) {
        const spd = Math.abs(ball.vy);
        ball.y = bot + r;
        ball.vy = spd * RESTITUTION;
        p.dipVy = finite(p.dipVy, 0) - clamp(spd * 0.08, 12, 90);
        impacts.push({ platformId: p.id, x: ball.x, y: bot, speed: spd });
      } else if (ball.y > top && ball.y < bot) {
        if (prevX + r <= px + 2 && ball.x + r >= px) {
          ball.x = px - r;
          ball.vx = -Math.abs(ball.vx) * RESTITUTION;
        } else if (prevX - r >= px + pw - 2 && ball.x - r <= px + pw) {
          ball.x = px + pw + r;
          ball.vx = Math.abs(ball.vx) * RESTITUTION;
        }
      }
    }
  }

  return { active: true, impacts };
}

function stepCursorChase(pet, pointer, b, marginX, d) {
  const px = clamp(finite(pointer.x, pet.x), 0, b.width);
  const py = clamp(finite(pointer.y, pet.y), 0, b.height);
  const moved = pet.lastPointerX == null || pet.lastPointerY == null ||
    Math.hypot(px - pet.lastPointerX, py - pet.lastPointerY) > 2;
  pet.lastPointerX = px;
  pet.lastPointerY = py;
  pet.pointerIdleTime = moved ? 0 : finite(pet.pointerIdleTime, 0) + d;

  const dx = px - pet.x;
  const dy = py - pet.y;
  const dist = Math.hypot(dx, dy);

  let key = "idle";
  if (dist > 36 && pet.pointerIdleTime < 4.0) {
    if (pet.state === "sleep" || pet.state === "sleeping") {
      pet.alertTimer = 0.25;
      pet.state = "alert";
    }
    if (finite(pet.alertTimer, 0) > 0) {
      pet.alertTimer = Math.max(0, pet.alertTimer - d);
      key = "alert";
      pet.vx = 0;
      pet.vy = 0;
    } else {
      const oct = ((Math.round(Math.atan2(dy, dx) / (Math.PI / 4)) % 8) + 8) % 8;
      key = OCTANT_KEYS[oct];
      const step = Math.min(dist, CHASE_SPEED * d);
      const nx = pet.x + (dx / dist) * step;
      const ny = pet.y + (dy / dist) * step;
      pet.vx = (dx / dist) * CHASE_SPEED;
      pet.vy = (dy / dist) * CHASE_SPEED;
      pet.facing = dx >= 0 ? 1 : -1;
      pet.x = clamp(nx, marginX, b.width - marginX);
      pet.y = clamp(ny, 24, b.height);
      if (nx <= marginX && dx < -4) key = "scratchWallW";
      else if (nx >= b.width - marginX && dx > 4) key = "scratchWallE";
      else if (ny <= 24 && dy < -4) key = "scratchWallN";
      else if (ny >= b.height && dy > 4) key = "scratchWallS";
      pet.state = "run";
      pet.grounded = false;
      pet.supportId = null;
    }
  } else {
    pet.vx = 0;
    pet.vy = 0;
    if (pet.pointerIdleTime >= 4.0) {
      key = "sleeping";
      pet.state = "sleep";
    } else if (pet.pointerIdleTime >= 2.8) {
      key = "tired";
      pet.state = "idle";
    } else if (pet.pointerIdleTime >= 1.4) {
      key = "scratchSelf";
      pet.state = "idle";
    } else {
      key = "idle";
      pet.state = "idle";
    }
  }

  pet.chaseKey = key;
  pet.chaseFrameTimer = finite(pet.chaseFrameTimer, 0) + d;
  if (pet.chaseFrameTimer >= 0.16) {
    pet.chaseFrameTimer = 0;
    pet.chaseFrame = (finite(pet.chaseFrame, 0) + 1) % COMPASS_TILES[key].length;
  }
  const seq = COMPASS_TILES[key] || COMPASS_TILES.idle;
  pet.tile = seq[finite(pet.chaseFrame, 0) % seq.length];
}

export function stepPet(pet, platforms, ball, pointer, cursorChase, bounds, dt, opts) {
  const res = { landedPlatformId: null, caughtBall: false, speech: null };
  const reducedMotion = Boolean(opts?.reducedMotion);
  const b = safeBounds(bounds);
  const d = clamp(finite(dt, 0.016), 0, 0.12);
  const list = Array.isArray(platforms) ? platforms : [];
  const pw = clamp(finite(pet.width, 64), 24, 128);
  const ph = clamp(finite(pet.height, 64), 24, 128);
  const marginX = Math.min(pw * 0.4, b.width * 0.25);
  const minY = Math.min(24, b.height * 0.25);

  pet.width = pw;
  pet.height = ph;
  pet.x = clamp(finite(pet.x, b.width * 0.5), marginX, b.width - marginX);
  pet.y = clamp(finite(pet.y, b.height), minY, b.height);
  pet.vx = finite(pet.vx, 0);
  pet.vy = finite(pet.vy, 0);
  pet.facing = pet.facing < 0 ? -1 : 1;

  if (pet.dragging) {
    pet.grounded = false;
    pet.supportId = null;
    pet.vx = 0;
    pet.vy = 0;
    pet.state = "fall";
    pet.chaseKey = "alert";
    pet.tile = COMPASS_TILES.alert[0];
    return res;
  }

  // Smooth 8-direction cursor chase for ALL 12 AI mascots when enabled.
  if (cursorChase && pointer &&
      Number.isFinite(pointer.x) && Number.isFinite(pointer.y) &&
      !(reducedMotion && ball && ball.active)) {
    if (reducedMotion) {
      pet.vx = 0;
      pet.vy = 0;
      const calm = pet.state === "sleep" || pet.state === "sleeping" ? "sleep" : "idle";
      pet.state = calm;
      pet.chaseKey = calm === "sleep" ? "sleeping" : "idle";
      pet.tile = COMPASS_TILES[pet.chaseKey][0];
      return res;
    }
    stepCursorChase(pet, pointer, b, marginX, d);
    return res;
  }

  if (finite(pet.ballTimer, 0) > 0) {
    pet.ballTimer = Math.max(0, pet.ballTimer - d);
    pet.vx = 0;
    if (pet.ballTimer === 0 && pet.grounded) pet.state = "idle";
  }

  // Validate current platform support (ride smooth drags, detach on pull-out or removal).
  let support = null;
  if (pet.grounded && pet.supportId !== null && pet.supportId !== undefined) {
    const plat = list.find((p) => p && p.id === pet.supportId);
    if (plat) {
      const pdx = finite(plat.dx, 0);
      const pdy = finite(plat.dy, 0);
      const prevX = finite(plat.x, 0) - pdx;
      const onPrev = pet.x >= prevX - 4 && pet.x <= prevX + finite(plat.w, 0) + 4;
      if (onPrev && Math.abs(pdx) <= CARRY_MAX_DX && Math.abs(pdy) <= CARRY_MAX_DY) {
        pet.x += pdx;
        pet.y = finite(plat.y, pet.y);
      }
      if (pet.x >= finite(plat.x, 0) - 4 && pet.x <= finite(plat.x, 0) + finite(plat.w, 0) + 4 &&
          Math.abs(pet.y - finite(plat.y, pet.y)) <= 12) {
        support = plat;
        pet.y = finite(plat.y, pet.y);
      }
    }
    if (!support) {
      pet.grounded = false;
      pet.supportId = null;
      pet.state = "fall";
      pet.vy = Math.max(pet.vy, 120);
    }
  }

  // Scoop upward only when a platform actively sweeps up across the pet's feet (never hijack upward jumps).
  if (pet.vy >= 0) {
    for (const plat of list) {
      if (!plat) continue;
      const py = finite(plat.y, 0);
      const pdy = finite(plat.dy, 0);
      const prevTop = py - pdy;
      const px = finite(plat.x, 0);
      if (pdy < 0 && prevTop >= pet.y && py < pet.y &&
          pet.x >= px && pet.x <= px + finite(plat.w, 0)) {
        const wasAirborne = !pet.grounded;
        const impactVy = Math.max(0, pet.vy) + Math.min(240, Math.abs(pdy) * 8);
        pet.y = py;
        pet.vy = 0;
        pet.grounded = true;
        pet.supportId = plat.id;
        support = plat;
        if (wasAirborne || pet.state === "fall" || pet.state === "jump") {
          pet.state = "idle";
          plat.dipVy = finite(plat.dipVy, 0) + clamp(impactVy * 0.14, 28, 220);
          res.landedPlatformId = plat.id;
        }
        break;
      }
    }
  }

  if (!pet.grounded) {
    const prevY = pet.y;
    if (pet.state === "wallclimb") pet.vx = 0;
    pet.vy = Math.min(2000, pet.vy + GRAVITY * d);
    pet.x = clamp(pet.x + pet.vx * d, marginX, b.width - marginX);
    pet.y += pet.vy * d;

    if (pet.vy >= 0) {
      let best = null;
      for (const plat of list) {
        if (!plat) continue;
        const py = finite(plat.y, 0);
        if (prevY <= py + 4 && pet.y >= py &&
            pet.x >= finite(plat.x, 0) - 4 && pet.x <= finite(plat.x, 0) + finite(plat.w, 0) + 4) {
          if (!best || py < best.y) best = plat;
        }
      }
      if (best) {
        pet.y = finite(best.y, pet.y);
        best.dipVy = finite(best.dipVy, 0) + clamp(pet.vy * 0.14, 28, 220);
        pet.vy = 0;
        pet.vx *= 0.3;
        pet.grounded = true;
        pet.supportId = best.id;
        pet.state = "idle";
        res.landedPlatformId = best.id;
      }
    }

    if (!pet.grounded && pet.y >= b.height) {
      pet.y = b.height;
      pet.vy = 0;
      pet.vx *= 0.4;
      pet.grounded = true;
      pet.supportId = null;
      pet.state = "idle";
      res.landedPlatformId = "floor";
    } else if (!pet.grounded) {
      pet.state = pet.state === "wallclimb" && pet.vy < 0 ? "wallclimb" : (pet.vy < -40 ? "jump" : "fall");
    }
  } else if (pet.ballTimer <= 0) {
    // Active ball chase takes priority over idle roaming.
    if (ball && ball.active) {
      const bdx = finite(ball.x, pet.x) - pet.x;
      const bdy = finite(ball.y, pet.y) - (pet.y - ph * 0.35);
      if (Math.hypot(bdx, bdy) <= Math.max(28, pw * 0.48)) {
        ball.active = false;
        pet.ballTimer = 2.0;
        pet.vx = 0;
        pet.state = "with_ball";
        res.caughtBall = true;
        res.speech = `${pet.name || SPECIES_LABELS[pet.species] || "星灵"} 接住折射球啦`;
      } else {
        const dir = bdx >= 0 ? 1 : -1;
        pet.facing = dir;
        pet.vx = dir * 138;
        pet.state = "run";
        pet.x += pet.vx * d;
        if (support && (pet.x < support.x + 2 || pet.x > support.x + support.w - 2)) {
          pet.grounded = false;
          pet.supportId = null;
          pet.vy = -140;
          pet.state = "jump";
        } else if (pet.y >= b.height - 1 && bdy < -55 && Math.abs(bdx) < 120) {
          pet.grounded = false;
          pet.supportId = null;
          pet.vy = -490;
          pet.state = "jump";
        }
      }
    } else if (reducedMotion) {
      pet.vx = 0;
      if (pet.state !== "lie" && pet.state !== "sleep") pet.state = "idle";
    } else {
      pet.stateTimer = finite(pet.stateTimer, 2) - d;
      if (pet.stateTimer <= 0) {
        const roll = Math.random();
        if (roll < 0.24) {
          pet.state = "idle";
          pet.vx = 0;
          pet.stateTimer = 1.4 + Math.random() * 1.8;
        } else if (roll < 0.36) {
          pet.state = "sleep";
          pet.vx = 0;
          pet.stateTimer = 2.2 + Math.random() * 2.0;
        } else if (roll < 0.48) {
          pet.state = "think";
          pet.vx = 0;
          pet.stateTimer = 1.5 + Math.random() * 1.4;
        } else if (roll < 0.58) {
          pet.state = "code";
          pet.vx = 0;
          pet.stateTimer = 1.8 + Math.random() * 1.4;
        } else if (roll < 0.65) {
          pet.state = "celebrate";
          pet.vx = 0;
          pet.stateTimer = 1.1 + Math.random() * 0.8;
        } else if (roll < 0.82) {
          pet.state = "run";
          pet.facing = Math.random() < 0.5 ? -1 : 1;
          pet.vx = pet.facing * 92;
          pet.stateTimer = 1.6 + Math.random() * 1.4;
        } else {
          pet.state = "walk";
          pet.facing = Math.random() < 0.5 ? -1 : 1;
          pet.vx = pet.facing * 44;
          pet.stateTimer = 2.0 + Math.random() * 2.2;
        }
      }

      if (pet.state === "walk" || pet.state === "run") {
        pet.x += pet.vx * d;
        const leftEdge = support ? support.x + 12 : marginX;
        const rightEdge = support ? support.x + support.w - 12 : b.width - marginX;
        if (pet.x <= leftEdge) {
          pet.x = leftEdge;
          pet.facing = 1;
          pet.vx = Math.abs(pet.vx);
        } else if (pet.x >= rightEdge) {
          pet.x = rightEdge;
          pet.facing = -1;
          pet.vx = -Math.abs(pet.vx);
        }
      }
    }
  }

  pet.x = clamp(pet.x, marginX, b.width - marginX);
  pet.y = clamp(pet.y, minY, b.height);

  const key = pet.state === "sleep" || pet.state === "lie" ? "sleeping"
    : pet.state === "run" || pet.state === "walk" ? (pet.facing >= 0 ? "E" : "W")
    : pet.state === "with_ball" || pet.state === "fall" || pet.state === "jump" ? "alert"
    : pet.state === "celebrate" || pet.state === "swipe" ? "scratchSelf"
    : "idle";
  pet.chaseKey = key;
  pet.chaseFrameTimer = finite(pet.chaseFrameTimer, 0) + d;
  if (pet.chaseFrameTimer >= 0.16) {
    pet.chaseFrameTimer = 0;
    pet.chaseFrame = (finite(pet.chaseFrame, 0) + 1) % COMPASS_TILES[key].length;
  }
  pet.tile = COMPASS_TILES[key][finite(pet.chaseFrame, 0) % COMPASS_TILES[key].length];

  return res;
}
