"""FIG. 2 onwards. Everything here is driven by data.json."""
import datetime
import math

import lettering
from draw import gear, line, poly, sheet, text

W = 880
STAMP_CSS = ".stamp{transform-box:fill-box;transform-origin:center;animation:stamp .35s cubic-bezier(.6,0,1,1) both}"


def wrap(s, size, width):
    lines = [""]
    for word in s.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and lettering.width(trial, size) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def stamp(word, x, y, live, delay):
    """A status stamp, right edge at x."""
    size = 28
    tw = lettering.width(word, size)
    cls = "live" if live else ""
    box = f"M{x - tw - 36} {y}H{x}V{y + 56}H{x - tw - 36}Z"
    return (
        f'<g transform="rotate(-5 {x - tw / 2 - 18} {y + 28})"><g class="stamp" style="animation-delay:{delay}s">'
        f'{line(box, w=4, cls=cls)}{text(word, x - 18, y + 14, size, w=3.4, cls=cls, anchor="end")}</g></g>'
    )


def abstract(data, theme):
    y, body = 130, [text("ABSTRACT", W - 52, 60, 30, 0.2, anchor="end")]
    body.append(text("What is claimed is:", 70, y, 28, 0.4))
    y += 70
    for n, claim in enumerate(data["abstract"], 1):
        body.append(text(f"{n}.", 70, y, 30, 0.6 * n))
        for i, row in enumerate(wrap(claim, 30, 670)):
            body.append(text(row, 140, y, 30, 0.6 * n + i * 0.35, 3))
            y += 54
        y += 24
    # the claim marker rides down the margin
    body.append('<path class="live ride" d="M48 200v34" stroke-width="7" fill="none"/>')
    css = f".ride{{animation:ride 9s ease-in-out 3s infinite alternate}}@keyframes ride{{to{{transform:translateY({y - 270}px)}}}}"
    label = "FIG. 2, abstract. " + " ".join(data["abstract"])
    return sheet(theme, W, y + 40, "FIG. 2", label, "".join(body), css)


def process(data, theme):
    """A gear train that really meshes: equal 16-tooth wheels, centres one pitch diameter apart."""
    steps, teeth, module = data["process"], 16, 10
    r = teeth * module / 2
    tau = 2 * math.pi / teeth
    centres = [(420 if i % 2 == 0 else 520, 210 + i * math.sqrt((2 * r) ** 2 - 100**2)) for i in range(len(steps))]
    phases = [0.0]
    for (ax, ay), (bx, by) in zip(centres, centres[1:]):
        theta = math.atan2(by - ay, bx - ax)
        a = ((theta - phases[-1]) / tau) % 1
        phases.append(theta + math.pi - tau * ((0.5 - a) % 1))
    jam = steps.index("Chaos")
    body = [text("THE PROCESS", W - 52, 60, 30, 0.2, anchor="end")]
    for i, (name, (x, y)) in enumerate(zip(steps, centres)):
        live = "live" if i == jam else ""
        t = 0.3 + i * 0.25
        wheel = line(gear(teeth, module, phases[i]), t, cls=live, fill="var(--paper)", w=2.6)
        angles = [phases[i] + k * math.pi / 2 for k in range(4)]
        spokes = "".join(poly([(14 * math.cos(a), 14 * math.sin(a)), (52 * math.cos(a), 52 * math.sin(a))], False) for a in angles)
        hub = '<circle r="14" fill="var(--paper)" stroke-width="2.6"/><circle r="58" fill="none" stroke-width="1.4"/>'
        body.append(
            f'<g transform="translate({x} {y:.1f})"><g class="{"ccw" if i % 2 else "cw"}">'
            f"{wheel}{line(spokes, t + 0.3, cls=live)}{hub}</g></g>"
        )
        left = i % 2 == 0
        side = -1 if left else 1
        anchor = "end" if left else "start"
        tx = x + side * (r + 34)
        body.append(text(f"{(i + 1) * 10}", tx, y - 34, 24, t, anchor=anchor))
        body.append(text(name, tx, y, 24, t + 0.2, 3, cls=live, anchor=anchor))
        body.append(line(f"M{x + side * (r + 26)} {y - 6:.1f}H{x + side * 62}", t + 0.3, 0.3, 1.4))
        if i == jam:
            body.append(f'<g class="jam">{text("JAM!", tx, y + 38, 40, w=5, cls="live", anchor=anchor)}</g>')

    def turn(sign):
        frames = [(0, 0), (50, 180), (52, 184), (54, 177), (56, 184), (58, 177), (60, 183), (66, 180), (72, 170), (100, 360)]
        return "".join(f"{k}%{{transform:rotate({sign * v}deg)}}" for k, v in frames)

    css = (
        ".cw{animation:cw 12s linear 2s infinite}.ccw{animation:ccw 12s linear 2s infinite}"
        f"@keyframes cw{{{turn(1)}}}@keyframes ccw{{{turn(-1)}}}"
        ".jam{opacity:0;animation:jam 12s steps(1) 2s infinite}@keyframes jam{0%{opacity:0}50%{opacity:1}72%{opacity:0}}"
    )
    label = "FIG. 3, the process as a gear train: " + ", ".join(steps) + ". The chaos wheel jams, then the train recovers."
    return sheet(theme, W, int(centres[-1][1] + 150), "FIG. 3", label, "".join(body), css)


# --- project plates -----------------------------------------------------------
COLS, ROW, NW, NH = (162, 440, 718), 134, 236, 84


def node(x, y, label, shape, delay):
    l, r, t, b = x - NW / 2, x + NW / 2, y - NH / 2, y + NH / 2
    if shape == "round":
        d = f"M{l + 42} {t}H{r - 42}A42 42 0 0 1 {r - 42} {b}H{l + 42}A42 42 0 0 1 {l + 42} {t}Z"
    elif shape == "gate":
        d = poly([(l, y), (l + 26, t), (r - 26, t), (r, y), (r - 26, b), (l + 26, b)])
    elif shape == "store":
        d = f"M{l} {t + 9}C{l} {t - 4} {r} {t - 4} {r} {t + 9}V{b - 9}C{r} {b + 4} {l} {b + 4} {l} {b - 9}ZM{l} {t + 9}C{l} {t + 22} {r} {t + 22} {r} {t + 9}"
    elif shape == "box":
        d = poly([(l, t), (r, t), (r, b), (l, b)])
    else:
        raise ValueError(f"unknown node shape: {shape!r}")
    out = line(d, delay, fill="var(--paper)", w=2.6)
    rows = label.split("|")
    top = y - (len(rows) * 24 + (len(rows) - 1) * 10) / 2 + (6 if shape == "store" else 0)
    for i, row in enumerate(rows):
        assert lettering.width(row, 24) <= NW - 16, f"node label too long: {row!r}"
        out += text(row, x, top + i * 34, 24, delay + 0.3, 2.6, anchor="middle")
    return out


def edge(nodes, spec):
    """'a>b' goes down or across then in; 'a~b' goes across then down or up; 'a=b' is two-way."""
    op = next(c for c in ">~=" if c in spec)
    a, b = spec.split(op)
    (ac, ar), (bc, br) = nodes[a][:2], nodes[b][:2]
    ax, ay, bx, by = COLS[ac], ar * ROW, COLS[bc], br * ROW
    sx, sy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
    if ay == by:
        pts = [(ax + sx * NW / 2, ay), (bx - sx * NW / 2, by)]
    elif ax == bx:
        pts = [(ax, ay + sy * NH / 2), (bx, by - sy * NH / 2)]
    elif op == "~":
        pts = [(ax + sx * NW / 2, ay), (bx, ay), (bx, by - sy * NH / 2)]
    else:
        pts = [(ax, ay + sy * NH / 2), (ax, by), (bx - sx * NW / 2, by)]

    for name, (c, r, *_) in nodes.items():
        if name in (a, b):
            continue
        cx, cy = COLS[c], r * ROW
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            hit = min(x1, x2) < cx + NW / 2 and max(x1, x2) > cx - NW / 2 and min(y1, y2) < cy + NH / 2 and max(y1, y2) > cy - NH / 2
            assert not hit, f"edge {spec!r} crosses node {name!r}; move a node or change the edge"

    def head(tip, frm):
        k = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
        wing = lambda s: (tip[0] - 13 * math.cos(k + s), tip[1] - 13 * math.sin(k + s))
        return poly([wing(0.5), tip, wing(-0.5)], False)

    heads = head(pts[-1], pts[-2]) + (head(pts[0], pts[1]) if op == "=" else "")
    return poly(pts, False), heads


def plate(number, p, theme):
    body = [text(p["name"], 52, 122, 40, 0.3, 4.6), stamp(p["status"], W - 52, 38, p["live"], 2.2)]
    y = 194
    for i, row in enumerate(wrap(p["problem"], 26, W - 104)):
        body.append(text(row, 52, y, 26, 0.5 + i * 0.2))
        y += 42
    top = y + 66
    wires, pulses = "", ""
    for i, spec in enumerate(p["edges"]):
        d, heads = edge(p["nodes"], spec)
        wires += line(d, 1.0 + i * 0.12, w=2.2) + line(heads, 1.5 + i * 0.12, 0.2, 2.2)
        pulses += f'<path class="live pulse" style="animation-delay:{2.5 + i * 0.45:.2f}s" pathLength="1" d="{d}" stroke-width="5" fill="none"/>'
    boxes = "".join(node(COLS[c], r * ROW, label, shape, 0.6 + k * 0.1) for k, (c, r, label, shape) in enumerate(p["nodes"].values()))
    body.append(f'<g transform="translate(0 {top})">{wires}{pulses}{boxes}</g>')
    y = top + max(n[1] for n in p["nodes"].values()) * ROW + NH / 2 + 34
    body.append(line(f"M20 {y}H{W - 20}", 1.6, w=1.6))
    y += 24
    for head, value in (("STACK", ", ".join(p["stack"])), ("BUILT", p["built"]), ("LINK", p["link"])):
        body.append(text(head, 52, y, 24, 1.8, 3))
        for row in wrap(value, 24, W - 240):
            body.append(text(row, 188, y, 24, 2.0))
            y += 38
        y += 8
    label = f"FIG. {number}, {p['name']} ({p['status']}). {p['problem']} Stack: {', '.join(p['stack'])}."
    return sheet(theme, W, int(y + 30), f"FIG. {number}", label, "".join(body), STAMP_CSS)


# --- parts list, revision history, filed by -----------------------------------
def parts(number, data, theme):
    body = [text("PARTS LIST", W - 52, 60, 30, 0.2, anchor="end")]
    y = 126
    body.append(text("ITEM", 48, y, 24, 0.4, 3) + text("USE", 160, y, 24, 0.4, 3) + text("PARTS", 384, y, 24, 0.4, 3))
    y += 44
    for i, (group, items) in enumerate(data["parts"].items()):
        t = 0.6 + i * 0.2
        body.append(line(f"M20 {y}H{W - 20}", t, 0.5, 1.6))
        y += 22
        body.append(text(str(i + 1), 72, y, 24, t) + text(group, 160, y, 24, t, 3))
        for row in wrap(", ".join(items), 24, W - 414):
            body.append(text(row, 384, y, 24, t + 0.1))
            y += 38
        y += 8
    body.append(line(f"M142 112V{y}M366 112V{y}", 0.5, 1.5, 1.6))
    body.append(line(f"M20 {y}H{W - 20}", 2.2, 0.5, 1.6))
    label = "Parts list by use. " + " ".join(f"{g}: {', '.join(v)}." for g, v in data["parts"].items())
    return sheet(theme, W, y + 44, f"FIG. {number}", label, "".join(body))


def history(number, days, theme):
    """days: [["YYYY-MM-DD", count], ...] oldest first."""
    days = days[-364:]
    total, peak = sum(c for _, c in days), max(1, max(c for _, c in days))
    left, right, mid, amp = 52, W - 52, 330, 150
    step = (right - left) / len(days)
    pts, months = [(left, mid)], []
    for i, (date, count) in enumerate(days):
        x = left + i * step
        a = amp * math.sqrt(count / peak)
        pts += [(x + step * 0.25, mid - a), (x + step * 0.75, mid + a * 0.7)]
        if date.endswith("-01") and x < right - 60:
            months.append((x, datetime.date.fromisoformat(date)))
    pts.append((right, mid))
    body = [text("REVISION HISTORY", W - 52, 60, 30, 0.2, anchor="end")]
    body.append(text(f"{total} contributions in 52 weeks", 52, 120, 26, 0.4))
    body.append(line(f"M{left} {mid}H{right}", 0.3, w=1))
    trace = poly(pts, False)
    body.append(line(trace, 0.6, 3.0, 1.8))
    body.append(f'<path class="live pulse" style="animation-duration:14s;animation-delay:3.6s" pathLength="1" d="{trace}" stroke-width="3.5" fill="none"/>')
    for k, (x, d) in enumerate(months):
        body.append(line(f"M{x:.1f} {mid + 120}v16", 1.0, 0.3, 2))
        if k % 2 == 0:
            body.append(text(d.strftime("%b"), x, mid + 146, 24, 1.2))
    body.append(line(f"M{right} {mid - 14}l14 14-14 14", 3.6, 0.3, 3, cls="live"))
    last = datetime.date.fromisoformat(days[-1][0]).strftime("%d %b %Y")
    body.append(text(f"Last reading: {last}", 52, 524, 24, 1.4))
    body.append(text(f"Peak day: {peak}", 52, 562, 24, 1.6))
    label = f"Revision history: GitHub contributions over 52 weeks drawn as a seismograph trace, {total} in total up to {last}."
    return sheet(theme, W, 630, f"FIG. {number}", label, "".join(body))


def filed_by(name, shown, first, theme):
    """One strip per link, because each needs its own <a> in the README."""
    h = 184 if first else 142
    top = 76 if first else 26
    body = text("END. FILED BY", 52, 30, 26, 0.2, 3) if first else ""
    body += text(name, 52, top + 12, 30, 0.3, 3.6) + text(shown, 52, top + 62, 26, 0.5)
    body += line(f"M{W - 84} {top + 48}h28m-12-12l12 12-12 12", 0.8, 0.4, 3, cls="live")
    body += line(f"M20 {top - 8}H{W - 20}", 0.1, w=1.6)
    css = f"""
    svg{{--paper:{theme['paper']};--ink:{theme['ink']};--live:{theme['live']}}}
    path{{stroke:var(--ink);stroke-linecap:round;stroke-linejoin:round}}.live{{stroke:var(--live)}}
    .draw{{stroke-dasharray:1 1.02;animation:draw .7s ease-in-out both}}
    @keyframes draw{{from{{stroke-dashoffset:1.01;stroke-opacity:0}}1%{{stroke-opacity:1}}to{{stroke-dashoffset:0}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    edges = f"M20 0V{h}M{W - 20} 0V{h}" + (f"M20 {h - 2}H{W - 20}" if name == "Portfolio" else "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-label="{name}: {shown}">'
        f'<style>{css}</style><rect width="{W}" height="{h}" fill="var(--paper)"/>{body}{line(edges, w=3)}</svg>'
    )
