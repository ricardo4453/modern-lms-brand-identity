"""Build the complete logo kit from code.

Usage:  py tools/build_brand.py [BrandName]
Output: final/<BrandName>-Brand-Kit/
Needs:  fonttools, pillow, Inkscape 1.4 (CLI), Google Chrome (headless).
"""
import math, os, shutil, subprocess, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
INKSCAPE = r"C:\Program Files\Inkscape\bin\inkscape.com"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

NAME = sys.argv[1] if len(sys.argv) > 1 else "Nodiq"
KIT = os.path.join(ROOT, "final", f"{NAME}-Brand-Kit")

# ---------------------------------------------------------------- palette
PALETTE = [
    # role, name, hex, usage
    ("primary", "Path Indigo", "#1E3A8A", "Symbol, headings, primary buttons"),
    ("accent", "Spark Teal", "#14B8A6", "Goal node, highlights, progress"),
    ("accent_dark", "Glow Teal", "#2DD4BF", "Accent on dark backgrounds"),
    ("ink", "Night Ink", "#0F172A", "Wordmark, body text, dark surfaces"),
    ("light", "Mist", "#E0E7FF", "Symbol on dark, soft backgrounds"),
    ("paper", "Paper", "#F8FAFC", "Page background"),
]
C = {r: h for r, _, h, _ in PALETTE}

SCHEMES = {
    "color": {"p": C["primary"], "a": C["accent"], "t": C["ink"]},
    "reversed": {"p": C["light"], "a": C["accent_dark"], "t": "#FFFFFF"},
    "black": {"p": "#000000", "a": "#000000", "t": "#000000"},
    "white": {"p": "#FFFFFF", "a": "#FFFFFF", "t": "#FFFFFF"},
}


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- symbol geometry
def circle_d(cx, cy, r):
    return (f"M{f(cx + r)} {f(cy)}A{f(r)} {f(r)} 0 1 0 {f(cx - r)} {f(cy)}"
            f"A{f(r)} {f(r)} 0 1 0 {f(cx + r)} {f(cy)}Z")


def ring_d(cx, cy, R, r):
    inner = (f"M{f(cx + r)} {f(cy)}A{f(r)} {f(r)} 0 1 1 {f(cx - r)} {f(cy)}"
             f"A{f(r)} {f(r)} 0 1 1 {f(cx + r)} {f(cy)}Z")
    return circle_d(cx, cy, R) + inner


def bar_d(p, q, w, trim_p, trim_q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy * w / 2, ux * w / 2
    a = (p[0] + ux * trim_p, p[1] + uy * trim_p)
    b = (q[0] - ux * trim_q, q[1] - uy * trim_q)
    pts = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


NODES = [(10, 48.5), (25, 31.5), (39, 39.5)]   # lesson nodes
GOAL = (52, 13.5)                              # goal node


def symbol_parts(small=False):
    """Pathway: three lesson nodes (rings) climbing to a solid goal node.
    small=True gives the solid-node version for favicons (< 32 px)."""
    w = 5.0 if small else 4.0
    goal_r = 9.0 if small else 8.5
    parts, pts = [], NODES + [GOAL]
    for i in range(3):
        p, q = pts[i], pts[i + 1]
        tq = goal_r - 2.5 if i == 2 else (0 if small else 4.25)
        parts.append(("p", bar_d(p, q, w, 0 if small else 4.25, tq), "nonzero"))
    for (x, y) in NODES:
        if small:
            parts.append(("p", circle_d(x, y, 6.0), "nonzero"))
        else:
            parts.append(("p", ring_d(x, y, 6.25, 2.25), "evenodd"))
    parts.append(("a", circle_d(*GOAL, goal_r), "nonzero"))
    rr = 6.0 if small else 6.25
    box = (NODES[0][0] - rr, GOAL[1] - goal_r, GOAL[0] + goal_r, NODES[0][1] + rr)
    return parts, box


# ---------------------------------------------------------------- wordmark from font outlines
FONT = TTFont(os.path.join(FONTS, "PlusJakartaSans-ExtraBold.ttf"))
GS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()
HMTX = FONT["hmtx"]


def glyph_bounds(gname):
    bp = BoundsPen(GS)
    GS[gname].draw(bp)
    return bp.bounds


def wordmark_parts(text, ascent_px, x0, baseline, tracking=-18):
    """Outlined wordmark. Lowercase; the first 'i' gets a goal-node dot in accent colour."""
    asc_units = glyph_bounds(CMAP[ord("d")])[3]
    s = ascent_px / asc_units
    parts, x, dot_done = [], 0.0, False
    minx, miny, maxx, maxy = 1e9, 1e9, -1e9, -1e9
    for ch in text.lower():
        use_dot = ch == "i" and not dot_done
        gname = CMAP[0x131] if use_dot else CMAP[ord(ch)]
        pen = SVGPathPen(GS)
        GS[gname].draw(TransformPen(pen, (s, 0, 0, -s, x0 + x * s, baseline)))
        d = pen.getCommands()
        if d:
            parts.append(("t", d, "nonzero"))
        b = glyph_bounds(gname)
        if b:
            minx = min(minx, x0 + (x + b[0]) * s); maxx = max(maxx, x0 + (x + b[2]) * s)
            miny = min(miny, baseline - b[3] * s); maxy = max(maxy, baseline - b[1] * s)
        if use_dot:
            ib = glyph_bounds(CMAP[ord("i")])
            stem = b[2] - b[0]
            cx = x0 + (x + (b[0] + b[2]) / 2) * s
            r = stem * 0.66 * s
            cy = baseline - (ib[3] - stem * 0.5) * s
            parts.append(("a", circle_d(cx, cy, r), "nonzero"))
            miny = min(miny, cy - r)
            dot_done = True
        x += HMTX[gname][0] + tracking
    return parts, (minx, miny, maxx, maxy)


# ---------------------------------------------------------------- lockups
def lockup(kind):
    sym, sb = symbol_parts()
    H = sb[3] - sb[1]
    if kind == "symbol":
        return sym, sb
    if kind == "symbol-small":
        return symbol_parts(small=True)
    if kind == "horizontal":
        asc = H * 0.74
        base = (sb[1] + sb[3]) / 2 + asc * 0.42
        wm, wb = wordmark_parts(NAME, asc, sb[2] + H * 0.27, base)
    elif kind == "stacked":
        asc = H * 0.66
        cx = (sb[0] + sb[2]) / 2
        base = sb[3] + H * 0.30 + asc
        wm, wb = wordmark_parts(NAME, asc, 0, base)
        shift = cx - (wb[0] + wb[2]) / 2
        wm, wb = wordmark_parts(NAME, asc, shift, base)
    elif kind == "wordmark":
        wm, wb = wordmark_parts(NAME, 40, 0, 40)
        return wm, wb
    box = (min(sb[0], wb[0]), min(sb[1], wb[1]), max(sb[2], wb[2]), max(sb[3], wb[3]))
    return sym + wm, box


def to_svg(parts, box, scheme, pad=0.0, px_h=None):
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    w, h = x1 - x0, y1 - y0
    col = SCHEMES[scheme]
    size = ""
    if px_h:
        size = f' width="{f(px_h * w / h)}" height="{f(px_h)}"'
    body = "".join(f'<path d="{d}" fill="{col[role]}" fill-rule="{rule}"/>' for role, d, rule in parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{f(x0)} {f(y0)} {f(w)} {f(h)}"{size}>'
            f'<title>{NAME} logo</title>{body}</svg>')


def app_icon_svg(parts, box, size=1024):
    """Rounded-square app icon: indigo gradient tile, white path, teal goal."""
    s_w, s_h = box[2] - box[0], box[3] - box[1]
    k = size * 0.56 / max(s_w, s_h)
    tx = size / 2 - (box[0] + s_w / 2) * k
    ty = size / 2 - (box[1] + s_h / 2) * k
    col = {"p": "#FFFFFF", "a": C["accent_dark"]}
    body = "".join(f'<path d="{d}" fill="{col[role]}" fill-rule="{rule}"/>' for role, d, rule in parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#2546A8"/><stop offset="1" stop-color="{C["ink"]}"/></linearGradient></defs>'
            f'<rect width="{size}" height="{size}" rx="{size * 0.225}" fill="url(#g)"/>'
            f'<g transform="translate({f(tx)} {f(ty)}) scale({f(k)})">{body}</g></svg>')


# ---------------------------------------------------------------- export helpers
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"FAILED: {' '.join(cmd)}\n{r.stderr[-800:]}")


def ink(svg, out, extra=()):
    run([INKSCAPE, svg, f"--export-filename={out}", *extra])


def jpg_from_png(png, jpg, bg):
    im = Image.open(png).convert("RGBA")
    pad = int(max(im.size) * 0.08)
    canvas = Image.new("RGB", (im.width + pad * 2, im.height + pad * 2), bg)
    canvas.paste(im, (pad, pad), im)
    canvas.save(jpg, quality=95)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def build_logo_files():
    groups = [("01_Primary-Horizontal", "horizontal", 2400),
              ("02_Stacked", "stacked", 1600),
              ("03_Symbol", "symbol", 1024)]
    for folder, kind, png_w in groups:
        parts, box = lockup(kind)
        for scheme in SCHEMES:
            base = os.path.join(KIT, folder, scheme, f"{NAME}-{kind}-{scheme}")
            svg = base + ".svg"
            write(svg, to_svg(parts, box, scheme))
            ink(svg, base + ".pdf")
            ink(svg, base + ".eps", ["--export-ps-level=3"])
            ink(svg, base + ".png", [f"--export-width={png_w}", "--export-background-opacity=0"])
            bg = "#FFFFFF" if scheme in ("color", "black") else C["ink"]
            jpg_from_png(base + ".png", base + ".jpg", bg)
        print("  ok", folder)

    # small-size symbol
    parts, box = lockup("symbol-small")
    d = os.path.join(KIT, "03_Symbol", "small-size")
    for scheme in ("color", "reversed"):
        svg = os.path.join(d, f"{NAME}-symbol-small-{scheme}.svg")
        write(svg, to_svg(parts, box, scheme))

    # app icon
    d = os.path.join(KIT, "04_App-Icon")
    big_parts, big_box = lockup("symbol")
    svg = os.path.join(d, f"{NAME}-app-icon.svg")
    write(svg, app_icon_svg(big_parts, big_box))
    for sz in (1024, 512, 192, 180):
        ink(svg, os.path.join(d, f"{NAME}-app-icon-{sz}.png"), [f"--export-width={sz}"])
    ink(svg, os.path.join(d, f"{NAME}-app-icon.pdf"))
    ink(svg, os.path.join(d, f"{NAME}-app-icon.eps"), ["--export-ps-level=3"])

    # favicon: solid-node symbol on the indigo tile
    d = os.path.join(KIT, "05_Favicon")
    sm_parts, sm_box = lockup("symbol-small")
    fsvg = os.path.join(d, "favicon.svg")
    write(fsvg, app_icon_svg(sm_parts, sm_box, size=64))
    pngs = []
    for sz in (16, 32, 48, 64, 256):
        p = os.path.join(d, f"favicon-{sz}.png")
        ink(fsvg, p, [f"--export-width={sz}"])
        pngs.append(p)
    Image.open(pngs[-1]).save(os.path.join(d, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print("  ok icons")


# ---------------------------------------------------------------- colours, fonts, readme
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_cmyk(rgb):
    r, g, b = (v / 255 for v in rgb)
    k = 1 - max(r, g, b)
    if k >= 1:
        return (0, 0, 0, 100)
    return tuple(round(100 * v) for v in ((1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k))


def build_text_files():
    lines = [f"{NAME} — Colour palette", "=" * 40, ""]
    for role, nm, hx, use in PALETTE:
        rgb, cmyk = hex_rgb(hx), rgb_cmyk(hex_rgb(hx))
        lines += [f"{nm} ({role})", f"  HEX  {hx}", f"  RGB  {rgb[0]}, {rgb[1]}, {rgb[2]}",
                  f"  CMYK {cmyk[0]}, {cmyk[1]}, {cmyk[2]}, {cmyk[3]}  (approx. - confirm with printer)",
                  f"  Use  {use}", ""]
    write(os.path.join(KIT, "07_Colors-Fonts", "color-palette.txt"), "\n".join(lines))
    write(os.path.join(KIT, "07_Colors-Fonts", "typography.txt"), f"""{NAME} — Typography
========================================

Logo wordmark
  Plus Jakarta Sans ExtraBold (800), custom tracking, lowercase.
  The dot of the "i" is replaced by the teal goal node from the symbol.
  The wordmark is converted to outlines in every logo file: no font needed to use the logo.

Brand typeface (website, app, documents)
  Headings : Plus Jakarta Sans Bold / ExtraBold
  Body     : Plus Jakarta Sans Medium / Regular
  Fallback : Inter, Segoe UI, Arial, sans-serif

License: SIL Open Font License 1.1 — free for commercial use.
Download: https://fonts.google.com/specimen/Plus+Jakarta+Sans
Font files are included in this folder.
""")
    fd = os.path.join(KIT, "07_Colors-Fonts", "fonts")
    os.makedirs(fd, exist_ok=True)
    for fn in os.listdir(FONTS):
        shutil.copy(os.path.join(FONTS, fn), fd)
    write(os.path.join(KIT, "README.txt"), f"""{NAME} Brand Kit
========================================

01_Primary-Horizontal   main logo (symbol + name side by side)
02_Stacked              symbol above name, for square spaces
03_Symbol               symbol only (+ small-size version for < 32 px)
04_App-Icon             iOS / Android / PWA icon
05_Favicon              favicon.ico + PNG sizes + SVG
06_Brand-Guidelines     {NAME}-Brand-Guidelines.pdf
07_Colors-Fonts         palette (HEX / RGB / CMYK), typography, font files

Each logo folder has 4 colour versions:
  color      full colour, for light backgrounds
  reversed   for dark backgrounds
  black      one colour, black
  white      one colour, white

Each version comes as:
  .svg  web / scalable vector          .eps  editable vector source (opens in Illustrator)
  .pdf  print / vector                 .png  transparent background
  .jpg  solid background
""")


# ---------------------------------------------------------------- guidelines + presentation
def rel(path):
    return "file:///" + path.replace("\\", "/").replace(" ", "%20")


def build_guidelines():
    gd = os.path.join(KIT, "06_Brand-Guidelines")
    os.makedirs(gd, exist_ok=True)
    L = lambda folder, kind, scheme: rel(os.path.join(KIT, folder, scheme, f"{NAME}-{kind}-{scheme}.svg"))
    H = {s: L("01_Primary-Horizontal", "horizontal", s) for s in SCHEMES}
    S = {s: L("02_Stacked", "stacked", s) for s in SCHEMES}
    Y = {s: L("03_Symbol", "symbol", s) for s in SCHEMES}
    small = rel(os.path.join(KIT, "03_Symbol", "small-size", f"{NAME}-symbol-small-color.svg"))
    icon = rel(os.path.join(KIT, "04_App-Icon", f"{NAME}-app-icon.svg"))
    fav = rel(os.path.join(KIT, "05_Favicon", "favicon.svg"))
    fdir = rel(FONTS)
    sym_parts, sb = symbol_parts()

    # construction drawing
    cons = []
    for (x, y) in NODES:
        cons.append(f'<circle cx="{x}" cy="{y}" r="6.25" fill="none" stroke="#F43F5E" stroke-width=".25" stroke-dasharray="1 1"/>')
    cons.append(f'<circle cx="{GOAL[0]}" cy="{GOAL[1]}" r="8.5" fill="none" stroke="#F43F5E" stroke-width=".25" stroke-dasharray="1 1"/>')
    pts = NODES + [GOAL]
    cons.append('<polyline points="' + " ".join(f"{x},{y}" for x, y in pts) +
                '" fill="none" stroke="#F43F5E" stroke-width=".25"/>')
    grid = "".join(f'<line x1="{i}" y1="0" x2="{i}" y2="64" stroke="#CBD5E1" stroke-width=".12"/>'
                   f'<line x1="0" y1="{i}" x2="64" y2="{i}" stroke="#CBD5E1" stroke-width=".12"/>' for i in range(0, 65, 4))
    body = "".join(f'<path d="{d}" fill="{SCHEMES["color"][r]}" fill-rule="{fr}" opacity=".9"/>' for r, d, fr in sym_parts)
    construction = (f'<svg viewBox="0 0 64 64" width="520" height="520">{grid}{body}{"".join(cons)}</svg>')

    sw = ""
    for role, nm, hx, use in PALETTE:
        rgb, cmyk = hex_rgb(hx), rgb_cmyk(hex_rgb(hx))
        dark = sum(rgb) < 400
        sw += (f'<div class="sw"><div class="chip" style="background:{hx};color:{"#fff" if dark else "#0F172A"}">'
               f'<b>{nm}</b></div><div class="meta"><b>{hx}</b><br>RGB {rgb[0]} {rgb[1]} {rgb[2]}<br>'
               f'CMYK {" ".join(map(str, cmyk))}<br><span>{use}</span></div></div>')

    dont = [
        ("Don't stretch or squash", "transform:scaleX(1.45)"),
        ("Don't rotate", "transform:rotate(-14deg)"),
        ("Don't recolour", "filter:hue-rotate(140deg)"),
        ("Don't add effects", "filter:drop-shadow(6px 6px 3px rgba(0,0,0,.55)) blur(.6px)"),
    ]
    donts = "".join(f'<div class="dont"><div class="dbox"><img src="{H["color"]}" style="height:52px;{st}"></div>'
                    f'<p>✕ {t}</p></div>' for t, st in dont)
    donts += (f'<div class="dont"><div class="dbox" style="background:linear-gradient(120deg,#F59E0B,#EF4444)">'
              f'<img src="{H["color"]}" style="height:52px"></div><p>✕ Don\'t place on busy or low-contrast colour</p></div>'
              f'<div class="dont"><div class="dbox"><img src="{Y["color"]}" style="height:56px;margin-right:4px">'
              f'<span style="font:700 34px Georgia;color:#0F172A">{NAME}</span></div><p>✕ Don\'t retype the name in another font</p></div>')

    pages = f"""
<section class="cover"><img src="{H['reversed']}" style="height:120px"><div class="ct">Brand Guidelines · v1.0</div></section>

<section><div class="k">01 · Concept</div><h2>Every lesson is a step on the path</h2>
<div class="two"><div><p>The symbol is a <b>learning path</b>: three lesson nodes connected by a rising line that ends at a solid
<b style="color:{C['accent']}">goal node</b>. The open rings are lessons still in progress. The filled teal node is mastery.</p>
<p>The small dip between the second and third node is deliberate. Real learning is not a straight line: you practise, struggle, then rise
higher. The mark shows that honestly, so it reads as a learning journey rather than a generic growth arrow.</p>
<p>The same teal node replaces the dot of the <b>i</b> in the wordmark, which ties the symbol and the name together.</p>
<div class="tags"><span>Progress</span><span>Connection</span><span>Learning path</span><span>Technology</span></div></div>
<div class="center"><img src="{Y['color']}" style="height:360px"></div></div></section>

<section><div class="k">02 · Logo versions</div><h2>One system, every space</h2>
<div class="grid3">
<div class="cell"><img src="{H['color']}" style="height:84px"><p>Primary · horizontal</p></div>
<div class="cell"><img src="{S['color']}" style="height:190px"><p>Stacked</p></div>
<div class="cell"><img src="{Y['color']}" style="height:150px"><p>Symbol</p></div>
<div class="cell dk"><img src="{H['reversed']}" style="height:84px"><p>Reversed · dark backgrounds</p></div>
<div class="cell"><img src="{H['black']}" style="height:84px"><p>Monochrome black</p></div>
<div class="cell dk"><img src="{H['white']}" style="height:84px"><p>Monochrome white</p></div>
</div></section>

<section><div class="k">03 · Construction</div><h2>Built on a 64-unit grid</h2>
<div class="two"><div class="center">{construction}</div><div>
<p>The symbol sits on a 64 × 64 grid. Lines are 4 units thick. Lesson nodes are rings with a 6.25-unit outer radius. The goal node is 8.5 units, one third larger, so it reads first.</p>
<p>Below 32 px, use the <b>small-size symbol</b>. Its rings become solid dots and its lines are thicker, so the shape stays clear in browser tabs.</p>
<div class="center" style="justify-content:flex-start;gap:28px;margin-top:30px"><img src="{small}" style="height:64px"><img src="{small}" style="height:32px"><img src="{small}" style="height:16px"></div>
</div></div></section>

<section><div class="k">04 · Clear space & minimum size</div><h2>Give it room to breathe</h2>
<div class="two"><div class="center"><div class="cs"><img src="{H['color']}" style="height:110px"></div></div>
<div><p><b>Clear space:</b> keep empty space around the logo at least equal to the diameter of the goal node, marked <b>x</b>. No text, edges or other graphics go inside it.</p>
<table><tr><th>Version</th><th>Minimum digital</th><th>Minimum print</th></tr>
<tr><td>Horizontal</td><td>100 px wide</td><td>25 mm wide</td></tr>
<tr><td>Stacked</td><td>64 px wide</td><td>18 mm wide</td></tr>
<tr><td>Symbol</td><td>32 px</td><td>8 mm</td></tr>
<tr><td>Small-size symbol</td><td>16 px</td><td>5 mm</td></tr></table></div></div></section>

<section><div class="k">05 · Colour</div><h2>Palette</h2><div class="sws">{sw}</div>
<p style="margin-top:26px;font-size:17px">Indigo carries trust and focus. Teal carries growth and energy, so use it only for the goal and for highlights. Text in Night Ink on Paper passes WCAG AAA contrast.</p></section>

<section><div class="k">06 · Typography</div><h2>Plus Jakarta Sans</h2>
<div class="two"><div><div style="font:800 110px/1 'PJS';letter-spacing:-3px">Aa</div>
<div style="font:800 36px 'PJS';margin-top:18px">ExtraBold — headings</div>
<div style="font:700 30px 'PJS';margin-top:8px">Bold — subheadings, buttons</div>
<div style="font:500 24px 'PJS';margin-top:8px;color:#475569">Medium — body text and interface</div></div>
<div><p>A modern geometric sans with open, friendly shapes. It is clear on screens, warm enough for education, and precise enough for a technology product.</p>
<p>The logo's wordmark is set in ExtraBold lowercase with tightened spacing, then converted to outlines, so the logo files need no font installed.</p>
<p><b>License:</b> SIL Open Font License, free for commercial use. The files are included in the kit.</p></div></div></section>

<section><div class="k">07 · Backgrounds</div><h2>Light and dark</h2>
<div class="grid3">
<div class="cell" style="background:#FFFFFF"><img src="{H['color']}" style="height:70px"><p>White</p></div>
<div class="cell" style="background:{C['paper']}"><img src="{H['color']}" style="height:70px"><p>Paper</p></div>
<div class="cell" style="background:{C['light']}"><img src="{H['color']}" style="height:70px"><p>Mist</p></div>
<div class="cell" style="background:{C['ink']}"><img src="{H['reversed']}" style="height:70px"><p>Night Ink</p></div>
<div class="cell" style="background:{C['primary']}"><img src="{H['white']}" style="height:70px"><p>Path Indigo · use white</p></div>
<div class="cell" style="background:linear-gradient(135deg,#2546A8,#0F172A)"><img src="{H['reversed']}" style="height:70px"><p>Brand gradient</p></div>
</div></section>

<section><div class="k">08 · Misuse</div><h2>Please don't</h2><div class="grid3">{donts}</div></section>

<section><div class="k">09 · App icon & favicon</div><h2>Small sizes</h2>
<div class="center" style="gap:56px;margin-top:40px;align-items:flex-end">
<img src="{icon}" style="height:260px;border-radius:58px;box-shadow:0 30px 60px rgba(15,23,42,.25)">
<img src="{icon}" style="height:120px;border-radius:27px"><img src="{icon}" style="height:60px;border-radius:13px">
<div class="tab"><img src="{fav}" style="height:16px"> {NAME} · Learn</div></div>
<p style="text-align:center;margin-top:40px">The app icon uses the brand gradient tile. The favicon uses the small-size symbol, so it stays sharp at 16 px.</p></section>
"""
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'PJS';font-weight:500;src:url('{fdir}/PlusJakartaSans-Medium.ttf')}}
@font-face{{font-family:'PJS';font-weight:700;src:url('{fdir}/PlusJakartaSans-Bold.ttf')}}
@font-face{{font-family:'PJS';font-weight:800;src:url('{fdir}/PlusJakartaSans-ExtraBold.ttf')}}
@page{{size:1600px 900px;margin:0}}
*{{box-sizing:border-box;margin:0}}
body{{font-family:'PJS',sans-serif;color:{C['ink']}}}
section{{width:1600px;height:900px;padding:80px 96px;background:{C['paper']};page-break-after:always;position:relative;overflow:hidden}}
section::after{{content:"{NAME} Brand Guidelines";position:absolute;bottom:36px;right:96px;font-size:13px;color:#94A3B8;font-weight:700;letter-spacing:1px}}
.cover{{background:linear-gradient(135deg,#2546A8,{C['ink']} 70%);display:flex;flex-direction:column;justify-content:center;align-items:flex-start;padding-left:140px}}
.cover::after{{color:#64748B}}
.ct{{color:{C['light']};font-size:26px;font-weight:500;margin-top:44px;opacity:.85}}
.k{{font-size:15px;font-weight:800;letter-spacing:3px;color:{C['accent']};text-transform:uppercase}}
h2{{font-size:56px;font-weight:800;letter-spacing:-1.8px;margin:12px 0 44px}}
p{{font-size:20px;line-height:1.6;color:#334155;margin-bottom:18px;font-weight:500}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:72px;align-items:center}}
.center{{display:flex;align-items:center;justify-content:center}}
.tags span{{display:inline-block;margin:6px 8px 0 0;padding:8px 16px;border-radius:99px;background:#fff;border:1px solid #E2E8F0;font-weight:700;color:{C['primary']}}}
.grid3{{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}}
.cell{{background:#fff;border:1px solid #E2E8F0;border-radius:20px;height:265px;display:flex;flex-direction:column;align-items:center;justify-content:center;position:relative}}
.cell p{{position:absolute;bottom:4px;left:22px;font-size:14px;font-weight:700;color:#94A3B8}}
.cell.dk{{background:{C['ink']};border-color:{C['ink']}}}
.cs{{padding:46px;border:2px dashed #F43F5E;border-radius:6px;position:relative;background:#fff}}
.cs::before{{content:"x";position:absolute;left:14px;top:50%;transform:translateY(-50%);color:#F43F5E;font-weight:800;font-size:20px}}
table{{border-collapse:collapse;width:100%;font-size:18px;margin-top:20px}}
th,td{{text-align:left;padding:12px 10px;border-bottom:1px solid #E2E8F0}} th{{color:#64748B;font-size:14px;letter-spacing:1px;text-transform:uppercase}}
.sws{{display:grid;grid-template-columns:repeat(6,1fr);gap:18px}}
.chip{{height:220px;border-radius:18px;padding:18px;display:flex;align-items:flex-end;font-size:18px;border:1px solid rgba(0,0,0,.06)}}
.meta{{font-size:15px;line-height:1.6;margin-top:14px;color:#334155}} .meta span{{color:#94A3B8;font-size:13px}}
.dont .dbox{{background:#fff;border:1px solid #E2E8F0;border-radius:20px;height:240px;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.dont p{{font-size:16px;color:#E11D48;font-weight:700;margin-top:10px}}
.tab{{background:#fff;border:1px solid #E2E8F0;border-radius:12px 12px 0 0;padding:12px 22px;font-size:16px;display:flex;gap:10px;align-items:center;font-weight:500}}
</style></head><body>{pages}</body></html>"""
    hp = os.path.join(gd, "_source.html")
    write(hp, html)
    pdf = os.path.join(gd, f"{NAME}-Brand-Guidelines.pdf")
    run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--no-pdf-header-footer",
         f"--user-data-dir={os.path.join(os.environ['TEMP'], 'brandkit-chrome')}",
         f"--print-to-pdf={pdf}", rel(hp)])
    print("  ok guidelines")
    return hp


def build_presentation():
    pd = os.path.join(KIT, "00_Presentation")
    os.makedirs(pd, exist_ok=True)
    H = lambda s: rel(os.path.join(KIT, "01_Primary-Horizontal", s, f"{NAME}-horizontal-{s}.svg"))
    S = rel(os.path.join(KIT, "02_Stacked", "color", f"{NAME}-stacked-color.svg"))
    icon = rel(os.path.join(KIT, "04_App-Icon", f"{NAME}-app-icon.svg"))
    fav = rel(os.path.join(KIT, "05_Favicon", "favicon.svg"))
    fdir = rel(FONTS)
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:'PJS';font-weight:500;src:url('{fdir}/PlusJakartaSans-Medium.ttf')}}
@font-face{{font-family:'PJS';font-weight:800;src:url('{fdir}/PlusJakartaSans-ExtraBold.ttf')}}
*{{box-sizing:border-box;margin:0}}
body{{width:1600px;height:1000px;font-family:'PJS';background:{C['paper']};padding:28px;display:grid;
grid-template-columns:1.25fr 1fr 1fr;grid-template-rows:1fr 1fr;gap:20px}}
.c{{border-radius:24px;display:flex;align-items:center;justify-content:center;position:relative;overflow:hidden;background:#fff;border:1px solid #E2E8F0}}
.hero{{grid-row:span 2;background:linear-gradient(150deg,#2546A8,{C['ink']} 72%);border:0;flex-direction:column}}
.hero p{{color:{C['light']};opacity:.8;font-size:22px;margin-top:34px;font-weight:500}}
.dk{{background:{C['ink']};border:0}}
.browser{{width:88%;border-radius:14px;border:1px solid #E2E8F0;overflow:hidden;box-shadow:0 18px 40px rgba(15,23,42,.12)}}
.bar{{background:#F1F5F9;padding:10px 14px;display:flex;gap:8px;align-items:center;font-size:13px;font-weight:500}}
.dot{{width:10px;height:10px;border-radius:50%;background:#CBD5E1}}
.tab{{background:#fff;border-radius:8px;padding:6px 12px;display:flex;gap:8px;align-items:center;margin-left:10px}}
.nav{{display:flex;align-items:center;justify-content:space-between;padding:16px 20px}}
.btn{{background:{C['primary']};color:#fff;padding:9px 16px;border-radius:10px;font-weight:800;font-size:13px}}
.hl{{padding:14px 20px 26px;font-weight:800;font-size:26px;letter-spacing:-.6px;line-height:1.15}}
.hl span{{color:{C['accent']}}}
</style></head><body>
<div class="c hero"><img src="{H('reversed')}" style="width:68%"><p>Learn step by step. Reach further.</p></div>
<div class="c"><img src="{S}" style="height:62%"></div>
<div class="c dk"><img src="{icon}" style="height:52%;border-radius:22.5%;box-shadow:0 24px 50px rgba(0,0,0,.45)"></div>
<div class="c" style="grid-column:span 2">
 <div class="browser"><div class="bar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
 <span class="tab"><img src="{fav}" style="height:16px">{NAME} · Learn</span></div>
 <div class="nav"><img src="{H('color')}" style="height:30px"><span class="btn">Start learning</span></div>
 <div class="hl">Your learning path,<br><span>one step at a time.</span></div></div></div>
</body></html>"""
    hp = os.path.join(pd, "_board.html")
    write(hp, html)
    out = os.path.join(pd, f"{NAME}-presentation.png")
    run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
         f"--user-data-dir={os.path.join(os.environ['TEMP'], 'brandkit-chrome')}",
         "--window-size=1600,1000", f"--screenshot={out}", rel(hp)])
    print("  ok presentation")


if __name__ == "__main__":
    if os.path.isdir(KIT):
        shutil.rmtree(KIT)
    print("Building", KIT)
    build_logo_files()
    build_text_files()
    build_guidelines()
    build_presentation()
    print("done")
