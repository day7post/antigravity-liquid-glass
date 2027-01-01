# Design Spec: Open-Source Interactive Pets × Liquid Glass Platform Studio (方案 A)

## 1. Intent & Why
Replace the procedural placeholder blob with authentic, community-loved **MIT-licensed open-source interactive pets** from GitHub (`tonybaloney/vscode-pets` and `adryd325/oneko.js`), and fuse them physically with the **Liquid Glass UI** (`eSheep`-inspired window/card platform gravity, damped spring glass impact ripples, parabolic refractive ball-chasing, and `oneko` 8-directional cursor-following).

## 2. Open-Source Assets & License Hygiene (100% Pure MIT)
During repository inspection we verified that `tonybaloney/vscode-pets/media/dog` carries a `CC BY-ND 4.0` sub-license, whereas the core repo and the directories below are **pure MIT**. To keep `day7post/antigravity-liquid-glass` 100% MIT-clean, we bundle only MIT-licensed sprites (inlined as Data URIs for offline `default-src 'none'` MCP App compliance) with full attribution in `THIRD_PARTY_NOTICES.md`:

1. **Totoro 龙猫** (`tonybaloney/vscode-pets/media/totoro`, MIT): 11 animations (`idle`, `walk`, `run`, `lie`, `swipe`, `jump`, `fall_from_grab`, `land`, `wallclimb`, `wallgrab`, `with_ball`).
2. **Fox 小狐狸 — Red & Arctic White** (`tonybaloney/vscode-pets/media/fox`, MIT): `idle`, `walk`, `walk_fast`, `run`, `lie`, `swipe`, `with_ball`.
3. **Oneko 经典跟鼠灵猫** (`adryd325/oneko.js`, MIT): 32×32 sprite sheet (`oneko.gif`) with full 8-direction cursor chase (`N/NE/E/SE/S/SW/W/NW`), `!` alert, self-scratch, wall-scratch, yawn, and `zzz` sleep state machine.
4. **Panda 大熊猫** (`tonybaloney/vscode-pets/media/panda`, MIT): `idle`, `walk`, `run`, `lie`, `swipe`, `with_ball`.
5. **Rubber Duck 小黄鸭** (`tonybaloney/vscode-pets/media/rubber-duck`, MIT): `idle`, `walk`, `run`, `swipe`, `with_ball`.

## 3. Goals, Non-Goals & Anti-Goals
- **Goals**:
  - Multi-pet roster (spawn 1–4 open-source pets simultaneously; pick species, name, and remove/reset).
  - **Liquid Glass Platform Physics (`eSheep` mechanic)**: Draggable `feDisplacementMap` Liquid Glass cards have real AABB collision surfaces. Pets can be grabbed and dropped onto glass cards, walk along card tops, ride moving cards, climb walls, and compress the glass card with a damped spring + specular ripple on landing.
  - **Parabolic Refractive Ball Toss (`vscode-pets` mechanic)**: Drag-flick or click "抛折射球" to launch a refractive glass ball with gravity, bounce restitution (`0.76`) off floor, walls, and glass cards; pets sprint to intercept and play `with_ball`.
  - **Cursor-Chase Mode (`oneko.js` mechanic)**: Toggleable cursor magnet where `oneko` runs in 8 directions toward the pointer and naps (`zzz`) when idle.
  - **MCP Agent State Sync**: MCP tool `open_liquid_glass_pet` / `sync_agent_activity` lets Antigravity trigger live pet reactions (`thinking`, `coding`, `celebrating`, `resting`) with persistable roster state in `${PLUGIN_DATA}/pet_state.json`.
- **Non-Goals**: Modifying Antigravity's core Electron host DOM outside sanctioned Theme + MCP App surfaces.
- **Anti-Goals**:
  - Zero GPL/AGPL code (`live2d-widget`, `clawd-on-desk`) or proprietary Live2D runtimes.
  - Zero external CDN fetches (must pass `default-src 'none'` CSP offline).
  - No stiff "sticker pasted over wallpaper" feel — every pet interaction must physically react with the Liquid Glass surfaces.

## 4. Constraints & Budgets
- Single-file `docs/index.html` total size `<= 550 KiB` (all GIF/PNG sprite sheets base64-inlined; well under the 10 MiB MCP App limit).
- Respects `prefers-reduced-motion: reduce` and syncs Dark (`深海极光`) / Light (`晴空水银`) themes live via `@modelcontextprotocol/ext-apps`.

## 5. Approaches Considered
- **Approach A (Selected)**: `vscode-pets` multi-character MIT sprites + `oneko.js` 8-way cursor state machine + `eSheep` draggable Liquid Glass platform & ball physics.
- **Approach B**: Single `oneko.js` cursor cat wrapped in a small SVG lens halo (too limited in pet variety and glass interaction).
- **Approach C**: `BongoCat` desk-edge typing paws (lacks free roaming, ball-fetching, and platform jumping).
