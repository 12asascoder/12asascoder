#!/usr/bin/env python3
"""Draws the README figures from data.json. Run: python3 scripts/build.py"""
import json
import math
from pathlib import Path
from xml.dom import minidom

import lettering

ROOT = Path(__file__).resolve().parent.parent
THEMES = {
    "light": dict(paper="#f2ecdd", ink="#1d1b17", faint="#d9d0ba", live="#e2441f"),
    "dark": dict(paper="#103462", ink="#e3eefc", faint="#244a7b", live="#ff6b3d"),
}
C, S = math.cos(math.pi / 6), 0.5  # isometric projection


def iso(u, v, z=0):
    return ((u - v) * C, (u + v) * S - z)


def poly(points, close=True):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + ("Z" if close else "")


def line(d, delay=None, dur=0.7, w=2.2, cls="", fill="none", extra=""):
    """A stroked path; with a delay it draws itself."""
    anim = ""
    if delay is not None:
        cls = f"draw {cls}"
        anim = f' pathLength="1" style="animation-delay:{delay:.2f}s;animation-duration:{dur}s"'
    return f'<path class="{cls.strip()}" d="{d}" stroke-width="{w}" fill="{fill}"{anim}{extra}/>'


def text(s, x, y, size, delay=None, w=None, cls="", anchor="start"):
    x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * lettering.width(s, size)
    return line(lettering.path(s, x, y, size), delay, 0.6, w or max(1.6, size / 11), cls)


def circle(u, v, r, z=0, n=40):
    return [iso(u + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]


def rect(u, v, w, h, z=0):
    return [iso(u, v, z), iso(u + w, v, z), iso(u + w, v + h, z), iso(u, v + h, z)]


def gear(teeth, module, phase=0.0):
    r, pts = teeth * module / 2, []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a = phase + i * step
        for off, rad in ((-0.32, r - module), (-0.17, r + module * 0.8), (0.17, r + module * 0.8), (0.32, r - module)):
            pts.append((rad * math.cos(a + off * step), rad * math.sin(a + off * step)))
    return poly(pts)


def slab(half, thick, delay):
    top = rect(-half, -half, 2 * half, 2 * half)
    b, r, f, l = top
    down = lambda p: (p[0], p[1] + thick)
    return (
        line(poly([l, f, down(f), down(l)]), delay, fill="var(--paper)")
        + line(poly([f, r, down(r), down(f)]), delay, fill="var(--paper)")
        + line(poly(top), delay, fill="var(--paper)")
    )


# --- what sits on each layer ------------------------------------------------
def f_interface(t):
    out = line(poly(rect(-70, -70, 140, 140)), t) + line(poly([iso(-70, -45), iso(70, -45)], False), t + 0.2)
    for i in range(3):
        out += line(poly(circle(-56 + i * 15, -58, 4, n=12)), t + 0.3, w=1.6)
    out += line(poly(rect(-55, -30, 45, 80)), t + 0.3, w=1.6)
    for i in range(3):
        out += line(poly([iso(5, -22 + i * 18), iso(55 - i * 12, -22 + i * 18)], False), t + 0.4, w=1.6)
    return out + f'<g class="press">{line(poly(rect(5, 30, 45, 20)), t + 0.5, w=2.6, cls="live")}</g>'


def f_logic(t):
    m = f"matrix({C:.4f} {S} {-C:.4f} {S} 0 0)"
    big, small = gear(16, 7), gear(10, 7, math.pi + math.pi / 10)
    hub = lambda r: f'<circle r="{r}" stroke-width="2" fill="none"/>'
    return (
        f'<g transform="{m}">'
        f'<g transform="translate(-35 0)"><g class="spin" style="animation-duration:24s">{line(big, t, cls="live")}{line("M-34 0H34M0-34V34", t, w=1.4, cls="live")}{hub(12)}</g></g>'
        f'<g transform="translate(56 0)"><g class="spin rev" style="animation-duration:15s">{line(small, t + 0.2)}{line("M-20 0H20M0-20V20", t + 0.2, w=1.4)}{hub(8)}</g></g>'
        "</g>"
    )


def f_data(t):
    out = ""
    for u, v in ((-46, 12), (12, -46), (36, 36)):
        for k in range(3):
            z = k * 11
            top, bot = circle(u, v, 30, z + 10), circle(u, v, 30, z)
            xs = [p[0] for p in top]
            li, ri = xs.index(min(xs)), xs.index(max(xs))
            n, i, front = len(top), ri, []
            while i != li:  # front half of the lower rim
                front.append(bot[i])
                i = (i + 1) % n
            front.append(bot[li])
            out += line(poly([top[li]] + front[::-1] + [top[ri]], False), t + k * 0.15, w=1.8, fill="var(--paper)")
            out += line(poly(top), t + k * 0.15, w=1.8, fill="var(--paper)")
    return out


def f_ai(t):
    cols = [[(-65, v) for v in (-45, 0, 45)], [(0, v) for v in (-66, -22, 22, 66)], [(65, v) for v in (-28, 28)]]
    edges = "".join(poly([iso(*a), iso(*b)], False) for x, y in zip(cols, cols[1:]) for a in x for b in y)
    out = line(edges, t, w=0.9)
    for i, route in enumerate((((-65, -45), (0, 22), (65, -28)), ((-65, 45), (0, -22), (65, 28)))):
        out += f'<path class="live pulse" style="animation-delay:{4 + i * 1.3}s" pathLength="1" d="{poly([iso(*p) for p in route], False)}" stroke-width="4" fill="none"/>'
    for col in cols:
        for u, v in col:
            out += line(poly(circle(u, v, 9, n=20)), t + 0.3, w=2, fill="var(--paper)")
    return out


def f_security(t):
    out = line(poly(rect(-84, -84, 168, 168)), t, w=1.4)
    for u in (-68, 68):
        for v in (-68, 68):
            out += line(poly(circle(u, v, 8, n=16)), t + 0.2, w=1.8)
    out += line(poly(circle(0, 0, 58)), t + 0.2) + line(poly(circle(0, 0, 44)), t + 0.3, w=1.4)
    ticks = "".join(
        poly([iso(48 * math.cos(a), 48 * math.sin(a)), iso(56 * math.cos(a), 56 * math.sin(a))], False)
        for a in (i * math.pi / 12 for i in range(24))
    )
    out += line(ticks, t + 0.4, w=1.4)
    m = f"matrix({C:.4f} {S} {-C:.4f} {S} 0 0)"
    return out + f'<g transform="{m}"><g class="dial">{line("M0 0L38 0", t + 0.5, w=3.5, cls="live")}<circle r="9" stroke-width="2.5" fill="var(--paper)"/></g></g>'


FEATURES = [f_interface, f_logic, f_data, f_ai, f_security]


def fig1(data, theme):
    w, h = 880, 1310
    cx, top, gap, half, thick = 285, 240, 190, 100, 16
    n = len(data["layers"])
    assert n == len(FEATURES), "one drawing per layer"
    css = f"""
    svg{{--paper:{theme['paper']};--ink:{theme['ink']};--live:{theme['live']}}}
    path,circle{{stroke:var(--ink);stroke-linecap:round;stroke-linejoin:round}}
    .live{{stroke:var(--live)}}
    .grid{{stroke:{theme['faint']}}}
    .draw{{stroke-dasharray:1 1.02;animation:draw .7s ease-in-out both}}
    @keyframes draw{{from{{stroke-dashoffset:1.01;fill-opacity:0;stroke-opacity:0}}1%{{stroke-opacity:1}}to{{stroke-dashoffset:0;fill-opacity:1}}}}
    .layer{{animation:apart 1.1s cubic-bezier(.7,0,.2,1) 1.5s both}}
    @keyframes apart{{from{{transform:translateY(var(--c))}}to{{transform:translateY(0)}}}}
    .spin{{animation:spin linear 4s infinite}}.rev{{animation-direction:reverse}}
    @keyframes spin{{to{{transform:rotate(360deg)}}}}
    .dial{{animation:dial 12s cubic-bezier(.8,0,.2,1) 4s infinite}}
    @keyframes dial{{0%,10%{{transform:rotate(0)}}25%,40%{{transform:rotate(135deg)}}55%,70%{{transform:rotate(45deg)}}85%,100%{{transform:rotate(360deg)}}}}
    .pulse{{stroke-dasharray:.12 2;stroke-dashoffset:.12;animation:pulse 4s linear infinite}}
    @keyframes pulse{{to{{stroke-dashoffset:-1.9}}}}
    .press{{animation:press 6s steps(1) 4s infinite}}
    @keyframes press{{0%{{transform:translateY(3px)}}6%,100%{{transform:translateY(0)}}}}
    .stamp{{transform-box:fill-box;transform-origin:center;animation:stamp .35s cubic-bezier(.6,0,1,1) 3.4s both}}
    @keyframes stamp{{from{{opacity:0;transform:scale(1.5)}}30%{{opacity:1}}to{{opacity:1;transform:scale(1)}}}}
    .travel{{animation:travel 9s ease-in-out 4s infinite alternate both}}
    @keyframes travel{{to{{transform:translateY({gap * (n - 1)}px)}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.pulse{{display:none}}}}
    """
    body = [f'<rect width="{w}" height="{h}" fill="var(--paper)"/>']
    grid = "".join(f"M{x} 20V{h - 20}" for x in range(60, w - 20, 40)) + "".join(f"M20 {y}H{w - 20}" for y in range(60, h - 20, 40))
    body.append(line(grid, w=1, cls="grid"))
    body.append(line(f"M20 20H{w - 20}V{h - 20}H20Z", 0, 1.2, 3))

    body.append(text("FIG. 1", 52, 52, 40, 0.1, 4))
    body.append(text("THE LIVING PATENT", w - 52, 52, 26, 0.3, anchor="end"))
    body.append(text("SHEET 1", w - 52, 92, 26, 0.5, anchor="end"))

    half_w, bottom = 2 * half * C, top + gap * (n - 1)
    guides = "".join(f"M{cx + dx:.1f} {top + dy}V{bottom + dy}" for dx, dy in ((-half_w, 0), (half_w, 0), (0, half)))
    body.append(f'<g style="animation:draw .8s 2.3s both">{line(guides, w=1.2, extra=" stroke-dasharray=\"14 5 3 5\"")}</g>')

    for i in range(n - 1, -1, -1):  # bottom first so upper plates cover lower ones
        y = top + i * gap
        collapse = (2 - i) * (gap - thick - 12)
        body.append(
            f'<g transform="translate({cx} {y})"><g class="layer" style="--c:{collapse}px">'
            + slab(half, thick, 0.1 + i * 0.12)
            + FEATURES[i](0.7 + i * 0.1)
            + "</g></g>"
        )

    lx = 590
    for i, name in enumerate(data["layers"]):
        y, t, ref = top + i * gap, 2.5 + i * 0.14, str((i + 1) * 10)
        ax = cx + half_w - 26
        body.append(line(f"M{ax:.0f} {y}C{ax + 70:.0f} {y} {lx - 100} {y - 26} {lx - 14} {y - 26}", t, 0.4, 1.6))
        body.append(f'<circle cx="{ax:.0f}" cy="{y}" r="4" style="fill:var(--ink);animation:draw .2s {t}s both"/>')
        body.append(text(name, lx, y - 42, 32, t + 0.25, 3.2))
        body.append(line(f"M{lx} {y}H{lx + lettering.width(name, 32):.0f}", t + 0.5, 0.3, 1.4))
        body.append(text(ref, lx, y + 12, 26, t + 0.4))

    body.append(f'<g style="animation:draw .3s 3.4s both"><g class="travel"><circle cx="{cx - half_w:.1f}" cy="{top}" r="8" style="fill:var(--live);stroke:none"/></g></g>')

    # title block
    by = h - 176
    body.append(line(f"M40 {by}H{w - 40}V{h - 40}H40ZM620 {by}V{h - 40}", 1.8, 1.2, 2.5, fill="var(--paper)"))
    body.append(text("INVENTOR", 62, by + 18, 26, 2.6))
    body.append(f'<g class="stamp">{text(data["name"], 62, by + 66, 46, w=5.5)}</g>')
    body.append(text("PLACE", 642, by + 18, 26, 2.8))
    body.append(f'<g class="stamp" style="animation-delay:3.65s">{text(data["city"], 642, by + 72, 34, w=3.6)}</g>')

    label = f"FIG. 1: isometric exploded view of a machine with five layers: {', '.join(data['layers'])}. Title block: {data['name']}, {data['city']}."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
        f"<title>{label}</title><style>{css}</style>{''.join(body)}</svg>"
    )


def build():
    data = json.loads((ROOT / "data.json").read_text())
    out = ROOT / "assets" / "fig"
    out.mkdir(parents=True, exist_ok=True)
    for theme, colours in THEMES.items():
        svg = fig1(data, colours)
        minidom.parseString(svg)  # must be well-formed XML or <img> shows nothing
        size = len(svg.encode())
        assert size < 300_000, f"fig1-{theme}: {size} bytes is over the 300 KB limit"
        (out / f"fig1-{theme}.svg").write_text(svg)
        print(f"fig1-{theme}.svg {size / 1024:.0f} KB")


if __name__ == "__main__":
    build()
