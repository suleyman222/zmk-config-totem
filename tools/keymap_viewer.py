#!/usr/bin/env python3
"""Render the TOTEM keymap as a one-page cheat sheet (keymap.html).

Reads config/totem.keymap (layers, combos) and the physical key positions in
config/boards/shields/totem/totem-layouts.dtsi, and writes keymap.html next to
the repo root. Run it after changing the keymap file; the Raycast command in
tools/raycast/ runs it automatically every time it opens the sheet.

Note: if you edit keys in ZMK Studio, the keyboard uses Studio's saved keymap,
which this sheet can't see. It always shows what's in the .keymap file.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYMAP = ROOT / "config" / "totem.keymap"
LAYOUT = ROOT / "config" / "boards" / "shields" / "totem" / "totem-layouts.dtsi"
OUT = ROOT / "keymap.html"

# ---------------------------------------------------------------- labels ----
KEY = {
    "SEMI": ";", "SEMICOLON": ";", "COMMA": ",", "DOT": ".", "FSLH": "/", "SLASH": "/",
    "SQT": "'", "APOS": "'", "DQT": '"', "BSLH": "\\", "GRAVE": "`", "TILDE": "~",
    "PIPE": "|", "UNDER": "_", "QMARK": "?", "EXCL": "!", "AT": "@", "HASH": "#",
    "DLLR": "$", "PRCNT": "%", "CARET": "^", "AMPS": "&", "ASTRK": "*", "STAR": "*",
    "LPAR": "(", "RPAR": ")", "LBKT": "[", "RBKT": "]", "LBRC": "{", "RBRC": "}",
    "EQUAL": "=", "PLUS": "+", "MINUS": "-", "LT": "<", "GT": ">", "COLON": ":",
    "DEL": "Del", "BSPC": "⌫", "RET": "⏎", "ENTER": "⏎", "SPACE": "Space", "TAB": "Tab",
    "ESC": "Esc", "UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→",
    "PG_UP": "PgUp", "PG_DN": "PgDn", "HOME": "Home", "END": "End", "CAPS": "Caps",
    "LSHFT": "⇧", "RSHFT": "⇧", "LCTRL": "⌃", "RCTRL": "⌃", "LALT": "⌥", "RALT": "⌥",
    "LGUI": "⌘", "RGUI": "⌘",
    "C_MUTE": "Mute", "C_VOL_UP": "Vol +", "C_VOL_DN": "Vol −", "C_PREV": "⏮",
    "C_NEXT": "⏭", "C_PP": "⏯", "C_BRI_UP": "☀ +", "C_BRI_DN": "☀ −",
    "KP_PLUS": "+", "KP_MINUS": "-", "KP_MULTIPLY": "*",
}
MODS = {"LG": "⌘", "RG": "⌘", "LS": "⇧", "RS": "⇧", "LA": "⌥", "RA": "⌥", "LC": "⌃", "RC": "⌃"}
SPECIAL = {  # macOS-specific combos with a clearer name
    "LG(GRAVE)": "⌘`\nnext win",
    "LG(LS(N4))": "⌘⇧4\nshot",
    "LA(Y)": "¥", "LS(LA(N2))": "€", "LA(N3)": "£",
}
BEHAVIOR = {
    "sys_reset": "Reset", "bootloader": "Flash\nmode", "studio_unlock": "Studio\nunlock",
    "gif": "@gif", "caps_word": "Caps\nword",
}
BT = {"BT_CLR": "BT\nclear", "BT_NXT": "BT\nnext", "BT_PRV": "BT\nprev",
      "BT_CLR_ALL": "BT\nclear all"}
OUT_ = {"OUT_TOG": "USB/BT\ntoggle", "OUT_USB": "→ USB", "OUT_BLE": "→ BT"}


def code_label(code: str) -> str:
    if code in SPECIAL:
        return SPECIAL[code]
    m = re.fullmatch(r"(\w\w)\((.*)\)", code)
    if m and m.group(1) in MODS:
        return MODS[m.group(1)] + code_label(m.group(2)).replace("\n", " ")
    if re.fullmatch(r"(KP_)?N(\d)", code):
        return code[-1]
    if re.fullmatch(r"F\d{1,2}", code):
        return code
    if len(code) == 1:
        return code
    return KEY.get(code, code)


# ---------------------------------------------------------------- parsing ---
def strip_comments(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def block(s: str, start: int) -> str:
    """Return the text inside the braces opening at or after `start`."""
    i = s.index("{", start)
    depth = 0
    for j in range(i, len(s)):
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        if depth == 0:
            return s[i + 1:j]
    raise ValueError("unbalanced braces")


def bindings(text: str) -> list[list[str]]:
    return [b.split() for b in re.findall(r"&[^&]+", text)]


def parse():
    raw = KEYMAP.read_text()
    src = strip_comments(raw)
    defines = {k: v for k, v in re.findall(r"#define\s+(\w+)\s+(\d+)\b", src)}

    km = block(src, src.index('compatible = "zmk,keymap"') - 200)
    layers = []
    for m in re.finditer(r"(\w+)\s*\{", km):
        body = block(km, m.start())
        if "bindings" not in body or "reserved" in body:
            continue
        name = re.search(r'(?:display-name|label)\s*=\s*"([^"]+)"', body)
        binds = bindings(re.search(r"bindings\s*=\s*<(.*?)>\s*;", body, re.S).group(1))
        layers.append({"name": name.group(1) if name else m.group(1), "binds": binds})

    combos = []
    if "zmk,combos" in src:
        cb = block(src, src.index("zmk,combos") - 60)
        for m in re.finditer(r"(\w+)\s*\{", cb):
            body = block(cb, m.start())
            if "{" in body:  # only leaf nodes are combos
                continue
            pos = re.search(r"key-positions\s*=\s*<([^>]*)>", body)
            bnd = re.search(r"bindings\s*=\s*<([^>]*)>", body)
            if pos and bnd:
                combos.append(([int(p) for p in pos.group(1).split()], bindings(bnd.group(1))[0]))

    keys = []
    for m in re.finditer(r"&key_physical_attrs\s+([^>]+)>", LAYOUT.read_text()):
        w, h, x, y, r, rx, ry = (int(v.strip("()")) for v in m.group(1).split())
        keys.append((w, h, x, y, r, rx, ry))
    return defines, layers, combos, keys


# ---------------------------------------------------------------- model -----
def layer_index(tok: str, defines: dict) -> int:
    return int(defines.get(tok, tok))


def describe(b: list[str], defines: dict, names: list[str]) -> dict:
    """Turn one binding into {tap, hold, kind}."""
    beh, args = b[0][1:], b[1:]
    if beh == "kp":
        return {"tap": code_label(args[0]), "hold": "", "kind": "key"}
    if beh in ("mt", "hml", "hmr"):
        return {"tap": code_label(args[1]), "hold": code_label(args[0]), "kind": "mod"}
    if beh == "lt":
        return {"tap": code_label(args[1]), "hold": names[layer_index(args[0], defines)],
                "kind": "layer", "layer": layer_index(args[0], defines)}
    if beh in ("mo", "tog", "to", "sl"):
        verb = {"mo": "hold", "tog": "toggle", "to": "go to", "sl": "next key"}[beh]
        return {"tap": names[layer_index(args[0], defines)], "hold": verb,
                "kind": "layer", "layer": layer_index(args[0], defines)}
    if beh == "trans":
        return {"tap": "", "hold": "", "kind": "trans"}
    if beh == "none":
        return {"tap": "", "hold": "", "kind": "none"}
    if beh == "bt":
        return {"tap": BT.get(args[0], args[0]) + (f" {args[1]}" if len(args) > 1 else ""),
                "hold": "", "kind": "system"}
    if beh == "out":
        return {"tap": OUT_.get(args[0], args[0]), "hold": "", "kind": "system"}
    if beh in BEHAVIOR:
        kind = "system" if beh in ("sys_reset", "bootloader", "studio_unlock") else "key"
        return {"tap": BEHAVIOR[beh], "hold": "", "kind": kind}
    return {"tap": beh, "hold": "", "kind": "key"}


def build(defines, layers, combos, keys):
    names = [l["name"] for l in layers]
    model = [[describe(b, defines, names) for b in l["binds"]] for l in layers]
    n = len(keys)
    for i, l in enumerate(layers):
        if len(l["binds"]) != n:
            sys.exit(f"layer {l['name']} has {len(l['binds'])} bindings, expected {n}")

    # Transparent keys show what they fall through to (from the base layer), faded.
    for layer in model[1:]:
        for p, k in enumerate(layer):
            if k["kind"] == "trans":
                k["tap"] = model[0][p]["tap"]

    # How to reach each layer: which keys you hold, and from where.
    reach = {0: []}
    for _ in range(len(layers)):
        for li, layer in enumerate(model):
            if li not in reach:
                continue
            for p, k in enumerate(layer):
                tgt = k.get("layer")
                if tgt is not None and tgt not in reach:
                    reach[tgt] = reach[li] + [(li, p)]
    alt = {}  # other routes, for the subtitle
    for li, layer in enumerate(model):
        for p, k in enumerate(layer):
            tgt = k.get("layer")
            if tgt is not None and li in reach:
                alt.setdefault(tgt, [])
                route = reach[li] + [(li, p)]
                if route not in alt[tgt]:
                    alt[tgt].append(route)
    return names, model, reach, alt


# ---------------------------------------------------------------- render ----
def key_svg(k, geo, held=False, combo=False):
    w, h, x, y, r, rx, ry = geo
    pad = 4
    cls = f"key k-{k['kind']}" + (" held" if held else "")
    out = [f'<g class="{cls}" transform="rotate({r / 100} {rx} {ry})">',
           f'<rect x="{x + pad}" y="{y + pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="9"/>']
    cx, cy = x + w / 2, y + h / 2
    lines = k["tap"].split("\n") if k["tap"] else []
    longest = max((len(s) for s in lines), default=0)
    fs = 32 if longest <= 2 else 25 if longest <= 4 else 21 if longest <= 6 else 18
    if k["hold"] or held:
        cy -= 10
    start = cy - (len(lines) - 1) * fs * 0.55
    for i, line in enumerate(lines):
        out.append(f'<text class="tap" x="{cx}" y="{start + i * fs * 1.1}" font-size="{fs}">'
                   f"{html.escape(line)}</text>")
    sub = "held" if held else k["hold"]
    if sub:
        out.append(f'<text class="hold" x="{cx}" y="{y + h - 17}" font-size="19">'
                   f"{html.escape(sub)}</text>")
    out.append("</g>")
    return "".join(out)


def render(names, model, reach, alt, combos, keys):
    minx = min(k[2] for k in keys) - 10
    miny = min(k[3] for k in keys) - 10
    maxx = max(k[2] + k[0] for k in keys) + 10
    maxy = max(k[3] + k[1] for k in keys) + 40  # room for rotated thumbs
    vb = f"{minx} {miny} {maxx - minx} {maxy - miny}"
    base = model[0]

    def hold_name(route):
        return " + ".join(base[p]["tap"].replace("\n", " ") for _, p in route)

    panels = []
    for li, layer in enumerate(model):
        held_pos = {p for _, p in reach.get(li, [])}
        if li == 0:
            how = "always on · small text = what you get when you hold the key"
        else:
            how = "hold " + "  or  ".join(hold_name(r) for r in alt.get(li, [reach[li]]))
        svg = "".join(key_svg(k, keys[p], held=(p in held_pos)) for p, k in enumerate(layer))
        panels.append(f'''
      <section class="panel">
        <h2><span class="lname">{html.escape(names[li])}</span><span class="how">{html.escape(how)}</span></h2>
        <svg viewBox="{vb}" role="img" aria-label="{html.escape(names[li])} layer">{svg}</svg>
      </section>''')

    combo_items = "".join(
        f"<li><kbd>{' + '.join(html.escape(base[p]['tap'].replace(chr(10), ' ')) for p in pos)}</kbd>"
        f" → {html.escape(describe(b, {}, names)['tap'].replace(chr(10), ' '))}</li>"
        for pos, b in combos)

    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TOTEM Keymap</title>
<style>
  :root {{
    --bg: #f6f5f2; --panel: #ffffff; --ink: #1d1d1f; --muted: #6e6e73; --line: #d2d0cb;
    --key: #fbfaf8; --faint: #b9b6af; --accent: #2f6fde; --accent-soft: #e4ecfb;
    --mod: #b5651d; --sys: #8a3ffc; --sys-soft: #efe7fd; --held: #2f6fde;
  }}
  @media (prefers-color-scheme: dark) {{
    :root:not([data-theme="light"]) {{
      --bg: #161617; --panel: #1f1f21; --ink: #f2f2f2; --muted: #9a9aa0; --line: #3a3a3d;
      --key: #2a2a2d; --faint: #5c5c61; --accent: #6ea0ff; --accent-soft: #23314d;
      --mod: #e8a65f; --sys: #b48cff; --sys-soft: #2e2540; --held: #6ea0ff;
    }}
  }}
  :root[data-theme="dark"] {{
    --bg: #161617; --panel: #1f1f21; --ink: #f2f2f2; --muted: #9a9aa0; --line: #3a3a3d;
    --key: #2a2a2d; --faint: #5c5c61; --accent: #6ea0ff; --accent-soft: #23314d;
    --mod: #e8a65f; --sys: #b48cff; --sys-soft: #2e2540; --held: #6ea0ff;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink);
         font: 14px/1.4 -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, sans-serif; }}
  header {{ display: flex; flex-wrap: wrap; gap: 4px 18px; align-items: baseline;
           padding: 12px 16px 4px; }}
  header h1 {{ margin: 0; font-size: 17px; letter-spacing: .02em; }}
  header p {{ margin: 0; color: var(--muted); }}
  main {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 520px), 1fr));
         gap: 12px; padding: 8px 16px; }}
  .panel {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
           padding: 10px 12px 4px; min-width: 0; }}
  .panel h2 {{ margin: 0 0 4px; font-size: 13px; display: flex; flex-wrap: wrap; gap: 2px 10px;
              align-items: baseline; }}
  .lname {{ font-size: 15px; letter-spacing: .04em; }}
  .how {{ color: var(--muted); font-weight: 400; }}
  svg {{ width: 100%; height: auto; display: block; }}
  .key rect {{ fill: var(--key); stroke: var(--line); stroke-width: 2; }}
  .key text {{ text-anchor: middle; dominant-baseline: middle; fill: var(--ink);
              font-family: -apple-system, "SF Pro Text", system-ui, sans-serif; }}
  .key .hold {{ fill: var(--muted); font-weight: 600; }}
  .k-mod .hold {{ fill: var(--mod); }}
  .k-layer rect {{ fill: var(--accent-soft); stroke: var(--accent); }}
  .k-layer .hold {{ fill: var(--accent); }}
  .k-system rect {{ fill: var(--sys-soft); stroke: var(--sys); }}
  .k-trans text {{ fill: var(--faint); }}
  .k-none rect {{ fill: none; stroke-dasharray: 6 5; }}
  .held rect {{ fill: var(--accent); stroke: var(--accent); }}
  .held text, .held .hold {{ fill: var(--panel); }}
  footer {{ display: flex; flex-wrap: wrap; gap: 6px 24px; padding: 4px 16px 14px; color: var(--muted); }}
  footer ul {{ margin: 0; padding: 0; list-style: none; display: flex; gap: 14px; flex-wrap: wrap; }}
  kbd {{ font: inherit; background: var(--panel); border: 1px solid var(--line); border-radius: 5px;
        padding: 0 5px; color: var(--ink); }}
  .sw {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 4px;
        vertical-align: -1px; border: 1.5px solid; }}
</style>
</head>
<body>
<header>
  <h1>TOTEM keymap</h1>
  <p>Hold a home-row key with the <b>other</b> hand's key for ⌘ ⌥ ⌃ ⇧ — e.g. hold <kbd>;</kbd> + tap <kbd>C</kbd> = ⌘C. <kbd>Esc</kbd> closes this window.</p>
</header>
<main>{"".join(panels)}
</main>
<footer>
  <span><b>Combos</b> (press together):</span><ul>{combo_items or "<li>none</li>"}</ul>
  <span><span class="sw" style="border-color:var(--accent);background:var(--accent)"></span>key you're holding</span>
  <span><span class="sw" style="border-color:var(--accent);background:var(--accent-soft)"></span>layer key (small text = when held)</span>
  <span><span class="sw" style="border-color:var(--faint)"></span>faded = same as base layer</span>
  <span><span class="sw" style="border-color:var(--line);border-style:dashed"></span>does nothing</span>
</footer>
<script>
  addEventListener("keydown", e => {{ if (e.key === "Escape") window.close(); }});
</script>
</body>
</html>
'''


def main():
    defines, layers, combos, keys = parse()
    names, model, reach, alt = build(defines, layers, combos, keys)
    OUT.write_text(render(names, model, reach, alt, combos, keys))
    print(OUT)


if __name__ == "__main__":
    main()
