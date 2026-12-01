"""Assembles README.md around the generated graphics."""
from __future__ import annotations

from html import escape
from urllib.parse import quote

from .config import Config
from .github import PullRequest, Stats

CACHE_BUST = True

# Manually verified upstream landings whose GitHub PR remains CLOSED, not MERGED.
# Receipt: https://github.com/pyrefly-org/pyrefly/pull/5243#issuecomment-6701919366
# Commit authorship verified 2026-11-08; main ancestry rechecked after the
# repository transfer on 2026-11-14. Retain the old name for historical inputs.
# Do not infer acceptance from a closed PR or an import notification alone.
VERIFIED_IMPORTS = {
    ("meta/pyrefly", 5243): ("2026-11-07", "29adbaca3539e2e36f59ca2449198e139d4e9f54"),
    ("pyrefly-org/pyrefly", 5243): ("2026-11-07", "29adbaca3539e2e36f59ca2449198e139d4e9f54"),
}

COLOPHON = """Every graphic on this page is generated here, not borrowed from a third-party
badge service. `portrait.svg` is a photo pushed through a character ramp; the stat
block, the language bars and the year grid are drawn straight from the GitHub
GraphQL API by a scheduled action, once a day, committing only what changed.

They animate with SMIL from inside the SVG, because GitHub renders README images
with scripting disabled — and since nothing loads from anyone else's domain,
nothing here can rate-limit or go dark. The section headings are SVGs for the
same reason: GitHub strips CSS from READMEs, so an image is the only way to put
this page's own typeface on them.

Source is in this repo. Take it if you want it."""


def _pic(name: str, ver: dict[str, str], alt: str, *, width: str = "") -> str:
    """A theme-aware image pair.

    GitHub has supported <picture> + prefers-color-scheme in Markdown since
    2022, so this is the supported way to ship a dark and a light rendering.
    The ?v= is a cache-buster: the URL only changes when the drawing does,
    which is what nudges GitHub's image proxy to re-fetch on the day you ship.
    """
    def src(theme: str) -> str:
        v = ver.get(f"{name}-{theme}", "")
        return f"out/{name}-{theme}.svg" + (f"?v={v}" if v and CACHE_BUST else "")
    w = f' width="{width}"' if width else ""
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="{src("dark")}">\n'
        f'  <img alt="{alt}" src="{src("light")}"{w}>\n'
        "</picture>"
    )


def _title(value: str) -> str:
    value = escape(" ".join(value.split()))
    for character in ("\\", "[", "]", "|", "`", "*", "_"):
        value = value.replace(character, "\\" + character)
    return value


def contributions(prs: list[PullRequest], login: str) -> str:
    merged = sorted((pr for pr in prs if pr.state == "MERGED" and pr.merged_at),
                    key=lambda pr: pr.merged_at, reverse=True)
    ongoing = [pr for pr in prs if pr.state == "OPEN"]
    imported = [pr for pr in prs if pr.state == "CLOSED"
                and (pr.repository, pr.number) in VERIFIED_IMPORTS]
    closed = [pr for pr in prs if pr.state == "CLOSED"
              and (pr.repository, pr.number) not in VERIFIED_IMPORTS]

    def table(rows: list[PullRequest]) -> str:
        lines = ["| Project | Contribution | Status |", "| --- | --- | --- |"]
        for pr in rows:
            status = (f"Merged · {pr.merged_at[:10]}" if pr.merged_at
                      else "Draft" if pr.draft and pr.state == "OPEN"
                      else "Open" if pr.state == "OPEN" else "Closed without merge")
            if pr in imported:
                date, commit = VERIFIED_IMPORTS[(pr.repository, pr.number)]
                status = f"[Landed · {date}](https://github.com/{pr.repository}/commit/{commit})"
            lines.append(
                f"| [{pr.repository.split('/')[-1]}](https://github.com/{pr.repository}) "
                f"| [{_title(pr.title)} · #{pr.number}]({pr.url}) | {status} |"
            )
        return "\n".join(lines)

    parts = ["Contributions to public projects outside my own account, refreshed daily from GitHub."]
    if merged:
        parts.extend([f"**Merged upstream PRs · {len(merged)}**", table(merged)])
    if imported:
        parts.extend(["**Landed through upstream import**",
                      "Historical landings, manually verified against upstream commits. These receipts are not rechecked daily. GitHub records the PRs as closed rather than merged.",
                      table(imported)])
    if ongoing:
        parts.extend(["**In progress**", table(ongoing)])
    if closed:
        parts.append(f"<details>\n<summary>Closed without merging · {len(closed)}</summary>\n\n"
                     f"{table(closed)}\n\n</details>")
    if not prs:
        parts.append("No public upstream pull requests yet.")
    query = quote(f"is:pr author:{login} -user:{login}")
    parts.append(f"[Full contribution history](https://github.com/search?q={query}&type=pullrequests)")
    return "\n\n".join(parts)


def build(cfg: Config, s: Stats, ver: dict[str, str]) -> str:
    p: list[str] = []
    p.append("<!-- Generated by generate.py. Edit profile.toml, not this file. -->")
    p.append(f'<div align="center">\n\n{_pic("portrait", ver, f"{cfg.name or cfg.username}", width="460")}\n\n</div>')
    p.append(_pic("hero", ver, f"{s.total} contributions in the last year"))

    if cfg.links:
        p.append('<p align="center">' +
                 " &nbsp;·&nbsp; ".join(f'<a href="{l.url}">{l.label}</a>' for l in cfg.links) +
                 "</p>")

    if cfg.about:
        p.append(_pic("h-about", ver, "about"))
        p.append("\n\n".join(cfg.about))

    if cfg.stack:
        p.append(_pic("h-stack", ver, "stack"))
        p.append(_pic("stack", ver, ", ".join(cfg.stack)))

    if cfg.projects:
        p.append(_pic("h-projects", ver, "projects"))
        rows = []
        for pr in cfg.projects:
            name = f"**[{pr.name}]({pr.url})**" if pr.url else f"**{pr.name}**"
            head = f"{name} · {pr.meta}" if pr.meta else name
            rows.append(f"{head}  \n{pr.blurb}")
        p.append("\n\n".join(rows))

    if cfg.contributions:
        p.append(_pic("h-contributions", ver, "open source contributions"))
        p.append(contributions(s.pull_requests, cfg.username))

    p.append(_pic("h-stats", ver, "stats"))
    p.append(_pic("stats", ver, "language and repository stats"))
    p.append(_pic("heatmap", ver, f"{s.active_days} active days in the last year"))

    if cfg.colophon:
        p.append(_pic("h-colophon", ver, "about this page"))
        p.append(COLOPHON)

    return "\n\n".join(p) + "\n"
