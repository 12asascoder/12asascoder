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


def wrap(text, size, weight, width=820):
    """Greedy wrap using an average glyph width; system fonts cannot be measured here."""
    em = 0.57 if weight > 500 else 0.52
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and len(trial) * size * em > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def balanced(text, size, weight):
    """Narrowest wrap with the same number of lines, so no word is left alone."""
    width, lines = 820, wrap(text, size, weight)
    while len(lines) > 1 and len(wrap(text, size, weight, width - 10)) == len(lines):
        width -= 10
    return wrap(text, size, weight, width)


def column(rows, ink, grey):
    """Centred type, no boxes. rows: (text, size, weight, is_grey, space_above)."""
    y, body = 0, ""
    for text, size, weight, muted, space in rows:
        y += space
        for line in balanced(text, size, weight):
            y += round(size * 1.34)
            tight = ' letter-spacing="-1"' if size >= 40 else ""
            body += (f'<text x="440" y="{y}" text-anchor="middle" font-size="{size}" font-weight="{weight}"{tight} '
                     f'fill="{grey if muted else ink}">{escape(line)}</text>')
    return svg(y + 20, ". ".join(row[0] for row in rows), "", body)


def title(text, space=56):
    return (text, 56, 700, False, space)


def pairs(items):
    """Small grey label over a larger value."""
    return [row for k, v in items for row in ((k, 28, 600, True, 30), (v, 30, 400, False, 2))]


def sections(data):
    """Every typeset block of the page: stem -> rows for column()."""
    out = {
        "about": [title("Who I am", 36), (data["about"].replace("*", ""), 34, 400, False, 20)] + pairs(data["now"].items()),
        "do": [title("What I do")] + [row for k, v in data["do"].items() for row in ((k, 40, 700, False, 30), (v, 30, 400, True, 0))],
        "experience": [title("Experience")] + [row for role, place, when in data["experience"]
                       for row in ((role, 32, 700, False, 34), (re.sub(r"\[(.+?)\]\(.+?\)", r"\1", place), 28, 400, False, 0), (when, 28, 400, True, 0))],
        "toolkit": [title("Toolkit")] + pairs(data["skills"].items()),
    }
    for group, projects in data["work"].items():
        out[f"title-{slug(group)}"] = [title(group)]
        for p in projects:
            out[f"work-{slug(p['name'])}"] = [(p["name"], 46, 700, False, 34), (p["about"], 30, 400, True, 4), (p["meta"], 28, 400, True, 6)]
    out["title-github"] = [title("GitHub")]
    return out


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def picture(stem, alt, url=""):
    alt = escape(alt, {'"': "&quot;"})
    image = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/fig/{stem}-dark.svg">'
             f'<img src="assets/fig/{stem}-light.svg" width="100%" alt="{alt}"></picture>')
    return f'<a href="{url}">{image}</a>' if url else image


def readme(data, blocks, total, summary):
    def block(stem, url=""):
        return f"<p>{picture(stem, '. '.join(row[0] for row in blocks[stem]), url)}</p>"

    out = [
        "<!-- Generated by scripts/build.py from data.json. Do not edit by hand. -->",
        f"<p>{picture('header', data['name'] + '. ' + data['tagline'])}</p>",
        '<p align="center">' + " &nbsp;·&nbsp; ".join(f'<a href="{u}">{n}</a>' for n, u in data["links"]) + "</p>",
        block("about"), block("do"),
    ]
    text = [data["about"], ""] + [f"- **{k}:** {v}" for k, v in data["now"].items()]
    text += [""] + [f"- **{k}:** {v}" for k, v in data["do"].items()]
    for group, projects in data["work"].items():
        out.append(block(f"title-{slug(group)}"))
        text += ["", f"**{group}**", ""]
        for p in projects:
            out.append(block(f"work-{slug(p['name'])}", p["url"]))
            name = f"[{p['name']}]({p['url']})" if p["url"] else p["name"]
            text.append(f"- {name}: {p['about']} ({p['meta']})")
            if "gif" in p:
                gif = f"assets/projects/{p['gif']}.webp"
                assert (ROOT / gif).is_file(), f"missing {gif}"
                out.append(f'<p><a href="{p["url"]}"><img src="{gif}" width="100%" alt="{escape(p["name"])}: screen recording"></a></p>')
    out += [block("experience"), block("toolkit"), block("title-github"),
            f"<p>{picture('stats', summary)}</p>",
            f"<p>{picture('activity', f'{total:,} GitHub contributions in the last year, by week.')}</p>"]
    text += ["", "**Experience**", ""] + [f"- {role}, {place} ({when})" for role, place, when in data["experience"]]
    text += ["", "**Toolkit**", ""] + [f"- **{k}:** {v}" for k, v in data["skills"].items()]
    out.append("<details>\n<summary>Text version</summary>\n\n" + "\n".join(text) + "\n\n</details>")
    return "\n\n".join(out) + "\n"


def build():
    data = json.loads((ROOT / "data.json").read_text())
    days = json.loads((ROOT / "assets" / "history.json").read_text())
    github = json.loads((ROOT / "assets" / "stats.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    blocks = sections(data)
    for theme, (ink, grey) in THEMES.items():
        card, summary = stats(days, github, ink, grey)
        images = {"header": header(data, ink, grey), "stats": card, "activity": activity(days, ink, grey)}
        images |= {stem: column(rows, ink, grey) for stem, rows in blocks.items()}
        for stem, image in images.items():
            minidom.parseString(image)  # must be well-formed XML or <img> shows nothing
            (OUT / f"{stem}-{theme}.svg").write_text(image)
    for old in OUT.glob("*.svg"):
        if old.stem.rsplit("-", 1)[0] not in images:  # a project that was renamed or removed
            old.unlink()
    (ROOT / "README.md").write_text(readme(data, blocks, sum(c for _, c in days[-364:]), summary))


if __name__ == "__main__":
    build()
