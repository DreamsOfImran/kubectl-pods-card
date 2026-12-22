<h1 align="center">kubectl get pods · README card</h1>

<p align="center">
  Your open source pull requests, running as pods in an animated terminal on your GitHub profile.
</p>

<p align="center">
  <a href="https://github.com/DreamsOfImran/kubectl-pods-card/actions/workflows/ci.yml"><img src="https://github.com/DreamsOfImran/kubectl-pods-card/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/marketplace/actions/kubectl-get-pods-readme-card"><img src="https://img.shields.io/badge/Marketplace-kubectl%20pods%20card-2088FF?logo=githubactions&logoColor=white" alt="Marketplace" /></a>
  <img src="https://img.shields.io/github/license/DreamsOfImran/kubectl-pods-card" alt="MIT licence" />
  <img src="https://img.shields.io/github/stars/DreamsOfImran/kubectl-pods-card?style=social" alt="Stars" />
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/DreamsOfImran/DreamsOfImran/output-kubectl/kubectl-pods.svg" alt="Live demo: kubectl get pods card" />
  <br />
  <sub>Live from <a href="https://github.com/DreamsOfImran">@DreamsOfImran</a>'s profile, refreshed every 6 hours.</sub>
</p>

## How pull requests become pods

| Column | Meaning |
|---|---|
| **NAME** | `<repo>-<PR number>-<short hash>` |
| **READY** | `1/1` while open, `0/1` once finished |
| **STATUS** | 🟢 `Running` = open · 🔵 `Completed` = merged · 🔴 `Error` = closed without merging (hidden unless `show_closed: true`) |
| **RESTARTS** | number of comments on the PR |
| **AGE** | time since the PR was opened, in kubectl style (`5h`, `12d`) |

Only **public** pull requests are ever shown, so private work stays private.

## Quick start

**1. Add the workflow.** In your profile repo (`github.com/<you>/<you>`), create `.github/workflows/kubectl-pods.yml`:

```yaml
name: Generate kubectl pods card

on:
  schedule:
    - cron: "15 */6 * * *" # every 6 hours
  workflow_dispatch:

permissions:
  contents: write

jobs:
  generate:
    runs-on: ubuntu-latest
    steps:
      - uses: DreamsOfImran/kubectl-pods-card@v1
        with:
          output: dist/kubectl-pods.svg

      - uses: crazy-max/ghaction-github-pages@v5
        with:
          target_branch: output-kubectl
          build_dir: dist
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

**2. Run it once.** Actions tab → *Generate kubectl pods card* → *Run workflow*.

**3. Add it to your README** (replace `<you>`):

```html
<img src="https://raw.githubusercontent.com/<you>/<you>/output-kubectl/kubectl-pods.svg" alt="kubectl get pods" />
```

## Inputs

| Input | Default | Description |
|---|---|---|
| `username` | repository owner | GitHub user whose public PRs are shown |
| `output` | `dist/kubectl-pods.svg` | Where the SVG is written |
| `namespace` | `open-source` | Text after `-n` in the command and window title |
| `max_pods` | `8` | How many PRs to show |
| `include_own_repos` | `false` | Also show PRs to your own repositories |
| `show_closed` | `false` | Also show closed, unmerged PRs as `Error` pods |
| `theme` | `tokyonight` | `tokyonight`, `github-dark` or `github-light` |
| `token` | `github.token` | Token for the search API; no personal token needed |

Output: `path`, the path of the written SVG.

## Themes

| `tokyonight` | `github-dark` | `github-light` |
|:-:|:-:|:-:|
| <img src="docs/theme-tokyonight.svg" width="280" /> | <img src="docs/theme-github-dark.svg" width="280" /> | <img src="docs/theme-github-light.svg" width="280" /> |

Want it to follow the visitor's GitHub theme? Generate two files (two steps with different `theme` and `output`) and use `<picture>` with `prefers-color-scheme`.

## FAQ

**Will my private repositories show up?** No. The search always includes `is:public`, whatever the token can see.

**Why is my card empty?** It shows `No resources found in <namespace> namespace.` until you have a public PR to someone else's repo. Set `include_own_repos: true` to count your own repos too.

**How often does it update?** Whenever the workflow runs. The example runs every 6 hours; change the `cron` line to suit.

**Does it need a personal access token?** No. The built-in `GITHUB_TOKEN` is enough.

## Contributing

Issues and pull requests are welcome. Run the tests with `python3 -m unittest discover -s tests -v` (Python 3 standard library only).

---

<p align="center">If this made your profile more fun, please ⭐ the repo so others can find it.</p>
