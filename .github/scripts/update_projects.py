import html
import json
import os
import re
import urllib.parse
import urllib.request

USERNAME = "thinuka-kusalmith"
MAX_PROJECTS = 6  
SORT_BY = "created_at"  

# Original brand colors + Shields.io logos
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


def escape_badge(text: str) -> str:
    text = text.replace("-", "--").replace("_", "__")
    return urllib.parse.quote(text)


def make_lang_badge(lang: str) -> str:
    if not lang:
        return ""
    if lang in LANG_BADGES:
        label, color, logo, logo_color = LANG_BADGES[lang]
        return f'<img src="https://img.shields.io/badge/{label}-{color}?style=flat-square&logo={logo}&logoColor={logo_color}" />'
    label = escape_badge(lang)
    return f'<img src="https://img.shields.io/badge/{label}-8B5CF6?style=flat-square" />'


def make_topic_badge(topic: str) -> str:
    label = escape_badge(topic)
    return f'<img src="https://img.shields.io/badge/{label}-1E293B?style=flat-square&labelColor=1E293B" />'


def fetch_repos() -> list:
    url = f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "readme-auto-updater",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    # Profile repo එකයි fork කරපු repos ටිකයි අයින් කරනවා
    filtered = [
        r for r in repos
        if not r.get("fork")
        and r.get("name", "").lower() != USERNAME.lower()
        and not r.get("archived")
    ]
    filtered.sort(key=lambda r: r.get(SORT_BY) or "", reverse=True)
    return filtered[:MAX_PROJECTS]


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

    badges_html = " ".join(badges)
    colspan = ' colspan="2"' if full_width else ' width="50%"'

    return (
        f'      <td{colspan} valign="top">\n'
        f'        <h4><a href="{url}">📦 {name}</a></h4>\n'
        f'        <sub>{desc}</sub><br/><br/>\n'
        f'        {badges_html}\n'
        f'      </td>'
    )


def build_table(repos: list) -> str:
    if not repos:
        return "<p align=\"center\"><i>New projects coming soon...</i></p>"

    rows = []
    for i in range(0, len(repos), 2):
        pair = repos[i : i + 2]
        if len(pair) == 2:
            cells = render_card(pair[0]) + "\n" + render_card(pair[1])
        else:
            cells = render_card(pair[0], full_width=True)
        rows.append(f"    <tr>\n{cells}\n    </tr>")

    return (
        '<div align="center">\n'
        "  <table>\n"
        + "\n".join(rows)
        + "\n  </table>\n"
        "</div>"
    )


def main():
    repos = fetch_repos()
    table_html = build_table(repos)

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
