# Which browser to use

- **On the user's Mac** (`mcp__claude-in-chrome__*` tools exist): use Claude in Chrome for every web page, including local dev servers. It is the user's own signed-in Chrome. Use T3's built-in browser (`preview_*` tools) only when the user asks for it.
- **On a Coder devbox** (no Claude in Chrome tools): use T3's built-in browser (`preview_*` tools). The box can't reach the user's Chrome.
- Never open Safari or another app's window through computer use to view a web page.
