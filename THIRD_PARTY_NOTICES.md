# Third-Party Notices

Starting with **v2.0.0**, all 12 AI mascot visuals in `antigravity-liquid-glass` are **100% original procedural vector illustrations** rendered via Canvas 2D (`src/ai_mascots.js`) and Pillow (`server/desktop_overlay.py`).
No third-party raster sprite packs, GPL/AGPL code, or `CC BY-ND` assets are bundled in this repository.

## Bundled Open-Source Dependencies

### @modelcontextprotocol/ext-apps

- Repository: https://github.com/modelcontextprotocol/ext-apps
- License: MIT License
- Usage: Bundled offline into `docs/index.html` for MCP App host communication (`App`, `applyDocumentTheme`, `applyHostStyleVariables`).

```text
MIT License

Copyright (c) Model Context Protocol Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Optional Runtime Dependency

### Pillow (PIL Fork)

- Repository: https://github.com/python-pillow/Pillow
- License: MIT-CMU License
- Usage: Used at runtime only by `server/desktop_overlay.py` when launching the optional native full-screen transparent desktop overlay (not bundled in this repository).

## Community Inspirations & Trademark Notice

- Optical refraction, frosted glass surfaces, and desktop companion physics draw conceptual inspiration from the open-source Liquid Glass and desktop pet ecosystems (`shuding/liquid-glass`, `rdev/liquid-glass-react`, `archisvaze/liquid-glass`, `moekoelueker/open-glass-ui`, and classic desktop pet interaction patterns).
- All AI brand names (DeepSeek, Claude/Anthropic, Gemini/Google, OpenAI, Grok/xAI, Kimi/Moonshot AI, Qwen/Alibaba, OpenClaw, GLM/Zhipu AI, MiniMax, Doubao/ByteDance, GitHub Copilot) remain trademarks of their respective owners. The 12 companion mascots in this plugin are original community vector tributes and are not affiliated with or endorsed by those organizations.
