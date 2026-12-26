#!/usr/bin/env python3
"""Writes README.md and its images from data.json.  Run: python3 scripts/build.py"""
import json
import re
from pathlib import Path
from xml.dom import minidom
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "fig"
THEMES = {"light": ("#1d1d1f", "#6e6e73"), "dark": ("#f5f5f7", "#a1a1a6")}  # ink, secondary
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def svg(height, label, css, body):
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}" width="880" height="{height}" role="img" '
        f'aria-label="{escape(label)}"><style>text{{font-family:{FONT}}}{css}</style>{body}</svg>'
    )


def header(data, ink, grey):
    css = (".in{animation:in .9s cubic-bezier(.2,.7,.2,1) both}.late{animation-delay:.2s}"
           "@keyframes in{from{opacity:0;transform:translateY(14px)}}")
    body = (
        f'<text class="in" x="440" y="112" text-anchor="middle" font-size="76" font-weight="700" letter-spacing="-2" fill="{ink}">{escape(data["name"])}</text>'
        f'<text class="in late" x="440" y="170" text-anchor="middle" font-size="36" fill="{grey}">{escape(data["tagline"])}</text>'
    )
    return svg(210, f"{data['name']}. {data['tagline']}", css, body)


def streaks(days):
    """(current, longest) runs of days with a contribution; an empty today does not break the run."""
    longest = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    current = 0
    for _, count in reversed(days if days[-1][1] else days[:-1]):
        if not count:
            break
        current += 1
    return current, longest


def stats(days, github, ink, grey):
    """Four numbers, then the languages in my public repositories."""
    days = days[-364:]
    current, longest = streaks(days)
    numbers = ((f"{sum(c for _, c in days):,}", "contributions"), (str(current), "day streak"),
               (str(longest), "longest streak"), (str(github["repos"]), "public repos"))
    body = "".join(
        f'<text x="{110 + i * 220}" y="60" text-anchor="middle" font-size="54" font-weight="700" fill="{ink}">{n}</text>'
        f'<text x="{110 + i * 220}" y="100" text-anchor="middle" font-size="26" fill="{grey}">{label}</text>'
        for i, (n, label) in enumerate(numbers)
    )
    total = sum(github["languages"].values())
    top = list(github["languages"].items())[:5]
    x, shades = 0.0, (1, 0.72, 0.52, 0.36, 0.24)
    body += f'<clipPath id="bar"><rect y="140" width="880" height="14" rx="7"/></clipPath><rect y="140" width="880" height="14" rx="7" fill="{grey}" opacity=".15"/><g clip-path="url(#bar)">'
    for (name, size), shade in zip(top, shades):
        width = 880 * size / total
        body += f'<rect x="{x:.1f}" y="140" width="{max(width - 3, 1):.1f}" height="14" fill="{ink}" opacity="{shade}"/>'
        x += width
    body += "</g>"
    for i, ((name, size), shade) in enumerate(zip(top, shades)):
        col, row = i % 3, i // 3
        cx, cy = col * 300 + 12, 196 + row * 44
        body += (f'<circle cx="{cx}" cy="{cy - 9}" r="8" fill="{ink}" opacity="{shade}"/>'
                 f'<text x="{cx + 20}" y="{cy}" font-size="26" fill="{ink}">{escape(name)} <tspan fill="{grey}">{100 * size / total:.0f}%</tspan></text>')
    label = ", ".join(f"{n} {w}" for n, w in numbers) + ". Top languages: " + ", ".join(n for n, _ in top)
    return svg(256, label, "", body), label


def activity(days, ink, grey):
    """One bar per week for the last 52 weeks."""
    days = days[-364:]
    weeks = [sum(c for _, c in days[i:i + 7]) for i in range(0, len(days), 7)]
    total, peak = sum(weeks), max(1, max(weeks))
    step = 880 / len(weeks)
    bars = "".join(
        f'<rect x="{i * step + 3:.1f}" y="{150 - max(4, 130 * n / peak):.1f}" width="{step - 6:.1f}" '
        f'height="{max(4, 130 * n / peak):.1f}" rx="5" fill="{ink if n else grey}"/>'
        for i, n in enumerate(weeks)
    )
    caption = f"{total:,} contributions in the last year"
    text = f'<text x="440" y="198" text-anchor="middle" font-size="28" fill="{grey}">{caption}</text>'
    return svg(214, caption, "", bars + text)


def picture(stem, alt):
    alt = escape(alt, {'"': "&quot;"})
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/fig/{stem}-dark.svg">'
            f'<img src="assets/fig/{stem}-light.svg" width="100%" alt="{alt}"></picture>')


def link(text):
    """[name](url) -> <a>, for use inside HTML tables, where markdown is not read."""
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)


def table(heads, rows):
    """heads: (title, percent) pairs. GitHub ignores a width on <table>, so pixel widths on the
    header cells stretch each table across the page and keep their edges lined up."""
    top = "".join(f'<th align="left" width="{int(w[:-1]) * 8}">{t}</th>' for t, w in heads)
    body = "".join("<tr>" + "".join(f'<td valign="top">{c}</td>' for c in row) + "</tr>\n" for row in rows)
    return f'<table>\n<tr>{top}</tr>\n{body}</table>'


def project(p):
    name = f'<a href="{p["url"]}">{escape(p["name"])}</a>' if p["url"] else escape(p["name"])
    return f"<b>{name}</b><br>{escape(p['about'])}<br><sub>{escape(p['meta'])}</sub>"


def readme(data, total, summary):
    out = [
        "<!-- Generated by scripts/build.py from data.json. Do not edit by hand. -->",
        picture("header", f"{data['name']}. {data['tagline']}"),
        '<p align="center">' + " &nbsp;·&nbsp; ".join(f'<a href="{u}">{n}</a>' for n, u in data["links"]) + "</p>",
        "## Who I am", data["about"],
        "\n".join(f"- **{k}:** {v}" for k, v in data["now"].items()),
        "## What I do",
        table((("Area", "30%"), ("Work", "70%")), [(f"<b>{k}</b>", v) for k, v in data["do"].items()]),
    ]
    for group, projects in data["work"].items():
        out.append(f"## {group}")
        if any("gif" in p for p in projects):
            rows = []
            for p in projects:
                gif = f"assets/projects/{p['gif']}.webp"
                assert (ROOT / gif).is_file(), f"missing {gif}"
                image = f'<img src="{gif}" width="100%" alt="{escape(p["name"])}: screen recording">'
                rows.append((f'<a href="{p["url"]}">{image}</a>', project(p)))
            out.append(table((("Preview", "45%"), ("Project", "55%")), rows))
        else:
            out.append(table((("Project", "30%"), ("What it does", "70%")),
                             [(f'<b><a href="{p["url"]}">{p["name"]}</a></b>' if p["url"] else f"<b>{p['name']}</b>",
                               f"{escape(p['about'])}<br><sub>{escape(p['meta'])}</sub>") for p in projects]))
    out += [
        "## Experience",
        table((("Role", "45%"), ("Where", "55%")),
              [(f"<b>{escape(role)}</b><br><sub>{when}</sub>", link(place)) for role, place, when in data["experience"]]),
        "## Toolkit",
        table((("Area", "30%"), ("Tools", "70%")), [(f"<b>{k}</b>", v) for k, v in data["skills"].items()]),
        "## GitHub",
        picture("stats", summary),
        picture("activity", f"{total:,} GitHub contributions in the last year, by week."),
    ]
    return "\n\n".join(out) + "\n"


def build():
    data = json.loads((ROOT / "data.json").read_text())
    days = json.loads((ROOT / "assets" / "history.json").read_text())
    github = json.loads((ROOT / "assets" / "stats.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for theme, (ink, grey) in THEMES.items():
        card, summary = stats(days, github, ink, grey)
        images = {"header": header(data, ink, grey), "stats": card, "activity": activity(days, ink, grey)}
        for stem, image in images.items():
            minidom.parseString(image)  # must be well-formed XML or <img> shows nothing
            (OUT / f"{stem}-{theme}.svg").write_text(image)
    for old in OUT.glob("*.svg"):
        if old.stem.rsplit("-", 1)[0] not in images:  # left over from an earlier layout
            old.unlink()
    (ROOT / "README.md").write_text(readme(data, sum(c for _, c in days[-364:]), summary))


if __name__ == "__main__":
    build()
