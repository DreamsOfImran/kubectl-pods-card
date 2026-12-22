"""Render a user's recent public pull requests as an animated `kubectl get pods` terminal SVG.

Configured through environment variables (set by action.yml):
  KPC_USERNAME, KPC_OUTPUT, KPC_NAMESPACE, KPC_MAX_PODS, KPC_INCLUDE_OWN_REPOS,
  KPC_SHOW_CLOSED, KPC_THEME, GITHUB_TOKEN (optional, raises the API rate limit)
"""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
CHAR_W, LINE_H, PAD = 8.4, 22, 20  # 14px monospace
COLS = [("NAME", 30), ("READY", 8), ("STATUS", 12), ("RESTARTS", 10), ("AGE", 6)]

THEMES = {
    "tokyonight": {
        "bg": "#1a1b27", "bar": "#24283b", "title": "#565f89", "prompt": "#bb9af7", "cmd": "#c0caf5",
        "header": "#565f89", "text": "#a9b1d6", "name": "#c0caf5",
        "Running": "#9ece6a", "Completed": "#7aa2f7", "Error": "#f7768e", "cursor": "#c0caf5",
    },
    "github-dark": {
        "bg": "#0d1117", "bar": "#161b22", "title": "#8b949e", "prompt": "#d2a8ff", "cmd": "#e6edf3",
        "header": "#8b949e", "text": "#c9d1d9", "name": "#e6edf3",
        "Running": "#3fb950", "Completed": "#58a6ff", "Error": "#f85149", "cursor": "#e6edf3",
    },
    "github-light": {
        "bg": "#ffffff", "bar": "#f6f8fa", "title": "#57606a", "prompt": "#8250df", "cmd": "#1f2328",
        "header": "#57606a", "text": "#424a53", "name": "#1f2328",
        "Running": "#1a7f37", "Completed": "#0969da", "Error": "#cf222e", "cursor": "#1f2328",
    },
}


def fetch_prs(user, token, include_own_repos):
    # is:public keeps private repos out even when the token could see them
    q = f"is:pr is:public author:{user}" + ("" if include_own_repos else f" -user:{user}")
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": q, "sort": "created", "order": "desc", "per_page": 50})
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "kubectl-pods-card"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["items"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"GitHub search failed: HTTP {e.code} {e.reason}") from e


def filter_prs(items, show_closed, max_pods):
    merged = lambda pr: bool((pr.get("pull_request") or {}).get("merged_at"))  # noqa: E731
    return [pr for pr in items if show_closed or pr["state"] == "open" or merged(pr)][:max_pods]


def age(created, now):
    s = int((now - created).total_seconds())
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= size:
            return f"{s // size}{unit}"
    return f"{max(s, 0)}s"


def to_pod(pr, now):
    repo = pr["repository_url"].rsplit("/", 1)[1]
    suffix = hashlib.sha1(str(pr["id"]).encode()).hexdigest()[:5]
    limit = COLS[0][1] - 2
    name = f"{repo}-{pr['number']}-{suffix}"
    if len(name) > limit:
        name = f"{repo[:limit - len(name) + len(repo)]}-{pr['number']}-{suffix}"
    if pr["state"] == "open":
        status, ready = "Running", "1/1"
    elif (pr.get("pull_request") or {}).get("merged_at"):
        status, ready = "Completed", "0/1"
    else:
        status, ready = "Error", "0/1"
    created = datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00"))
    return [name, ready, status, str(pr.get("comments", 0)), age(created, now)]


def _fade_in(begin, dur="0.15s"):
    return f'<animate attributeName="opacity" from="0" to="1" dur="{dur}" begin="{begin:.2f}s" fill="freeze"/>'


def render(pods, user, namespace, theme):
    if theme not in THEMES:
        raise ValueError(f"unknown theme {theme!r}; choose one of {', '.join(THEMES)}")
    c = THEMES[theme]
    width = PAD * 2 + CHAR_W * sum(w for _, w in COLS)
    cmd = f"kubectl get pods -n {namespace}"
    prompt = f"{user.lower()}@github:~$ "
    rows = [[h for h, _ in COLS]] + pods if pods else []
    height = 40 + PAD + LINE_H * (max(len(rows), 1) + 2) + PAD
    n = len(cmd)
    type_dur = round(n * 0.06, 2)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height}" viewBox="0 0 {width:.0f} {height}" role="img" aria-label="kubectl get pods: recent pull requests by {escape(user)}">',
        f'<rect width="100%" height="100%" rx="10" fill="{c["bg"]}"/>',
        f'<rect width="100%" height="32" rx="10" fill="{c["bar"]}"/><rect y="22" width="100%" height="10" fill="{c["bar"]}"/>',
        '<circle cx="18" cy="16" r="6" fill="#ff5f57"/><circle cx="38" cy="16" r="6" fill="#febc2e"/><circle cx="58" cy="16" r="6" fill="#28c840"/>',
        f'<text x="50%" y="21" text-anchor="middle" font-family="{FONT}" font-size="12" fill="{c["title"]}">{escape(namespace)} — zsh</text>',
        f'<g font-family="{FONT}" font-size="14" xml:space="preserve">',
    ]
    y = 40 + PAD + 14
    prompt_w = len(prompt) * CHAR_W
    cover_x = PAD + prompt_w
    out.append(f'<text x="{PAD}" y="{y}" fill="{c["prompt"]}">{escape(prompt)}</text>')
    out.append(f'<text x="{cover_x:.1f}" y="{y}" fill="{c["cmd"]}">{escape(cmd)}</text>')
    # typing effect: a background-coloured rect steps right one character at a time
    key_times = ";".join(f"{i / (n + 1):.4f}" for i in range(n + 1))
    values = ";".join(f"{cover_x + i * CHAR_W:.1f}" for i in range(n + 1))
    out.append(f'<rect x="{cover_x:.1f}" y="{y - 15}" width="{width - cover_x:.0f}" height="20" fill="{c["bg"]}">'
               f'<animate attributeName="x" dur="{type_dur}s" begin="0.4s" fill="freeze" calcMode="discrete" keyTimes="{key_times}" values="{values}"/></rect>')
    start = 0.4 + type_dur + 0.4
    if rows:
        for i, row in enumerate(rows):
            y += LINE_H
            x, cells = PAD, []
            for j, ((_, w), val) in enumerate(zip(COLS, row)):
                color = c["header"] if i == 0 else c.get(val, c["text"]) if j == 2 else c["name"] if j == 0 else c["text"]
                cells.append(f'<tspan x="{x:.1f}" fill="{color}">{escape(val)}</tspan>')
                x += w * CHAR_W
            out.append(f'<text y="{y}" opacity="0">{"".join(cells)}{_fade_in(start + i * 0.12)}</text>')
        start += len(rows) * 0.12
    else:
        y += LINE_H
        out.append(f'<text x="{PAD}" y="{y}" fill="{c["text"]}" opacity="0">No resources found in {escape(namespace)} namespace.{_fade_in(start)}</text>')
    y += LINE_H
    out.append(f'<text x="{PAD}" y="{y}" fill="{c["prompt"]}" opacity="0">{escape(prompt)}{_fade_in(start + 0.2, "0.1s")}</text>')
    out.append(f'<rect x="{cover_x:.1f}" y="{y - 14}" width="{CHAR_W:.1f}" height="18" fill="{c["cursor"]}" opacity="0">'
               f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.01;0.5;0.51" dur="1s" begin="{start + 0.2:.2f}s" repeatCount="indefinite"/></rect>')
    out.append("</g></svg>")
    return "\n".join(out)


def main():
    env = os.environ
    user = env["KPC_USERNAME"]
    out_path = env.get("KPC_OUTPUT") or "dist/kubectl-pods.svg"
    truthy = lambda v: v.strip().lower() == "true"  # noqa: E731
    items = fetch_prs(user, env.get("GITHUB_TOKEN", ""), truthy(env.get("KPC_INCLUDE_OWN_REPOS", "false")))
    prs = filter_prs(items, truthy(env.get("KPC_SHOW_CLOSED", "false")), int(env.get("KPC_MAX_PODS") or 8))
    now = datetime.now(timezone.utc)
    svg = render([to_pod(pr, now) for pr in prs], user, env.get("KPC_NAMESPACE") or "open-source",
                 env.get("KPC_THEME") or "tokyonight")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(svg)
    print(out_path)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, KeyError) as e:
        sys.exit(f"kubectl-pods-card: {e}")
