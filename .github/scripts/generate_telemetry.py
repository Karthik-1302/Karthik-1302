from datetime import datetime, timezone
import html
import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "Karthik-1302")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("TELEMETRY_OUT", "assets/telemetry-hud.svg")

LANG_COLORS = ["#a3e635", "#14b8a6", "#38bdf8", "#fbbf24", "#94a3b8"]


def fetch_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USERNAME,
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.loads(res.read().decode("utf-8"))


def get_stats(username: str) -> dict:
    user = fetch_json(f"https://api.github.com/users/{username}")

    repos = []
    page = 1
    while True:
        batch = fetch_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&page={page}&type=owner"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    stars = sum(r.get("stargazers_count", 0) for r in repos if not r.get("fork"))

    langs: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if lang:
            langs[lang] = langs.get(lang, 0) + max(repo.get("size", 1), 1)

    top = sorted(langs.items(), key=lambda x: x[1], reverse=True)[:5]
    total = sum(w for _, w in top) or 1
    top_langs = [(name, (w / total) * 100) for name, w in top]

    return {
        "repos": user.get("public_repos", 0),
        "stars": stars,
        "followers": user.get("followers", 0),
        "top_langs": top_langs,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def render_svg(username: str, data: dict) -> str:
    bar_width = 430
    x = 18
    segments = []
    legend = []

    if data["top_langs"]:
        for i, (lang, pct) in enumerate(data["top_langs"]):
            color = LANG_COLORS[i % len(LANG_COLORS)]
            w = max(8, round((pct / 100.0) * bar_width))
            if i == len(data["top_langs"]) - 1:
                w = max(8, (18 + bar_width) - x)
            segments.append(f'<rect x="{x}" y="48" width="{w}" height="12" fill="{color}"/>')
            x += w
            legend.append(f"{html.escape(lang)} {pct:.0f}%")
    else:
        segments.append(f'<rect x="18" y="48" width="{bar_width}" height="12" fill="#14b8a6" fill-opacity="0.7"/>')
        legend.append("Java · SQL · TypeScript · JavaScript")

    safe_user = html.escape(username)
    updated = html.escape(data["updated"])
    legend_text = "  ·  ".join(legend[:4])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 210" width="1200" height="210" role="img" aria-label="GitHub Stats for {safe_user}">
  <defs>
    <clipPath id="barClip">
      <rect x="18" y="48" width="430" height="12" rx="6"/>
    </clipPath>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, monospace; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif; }}
    </style>
  </defs>

  <rect width="1200" height="210" rx="12" fill="#081018" stroke="#1e2d3d" stroke-width="1.2"/>
  <text x="28" y="34" fill="#5eead4" font-size="12" font-weight="600" class="mono">GitHub Overview  ·  @{safe_user}</text>
  <text x="1172" y="34" text-anchor="end" fill="#64748b" font-size="11" class="mono">Updated {updated}</text>
  <line x1="28" y1="48" x2="1172" y2="48" stroke="#162233" stroke-width="1"/>

  <g transform="translate(28, 66)">
    <rect width="206" height="114" rx="10" fill="#0b1521" stroke="#1e2d3d"/>
    <text x="18" y="30" fill="#64748b" font-size="11" class="mono">REPOSITORIES</text>
    <text x="18" y="76" fill="#a3e635" font-size="34" font-weight="700" class="mono">{data["repos"]}</text>
    <text x="18" y="100" fill="#94a3b8" font-size="11.5" class="sans">Public repos</text>
  </g>

  <g transform="translate(254, 66)">
    <rect width="206" height="114" rx="10" fill="#0b1521" stroke="#1e2d3d"/>
    <text x="18" y="30" fill="#64748b" font-size="11" class="mono">STARS</text>
    <text x="18" y="76" fill="#5eead4" font-size="34" font-weight="700" class="mono">{data["stars"]}</text>
    <text x="18" y="100" fill="#94a3b8" font-size="11.5" class="sans">Across owned repos</text>
  </g>

  <g transform="translate(480, 66)">
    <rect width="206" height="114" rx="10" fill="#0b1521" stroke="#1e2d3d"/>
    <text x="18" y="30" fill="#64748b" font-size="11" class="mono">FOLLOWERS</text>
    <text x="18" y="76" fill="#38bdf8" font-size="34" font-weight="700" class="mono">{data["followers"]}</text>
    <text x="18" y="100" fill="#94a3b8" font-size="11.5" class="sans">GitHub profile</text>
  </g>

  <g transform="translate(706, 66)">
    <rect width="466" height="114" rx="10" fill="#0b1521" stroke="#1e2d3d"/>
    <text x="18" y="30" fill="#64748b" font-size="11" class="mono">LANGUAGES</text>
    <rect x="18" y="48" width="430" height="12" rx="6" fill="#131f2e"/>
    <g clip-path="url(#barClip)">
      {"".join(segments)}
    </g>
    <text x="18" y="88" fill="#cbd5e1" font-size="12" class="mono">{legend_text}</text>
    <text x="18" y="104" fill="#64748b" font-size="11" class="mono">Synced from @Karthik-1302</text>
  </g>
</svg>
"""


if __name__ == "__main__":
    stats = get_stats(USERNAME)
    svg = render_svg(USERNAME, stats)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Saved {OUT_PATH} ({stats['repos']} repos, {stats['stars']} stars)")
