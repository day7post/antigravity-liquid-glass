# All Mainstream AI Official Mascots × Zero-Overlap Liquid Glass & Full-Screen Overlay Plan

**Goal:** Eliminate UI visual overlap in Antigravity chat themes, replace generic animals with all 12 mainstream AI official mascots (DeepSeek 大肥鱼, Claude 小克 Clawd, Gemini/Antigravity, OpenAI/Codex, Grok, Kimi, Qwen, OpenClaw, GLM, MiniMax, Doubao, Copilot), add Antigravity `hooks.json` real-time agent-state sensing, and ship a native Windows full-screen click-through transparent desktop overlay (`server/desktop_overlay.py`) synced with MCP App `docs/index.html`.

## Global Constraints
- 100% pure MIT license (zero GPL/AGPL code, zero CC BY-ND assets, zero hardcoded local user paths).
- Zero UI overlap:
  1. Remove `wallpapers.chatColumn` and remove static right-margin corner rings/cat from `assets/chat-dark.svg` & `assets/chat-light.svg` so Antigravity's floating `Overview` panel and Markdown tables never visually intersect background lines.
  2. Enforce AABB non-overlapping separation between draggable Liquid Glass platforms in `src/physics.js` (`resolvePlatformOverlap`) and inward-flipping speech bubbles.
  3. Full-screen Windows overlay uses `WS_EX_LAYERED` chroma-key click-through (`#010203`), stays inside `SPI_GETWORKAREA`, docks safely along taskbar/window top edges, and never steals keyboard focus (`WS_EX_NOACTIVATE`).
- Offline MCP App CSP (`default-src 'none'`), `docs/index.html <= 320 KiB` (50%+ compression vs previous 517 KiB), WCAG AA contrast preserved (`body >= 4.5:1`, `accent/syntax >= 3.0:1`).
- Antigravity `hooks.json` MUST be strictly fail-open (`exit 0`, valid JSON `{}`, timeout <= 3s, `< 50ms` execution).

## Tasks
1. **Task 1 (Zero-Overlap Themes + 12 AI Official Mascot Engine)**:
   - Remove `chatColumn` from `themes/liquid-glass-dark.json` & `themes/liquid-glass-light.json`; clean `assets/chat-dark.svg`, `assets/chat-light.svg`, `assets/home-dark.svg`, `assets/home-light.svg` into pure seamless Liquid Glass ambient refraction fields with zero overlapping lines/corner clutter.
   - Create `src/ai_mascots.js` defining all 12 mainstream AI official mascots (`deepseek`, `claude`, `gemini`, `openai`, `grok`, `kimi`, `qwen`, `openclaw`, `glm`, `minimax`, `doubao`, `copilot`) with kinetic Canvas 2D / SVG draw routines for all animation states (`idle`, `walk`, `run`, `think`, `code`, `celebrate`, `sleep`, `fall`, `with_ball`).
   - Update `src/physics.js` + `tests/test_physics.mjs` with `AI_MASCOT_IDS` (12 IDs), `resolvePlatformOverlap(platforms, bounds)` (strict non-overlapping platform invariant), and `computeSafeBubbleRect(pet, bubbleW, bubbleH, bounds)` (zero-clipping bubble invariant).
2. **Task 2 (Antigravity `hooks.json` + MCP Overlay Control + Full-Screen Click-Through Windows Overlay)**:
   - Upgrade `server/liquid_glass_mcp.py` for the 12 AI mascot IDs (default roster: `deepseek` 大肥鱼, `claude` 小克 Clawd, `gemini` 星灵), add `toggle_desktop_overlay(enabled, action, dockEdge)` MCP tool (spawning/stopping `server/desktop_overlay.py` cleanly via PID file in `PLUGIN_DATA`, signaling instant commands via `overlayCmd`/`cmdSeq`), and auto-map `modelName` to AI mascot ID.
   - Create `hooks.json` + `hooks/pet_hook.py` (fail-open Antigravity lifecycle hook for `SessionStart`, `PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop` updating `pet_state.json` atomically in `< 15ms`).
   - Create `server/desktop_overlay.py` (Windows native `tkinter` + `Pillow` + `ctypes` Win32 `WS_EX_TOPMOST | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE` transparent click-through full-screen AI mascot overlay rendering all 12 crisp animated AI mascots, global cursor chase, full-screen bouncing refractive glass ball, taskbar & active-window top-edge walking, auto-flip non-overlapping speech bubbles, right-click quick menu, and live `pet_state.json` sync).
3. **Task 3 (Zero-Overlap Liquid Glass Studio Bundle, Full Verification, Merge & GitHub Release)**:
   - Update `src/client_entry.js` & `src/template.html` to showcase all 12 mainstream AI official mascots, enforce non-overlapping glass card physics, add one-click "开启/关闭全屏桌宠" button calling `toggle_desktop_overlay`, remove old animal `src/sprites.js`/`scripts/build_sprites.py` bloat, and bundle `docs/index.html` (`<= 320 KiB`).
   - Update `tests/verify_liquid_glass.py` & `README.md` & `THIRD_PARTY_NOTICES.md` covering all 12 AI mascots, zero-overlap theme/platform/bubble invariants, `hooks.json` + `hooks/pet_hook.py` fail-open tests, `desktop_overlay.py` headless frame-renderer & geometry unit tests, and WCAG AA contrast.
