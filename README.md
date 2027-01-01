<div align="center">
  <img src="assets/logo.svg" width="116" height="116" alt="Liquid Glass AI Mascots Logo" />
  <h1>antigravity-liquid-glass</h1>
  <p><strong>Zero-Overlap Liquid Glass UI Theme + 12 Mainstream AI Official Mascots + Full-Screen Transparent Desktop Overlay for Google Antigravity</strong></p>
  <p>面向 Google Antigravity 的开源「零遮挡液态玻璃 UI + 12 大主流 AI 官方桌宠 + 自动状态同步钩子 + Windows 全屏透明穿透桌宠」插件</p>
</div>

---

## Preview / 动态视觉预览

| Dark Mode (`Liquid Glass` Dark) | Light Mode (`Liquid Glass` Light) |
| :---: | :---: |
| <img src="assets/home-dark.svg" width="420" alt="Liquid Glass Dark Wallpaper" /> | <img src="assets/home-light.svg" width="420" alt="Liquid Glass Light Wallpaper" /> |

---

## What's Included / 核心体验 (v2.1.0)

1. **Zero-Overlap Liquid Glass Theme Suite（零遮挡深/浅液态玻璃主题）**
   - **`Liquid Glass`** (`dark` & `light`): Translucent `#rrggbbaa` glass surfaces (`card`, `sidebar`), specular refraction rims (`cardBorder`), chromatic prism syntax colors, and clean GPU-composited caustic Home & Chat SVG wallpapers.
   - **`Liquid Glass Clean`** (`dark` & `light`): Identical translucent glass tokens paired with a distraction-free clean chat canvas.
   - **Zero UI Overlap Guarantee**: Removed `chatColumn` floating overlays and corner blobs from all themes and chat SVGs so messages, code blocks, and input bars are never obscured.

2. **Multi-AI Interactive Roundtable & Live `Clawd on Desk` Bridge（多 AI 真机群聊互动 + 桌面伴侣联动）**
   - **Real Multi-AI Group Chat (`server/multi_ai_bridge.py` + MCP tool `ai_group_chat`)**: Let multiple AI mascots (**大肥鱼 · DeepSeek**, **小克 · Claude**, **哈希仙人 · Codex**, **星灵 · Gemini**, **奇点环 · Grok**, etc.) debate and reply to each other live using real local AI CLI peers (`agent-cast`) with fail-open automatic failover — plus join the conversation yourself anytime from the Liquid Glass Studio **「多 AI 群聊互动 · Multi-AI Roundtable」** panel.
   - **Live `Clawd on Desk` Desktop Choreography**: Automatically discovers `~/.clawd/runtime.json` and pushes non-blocking `POST /state` events (`working` → `attention`) to [`rullerzhou-afk/clawd-on-desk`](https://github.com/rullerzhou-afk/clawd-on-desk) as each AI speaks, animating multi-pet desktop companions (`Whale-chan`, `Clawd Alive`, `Hash Sage`) side-by-side in real time.

3. **12 Mainstream AI Official Mascots × Non-Overlap Liquid Glass Physics（12 大 AI 官方桌宠）**
   - **100% Original Procedural Vector Art** rendered on Canvas 2D (`src/ai_mascots.js`) and Pillow (`server/desktop_overlay.py`) — zero third-party sprite bitmaps, zero external requests, pure MIT license:

| Mascot ID | Companion Name | AI Brand | Signature Visual |
| :--- | :--- | :--- | :--- |
| `deepseek` | 大肥鱼 | DeepSeek | Plump cobalt blue whale with rising bubbles |
| `claude` | 小克 (Clawd) | Claude / Anthropic | Iconic terracotta pixel companion with waving claws |
| `gemini` | 星灵 | Gemini / Google | Prismatic four-point star with orbiting halo spark |
| `openai` | 螺旋花 | OpenAI / ChatGPT | Emerald rotating six-petal blossom |
| `grok` | 奇点环 | Grok / xAI | Obsidian singularity orb with luminous slash ring |
| `kimi` | 月影 | Kimi / Moonshot AI | Crescent moon with companion star |
| `qwen` | 星云 | Qwen / Tongyi | Iridescent purple-indigo hexagonal crystal |
| `openclaw` | 小龙虾 | OpenClaw | Coral-orange twin-pincer lobster |
| `glm` | 智谱星 | GLM / Zhipu AI | Faceted cyan-blue diamond prism |
| `minimax` | 声波灵 | MiniMax | Rose-pink rhythmic soundwave equalizer spirit |
| `doubao` | 豆包 | Doubao / ByteDance | Sky-blue bean wearing studio headphones |
| `copilot` | 护目镜 | GitHub Copilot | Emerald aviator visor helmet with dual glowing lenses |

   - **Multi-Mascot Roster (`1–4` active)** with real-time **AABB non-overlap platform separation** (`resolvePlatformOverlap`), **clipped-free auto-flipping speech bubbles** (`computeSafeBubbleRect`), **damped Hookean spring refraction ripples**, **parabolic refractive ball slingshot**, and **8-direction cursor-chase mode** across all 12 mascots.
   - **Auto-Match Active Model**: Automatically matches and invites the active conversation model's official mascot (`deepseek-r1`, `claude-opus`, `gemini-2.5-pro`, `gpt-4o`, `grok-3`, `kimi-k2`, `qwen3`, `glm4`, `minimax`, `doubao`, `openclaw`, `copilot`).

3. **Antigravity Lifecycle Hooks（全自动 Agent 陪伴同步）**
   - `hooks.json` + fail-open `hooks/pet_hook.py` automatically react to `SessionStart` (`idle`), `PreInvocation` (`thinking` + `modelName` auto-match), `PreToolUse` / `PostToolUse` (`coding` + tool name), and `Stop` (`celebrating`). Always outputs `{}` and exits `0` in `< 3s`.

4. **Native Full-Screen Click-Through Transparent Desktop Overlay（全屏透明穿透桌宠）**
   - One-click **「开启全屏透明桌宠」 / 「关闭全屏桌宠」** in the Studio header (via MCP tool `toggle_desktop_overlay`), backed by `server/desktop_overlay.py` (`tkinter` + `Pillow` + Win32 `WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE`).
   - Supports **3 docking modes**: `bottom` (任务栏底边), `window-top` (当前窗口顶边 via DWM bounds), and `top` (屏幕顶边), with instant synced ball-toss, feeding, and petting.

5. **Compressed Offline Single-File Studio（纯离线单文件舞台）**
   - `docs/index.html` is a self-contained offline bundle (`<= 320 KiB`, zero external `http(s)://` URLs) usable directly in any browser or as an Antigravity MCP App (`ui://liquid-glass/studio.html`).

---

## Installation / 安装方法

Clone directly into your global Antigravity plugins directory (`~/.gemini/config/plugins/liquid-glass`):

### macOS / Linux
```bash
git clone https://github.com/day7post/antigravity-liquid-glass.git ~/.gemini/config/plugins/liquid-glass
```

### Windows (PowerShell)
```powershell
git clone https://github.com/day7post/antigravity-liquid-glass.git "$HOME\.gemini\config\plugins\liquid-glass"
```

Optional (only needed for the native Windows full-screen transparent desktop overlay):
```powershell
pip install pillow
```

### Apply in Antigravity / 启用方式
1. Open **Plugins -> Installed -> Liquid Glass UI** (or **Settings -> Appearance -> Preset**) and click **Apply** on **Liquid Glass** or **Liquid Glass Clean**.
2. Open **AI 官方液态桌宠 · Liquid Glass** from the **Left Sidebar** or the **Side Pane `+` menu** (or ask the agent to call `open_liquid_glass_pet` / `toggle_desktop_overlay`).

---

## Verification / 自动化工程校验

Requires Node.js 20+, Python 3.10+, and `pillow` (for headless desktop overlay self-test):

```bash
node tests/test_physics.mjs
python tests/verify_liquid_glass.py
```

Verifies:
- Zero hardcoded local user paths across all tracked git files
- Zero-overlap theme invariants (`0` `chatColumn` entries, `0` `chat-column-*.svg`, `0` blocking `rx="160"` / `.corner-pet` layers in chat SVGs, 100% `<defs>` ID bijection, and exhaustive WCAG AA contrast across all 4 themes & 5 SVGs)
- All 12 AI mascots Canvas 2D draw routines, `detectMascotFromModel`, `resolvePlatformOverlap` (200 random layouts), `computeSafeBubbleRect` (200 corner/edge trials), platform pull-out, anti-tunneling sub-stepped ball bounce, 8-direction cursor chase, and `prefers-reduced-motion`
- Single-file `docs/index.html` budget (`<= 320 KiB`), valid JS (`vm.Script`), all 12 AI mascot IDs present, zero legacy animal references, and zero external `http(s)://` URLs
- `hooks.json` schema + live fail-open subprocess tests of `hooks/pet_hook.py` (`SessionStart`, `PreInvocation`, `PreToolUse`, `Stop`, invalid JSON)
- `server/liquid_glass_mcp.py` 500-state fuzz test across all 12 AI mascots + live stdio JSON-RPC 2.0 test (`open_liquid_glass_pet`, `sync_agent_activity`, `toggle_desktop_overlay`, `save_pet_state`)
- `python server/desktop_overlay.py --self-test` (216 headless chroma-safe Pillow frames + 600 bubble bounds checks)

---

## Credits & License

See [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md) for bundled MIT dependency notices (`@modelcontextprotocol/ext-apps`) and trademark acknowledgements.

[MIT](./LICENSE) © day7post
