import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

USERNAME = "thinuka-kusalmith"
MAX_PROJECTS = 6
SORT_BY = "created_at"  


EXCLUDE_REPOS = {
    USERNAME.lower(),
    ".github-workflows-snake.yml",
}


FALLBACK_LANGS = {
    "Python": 40,
    "JavaScript": 20,
    "C++": 15,
    "C#": 10,
    "R": 8,
    "HTML": 7,
}


LANG_BADGES = {
    "Python": ("Python", "3776AB", "python", "white"),
    "JavaScript": ("JavaScript", "F7DF1E", "javascript", "black"),
    "TypeScript": ("TypeScript", "3178C6", "typescript", "white"),
    "C#": ("C%23", "239120", "csharp", "white"),
    "C++": ("C%2B%2B", "00599C", "cplusplus", "white"),
    "C": ("C", "A8B9CC", "c", "black"),
    "R": ("R", "276DC3", "r", "white"),
    "HTML": ("HTML5", "E34F26", "html5", "white"),
    "CSS": ("CSS3", "1572B6", "css3", "white"),
    "Jupyter Notebook": ("Jupyter", "F37626", "jupyter", "white"),
    "Shell": ("Shell", "4EAA25", "gnubash", "white"),
    "Dart": ("Dart", "0175C2", "dart", "white"),
    "Rust": ("Rust", "000000", "rust", "white"),
    "Go": ("Go", "00ADD8", "go", "white"),
}


LANG_HEX = {
    "Python": "#4B8BBE",
    "JavaScript": "#F7DF1E",
    "TypeScript": "#3178C6",
    "C#": "#39B54A",
    "C++": "#0086D4",
    "C": "#A8B9CC",
    "R": "#3884E0",
    "HTML": "#E34F26",
    "CSS": "#2684FF",
    "Jupyter Notebook": "#F37626",
    "Shell": "#4EAA25",
    "Dart": "#29B6F6",
    "SQL": "#5B9BD5",
    "PLpgSQL": "#5B9BD5",
    "Rust": "#DEA584",
    "Go": "#00ADD8",
    "Java": "#F89820",
    "Kotlin": "#A97BFF",
    "PHP": "#8892BF",
    "Other": "#C084FC",
}

DISPLAY_NAMES = {
    "Jupyter Notebook": "Jupyter",
}

FALLBACK_COLORS = ["#4B8BBE", "#F7DF1E", "#39B54A", "#E34F26", "#2684FF", "#C084FC"]
FONT = "Segoe UI, -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"


def fetch_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "readme-auto-updater",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def escape_badge(text: str) -> str:
    text = text.replace("-", "--").replace("_", "__")
    return urllib.parse.quote(text)


def make_lang_badge(lang: str) -> str:
    if not lang:
        return ""
    if lang in LANG_BADGES:
        label, color, logo, logo_color = LANG_BADGES[lang]
        return f'<img src="https://img.shields.io/badge/{label}-{color}?style=flat-square&logo={logo}&logoColor={logo_color}" />'
    return f'<img src="https://img.shields.io/badge/{escape_badge(lang)}-8B5CF6?style=flat-square" />'


def make_topic_badge(topic: str) -> str:
    return f'<img src="https://img.shields.io/badge/{escape_badge(topic)}-1E293B?style=flat-square&labelColor=1E293B" />'


def fetch_repos() -> list:
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner"
    repos = fetch_json(url)
    filtered = [
        r for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and r.get("name", "").lower() not in EXCLUDE_REPOS
    ]
    filtered.sort(key=lambda r: r.get(SORT_BY) or "", reverse=True)
    return filtered


def fetch_language_totals(repos: list) -> dict:
    totals = {}
    for repo in repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        try:
            langs = fetch_json(lang_url)
        except (urllib.error.HTTPError, urllib.error.URLError):
            continue
        for name, byte_count in langs.items():
            totals[name] = totals.get(name, 0) + byte_count
    return totals


def render_card(repo: dict, full_width: bool = False) -> str:
    name = html.escape(repo["name"])
    url = repo["html_url"]
    desc = html.escape(repo.get("description") or "No description added yet.")
    lang = repo.get("language")
    stars = repo.get("stargazers_count", 0)
    topics = repo.get("topics", [])[:2]

    badges = []
    if lang:
        badges.append(make_lang_badge(lang))
    for t in topics:
        badges.append(make_topic_badge(t))
    if stars > 0:
        badges.append(
            f'<img src="https://img.shields.io/badge/%E2%AD%90_{stars}-0F172A?style=flat-square" />'
        )

    colspan = ' colspan="2"' if full_width else ' width="50%"'
    badges_line = f"<br/><br/>\n{' '.join(badges)}" if badges else ""

    return (
        f'<td{colspan} valign="top">\n'
        f'<h4><a href="{url}">📦 {name}</a></h4>\n'
        f'<sub>{desc}</sub>{badges_line}\n'
        f'</td>'
    )


def build_table(repos: list) -> str:
    if not repos:
        return '<p align="center"><i>New projects coming soon...</i></p>'

    rows = []
    for i in range(0, len(repos), 2):
        pair = repos[i : i + 2]
        if len(pair) == 2:
            cells = render_card(pair[0]) + "\n" + render_card(pair[1])
        else:
            cells = render_card(pair[0], full_width=True)
        rows.append(f"<tr>\n{cells}\n</tr>")

    return '<div align="center">\n<table>\n' + "\n".join(rows) + "\n</table>\n</div>"


def build_top_langs_svg(lang_totals: dict, repo_count: int, total_stars: int, total_forks: int) -> str:
    is_live = sum(lang_totals.values()) > 0
    data = lang_totals if is_live else FALLBACK_LANGS
    badge_text = "AUTO-SYNC" if is_live else "CORE STACK"

    total_val = sum(data.values())
    bar_rects = []
    body_svg = []

    sorted_langs = sorted(data.items(), key=lambda x: x[1], reverse=True)
    if len(sorted_langs) > 6:
        top_items = sorted_langs[:5]
        other_val = sum(v for _, v in sorted_langs[5:])
        top_items.append(("Other", other_val))
    else:
        top_items = sorted_langs

    cur_x = 24.0
    for idx, (lang, val) in enumerate(top_items):
        color = LANG_HEX.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])
        remaining = 471.0 - cur_x
        if remaining <= 0:
            break
        if idx == len(top_items) - 1:
            seg_w = remaining
        else:
            seg_w = min(remaining, max(2.0, round((val / total_val) * 447.0, 2)))
        bar_rects.append(
            f'<rect x="{cur_x:.2f}" y="52" width="{seg_w:.2f}" height="12" fill="{color}" />'
        )
        cur_x += seg_w

    for idx, (lang, val) in enumerate(top_items):
        col = idx % 2
        row = idx // 2
        cx = 24 if col == 0 else 260
        pct_x = 234 if col == 0 else 471
        ry = 87 + row * 23
        color = LANG_HEX.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])
        label = html.escape(DISPLAY_NAMES.get(lang, lang))
        pct = (val / total_val) * 100.0
        body_svg.append(
            f'<circle cx="{cx + 5}" cy="{ry - 4}" r="4.5" fill="{color}" />'
            f'<text x="{cx + 17}" y="{ry}" font-family="{FONT}" font-size="12" font-weight="700" fill="{color}">{label}</text>'
            f'<text x="{pct_x}" y="{ry}" text-anchor="end" font-family="{FONT}" font-size="11.5" fill="#CBD5E1">{pct:.1f}%</text>'
        )

    bar_markup = "\n    ".join(bar_rects)
    body_markup = "\n  ".join(body_svg)

    return f'''<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Top Languages and Stats">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="495" y2="195" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117" />
      <stop offset="100%" stop-color="#131126" />
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="495" y2="195" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#8B5CF6" />
      <stop offset="55%" stop-color="#6366F1" />
      <stop offset="100%" stop-color="#38BDF8" />
    </linearGradient>
    <clipPath id="barClip">
      <rect x="24" y="52" width="447" height="12" rx="6" />
    </clipPath>
  </defs>

  <rect x="1" y="1" width="493" height="193" rx="14" fill="url(#bgGrad)" stroke="url(#borderGrad)" stroke-width="1.5" />

  <text x="24" y="34" font-family="{FONT}" font-size="16" font-weight="700" fill="#38BDF8">Top Languages</text>
  <rect x="380" y="18" width="91" height="22" rx="11" fill="#1E1B4B" stroke="#8B5CF6" stroke-width="0.8" />
  <text x="425.5" y="32.5" text-anchor="middle" font-family="{FONT}" font-size="9.5" font-weight="600" fill="#C084FC" letter-spacing="0.6">{badge_text}</text>

  <rect x="24" y="52" width="447" height="12" rx="6" fill="#1E293B" />
  <g clip-path="url(#barClip)">
    {bar_markup}
  </g>

  {body_markup}

  <line x1="24" y1="152" x2="471" y2="152" stroke="#1E293B" stroke-width="1" />

  <circle cx="32" cy="171" r="3.5" fill="#8B5CF6" />
  <text x="42" y="175" font-family="{FONT}" font-size="11.5" fill="#94A3B8">Repos: <tspan fill="#FFFFFF" font-weight="700">{repo_count}</tspan></text>

  <circle cx="198" cy="171" r="3.5" fill="#38BDF8" />
  <text x="208" y="175" font-family="{FONT}" font-size="11.5" fill="#94A3B8">Stars: <tspan fill="#FFFFFF" font-weight="700">{total_stars}</tspan></text>

  <circle cx="358" cy="171" r="3.5" fill="#C084FC" />
  <text x="368" y="175" font-family="{FONT}" font-size="11.5" fill="#94A3B8">Forks: <tspan fill="#FFFFFF" font-weight="700">{total_forks}</tspan></text>
</svg>
'''


def main():
    repos = fetch_repos()
    table_html = build_table(repos[:MAX_PROJECTS])

    lang_totals = fetch_language_totals(repos)
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    total_forks = sum(r.get("forks_count", 0) for r in repos)

    os.makedirs("assets", exist_ok=True)
    svg_content = build_top_langs_svg(lang_totals, len(repos), total_stars, total_forks)
    with open("assets/top-langs.svg", "w", encoding="utf-8") as f:
        f.write(svg_content)

    with open("README.md", "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r"(<!-- PROJECTS:START -->)(.*?)(<!-- PROJECTS:END -->)"
    updated = re.sub(
        pattern,
        lambda m: f"{m.group(1)}\n{table_html}\n{m.group(3)}",
        content,
        flags=re.DOTALL,
    )

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(updated)


if __name__ == "__main__":
    main()

