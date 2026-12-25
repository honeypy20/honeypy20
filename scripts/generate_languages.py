
import os
import html
import requests
from collections import defaultdict

TOKEN = os.environ["ACCESS_TOKEN"]
USERNAME = os.environ["GITHUB_USERNAME"]

# Configuration
EXCLUDE_REPOS = {
    "repo-to-exclude",
    "another-repo-to-exclude",
}

EXCLUDE_LANGUAGES = set()

INCLUDE_FORKS = False
INCLUDE_PRIVATE = True
MAX_LANGUAGES = 10

API = "https://api.github.com"

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

COLORS = {
    "C#": "#178600",
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "C": "#555555",
    "C++": "#f34b7d",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "PowerShell": "#012456",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Verilog": "#b2b7f8",
    "SystemVerilog": "#DAE1C2",
    "Tcl": "#e4cc98",
    "Dockerfile": "#384d54",
    "SQL": "#e38c00",
}

session = requests.Session()
session.headers.update(HEADERS)


def get_repositories():
    repositories = []

    url = f"{API}/user/repos"
    params = {
        "per_page": 100,
        "affiliation": "owner",
        "visibility": "all",
    }

    while url:
        response = session.get(
            url, params=params, timeout=30
        )
        response.raise_for_status()

        repositories.extend(response.json())

        url = response.links.get(
            "next", {}
        ).get("url")

        params = None

    return repositories


def get_language_statistics():
    totals = defaultdict(int)

    for repo in get_repositories():

        if repo["owner"]["login"].lower() != USERNAME.lower():
            continue

        if repo["name"] in EXCLUDE_REPOS:
            continue

        if repo["fork"] and not INCLUDE_FORKS:
            continue

        if repo["private"] and not INCLUDE_PRIVATE:
            continue

        response = session.get(
            repo["languages_url"], timeout=30
        )
        response.raise_for_status()

        for language, size in response.json().items():
            if language not in EXCLUDE_LANGUAGES:
                totals[language] += size

    return sorted(
        totals.items(),
        key=lambda item: item[1],
        reverse=True,
    )


def generate_svg(languages):
    total = sum(size for _, size in languages)

    displayed = languages[:MAX_LANGUAGES]
    remaining = total - sum(
        size for _, size in displayed
    )

    if remaining > 0:
        displayed.append(("Other", remaining))

    width = 480
    rows = max(1, (len(displayed) + 1) // 2)
    height = 100 + rows * 26
    bar_width = 440

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',

        '<rect width="100%" height="100%" '
        'rx="8" fill="#1a1b27" '
        'stroke="#30363d"/>',

        '<text x="20" y="32" fill="#70a5fd" '
        'font-size="18" font-weight="bold" '
        'font-family="Segoe UI, Arial, sans-serif">'
        'Most Used Languages</text>',

        '<defs><clipPath id="bar">'
        '<rect x="20" y="50" width="440" '
        'height="12" rx="6"/>'
        '</clipPath></defs>',

        '<g clip-path="url(#bar)">',
    ]

    x = 20

    for language, size in displayed:
        segment = (size / total) * bar_width if total else 0
        color = COLORS.get(language, "#8b949e")

        svg.append(
            f'<rect x="{x:.3f}" y="50" '
            f'width="{segment:.3f}" height="12" '
            f'fill="{color}"/>'
        )

        x += segment

    svg.append("</g>")

    for index, (language, size) in enumerate(displayed):
        percentage = size / total * 100 if total else 0

        x = 20 + (index % 2) * 220
        y = 87 + (index // 2) * 26

        color = COLORS.get(language, "#8b949e")
        name = html.escape(language)

        svg.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" '
            f'r="5" fill="{color}"/>'
        )

        svg.append(
            f'<text x="{x + 16}" y="{y}" '
            f'fill="#a9b1d6" font-size="12" '
            f'font-family="Segoe UI, Arial, sans-serif">'
            f'{name} {percentage:.1f}%</text>'
        )

    if not displayed:
        svg.append(
            '<text x="20" y="87" fill="#a9b1d6" '
            'font-size="12">No language data found</text>'
        )

    svg.append("</svg>")

    with open("languages.svg", "w", encoding="utf-8") as file:
        file.write("\n".join(svg))


if __name__ == "__main__":
    languages = get_language_statistics()
    generate_svg(languages)
    print("Language statistics generated successfully.")
