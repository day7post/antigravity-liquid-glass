<div align="center">
  <img src="assets/logo.svg" width="116" height="116" alt="Liquid Glass Pet Logo" />
  <h1>antigravity-liquid-glass</h1>
  <p><strong>Dynamic Liquid Glass UI Theme + Interactive Companion Pet ("Mochi 琉璃团子") for Google Antigravity</strong></p>
  <p>面向 Google Antigravity 的开源「动态液态玻璃 UI + 琉璃小宠」主题与交互式 MCP 应用插件</p>
</div>

---

## Preview / 动态视觉预览

| Dark Mode + Animated Mochi (`Liquid Glass` Dark) | Light Mode + Animated Mochi (`Liquid Glass` Light) |
| :---: | :---: |
| <img src="assets/home-dark.svg" width="420" alt="Liquid Glass Dark Wallpaper with Mochi Pet" /> | <img src="assets/home-light.svg" width="420" alt="Liquid Glass Light Wallpaper with Mochi Pet" /> |

---

## What's Included / 三合一体验

1. **Dynamic Liquid Glass Theme Suite（深/浅双模动态液态玻璃主题）**
   - **`Liquid Glass`** (`dark` & `light`): Translucent `#rrggbbaa` glass surfaces (`card`, `sidebar`), specular refraction rims (`cardBorder`), chromatic prism syntax colors, animated caustic Home & Chat SVG wallpapers, floating `chatColumn` glass reading sheet, and an animated **Liquid Glass Neko Pet** breathing, blinking, wagging its tail, and blowing crystal bubbles.
   - **`Liquid Glass Clean`** (`dark` & `light`): Identical translucent glass tokens + animated Home Liquid Glass Pet wallpaper, paired with a distraction-free clean chat canvas.
2. **Interactive Liquid Glass & Companion Pet MCP App（侧边栏 / 副面板交互式琉璃小宠工作室）**
   - Bundled zero-dependency Python MCP App server (`server/liquid_glass_mcp.py` + `docs/index.html` built on `@modelcontextprotocol/ext-apps`).
   - Registers **`琉璃小宠 · Liquid Glass`** directly in Antigravity's **Left Sidebar (`global`)** and **Side Pane `+` menu (`aux_pane`)**:
     - Real-time SVG `feDisplacementMap` draggable refractive glass lens (`0–60px` live refraction, frosted blur, chromatic edge dispersion, caustic flow speed).
     - Spring-physics interactive pet **琉璃团子 Mochi**: drag & squish like molten jelly, pet/rub for pink-cyan ripples, feed starlight dew (`投喂晶露`), toss refractive pearls (`抛折射球`), morph forms (`琉璃猫` / `极光水母` / `棱镜水滴`), switch glass accessories (`星冕光环` / `棱镜蝴蝶结`), and run a **25:00 Focus Companion Timer**.
3. **Standalone Web / GitHub Pages Playground（独立网页在线体验）**
   - `docs/index.html` runs standalone in any modern browser (with automatic `localStorage` fallback outside Antigravity).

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

### Apply in Antigravity / 启用方式
1. Open **Plugins -> Installed -> Liquid Glass UI** (or **Settings -> Appearance -> Preset**) and click **Apply** on **Liquid Glass** or **Liquid Glass Clean**.
2. Open **琉璃小宠 · Liquid Glass** from the **Left Sidebar** or the **Side Pane `+` menu** (or ask the agent to call `open_liquid_glass_pet`) to interact with Mochi and tune live refraction!

---

## Verification / 自动化工程校验

Zero third-party Python dependencies required (Python 3.10+):

```bash
python tests/verify_liquid_glass.py
```

Verifies:
- JSON manifest & `mcp_config.json` schema + non-reserved theme preset labels
- SVG secure-image sandbox invariants (no DTD, no scripts, no external URLs, 100% `<defs>` ID bijection, `prefers-reduced-motion`, animated pet layers)
- Exhaustive WCAG AA contrast property tests across all alpha-composited glass surfaces (`>= 5.93:1` body text, `>= 4.68:1` syntax & status accents)
- Live stdio JSON-RPC 2.0 end-to-end test of `server/liquid_glass_mcp.py` (`initialize`, `resources/read` `text/html;profile=mcp-app`, `tools/list` entrypoints, `tools/call` state persistence & fuzz property tests)

---

## Credits & Inspiration / 致谢

- [`shuding/liquid-glass`](https://github.com/shuding/liquid-glass) — SVG `feDisplacementMap` refractive lens physics
- [`rdev/liquid-glass-react`](https://github.com/rdev/liquid-glass-react) — Chromatic dispersion accents & frosted glass saturation
- [`archisvaze/liquid-glass`](https://github.com/archisvaze/liquid-glass) — Optical refraction rims & specular highlights
- [`moekoelueker/open-glass-ui`](https://github.com/moekoelueker/open-glass-ui) — Accessible CSS translucent glass surfaces & hairline borders

## License

[MIT](./LICENSE) © day7post
