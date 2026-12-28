#!/usr/bin/env python3
"""Regenerate every graphic and rewrite README.md.

    python generate.py            # live data, needs GITHUB_TOKEN
    python generate.py --demo     # sample data, no token needed
"""
from __future__ import annotations

import argparse
import sys
import urllib.request
from io import BytesIO
from urllib.parse import urlparse
from pathlib import Path

from build import github, graphics, portrait, readme
from build.config import ROOT, load
from build.headings import heading
from build.svgkit import THEMES, digest

OUT = ROOT / "out"

HEADINGS = {
    "h-about": "about",
    "h-stack": "stack",
    "h-projects": "projects",
    "h-contributions": "open source",
    "h-stats": "stats",
    "h-colophon": "about this page",
}


# Everything this script writes is committed and then read back by the next
# run, which may be on the other kind of machine: you regenerate on Windows,
# the scheduled action regenerates on Linux. Without these, write_text picks
# up the platform's locale encoding -- cp1252 here, UTF-8 there -- and the
# "·" in README.md comes back as a byte Linux cannot decode. Pin both ends.
TEXT = {"encoding": "utf-8"}
WRITE = {"encoding": "utf-8", "newline": "\n"}


def write(name: str, content: str, ver: dict[str, str], changed: list[str]) -> None:
    path = OUT / f"{name}.svg"
    ver[name] = digest(content)
    if path.exists() and path.read_text(**TEXT) == content:
        return
    path.write_text(content, **WRITE)
    changed.append(path.name)


def sample_avatar(url: str, cfg):
    """Fetch only the public GitHub avatar; never forward the API token."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "avatars.githubusercontent.com":
        raise ValueError("unexpected GitHub avatar URL")
    request = urllib.request.Request(
        url, headers={"User-Agent": "profile-readme-builder", "Cache-Control": "no-cache"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        final = urlparse(response.geturl())
        if final.scheme != "https" or final.hostname != "avatars.githubusercontent.com":
            raise ValueError("unexpected avatar redirect")
        data = response.read(5_000_001)
    if not data or len(data) > 5_000_000:
        raise ValueError("empty or oversized GitHub avatar")
    return portrait.sample(BytesIO(data), cfg.portrait_cols,
                           gamma=cfg.portrait_gamma, vignette=cfg.portrait_vignette,
                           local=cfg.portrait_local)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="build with sample data")
    ap.add_argument("--token", default=None)
    args = ap.parse_args()

    cfg = load()
    OUT.mkdir(exist_ok=True)

    s = github.demo(cfg.username) if args.demo else github.fetch(
        cfg.username, token=args.token, exclude=cfg.exclude_langs)
    if not cfg.name:
        cfg.name = s.name

    ver: dict[str, str] = {}
    changed: list[str] = []

    lum = None
    if cfg.sync_github_avatar and not args.demo:
        try:
            lum = sample_avatar(s.avatar_url, cfg)
        except (OSError, ValueError) as error:
            print(f"! GitHub avatar could not be loaded ({error}); keeping the last portrait",
                  file=sys.stderr)
    # Demo builds stay fully offline. On a transient live fetch error, keep
    # the last generated image instead of reverting to the older local photo.
    existing = all((OUT / f"portrait-{theme.name}.svg").exists() for theme in THEMES)
    if lum is None and (args.demo or not cfg.sync_github_avatar or not existing):
        if cfg.photo_path.exists():
            lum = portrait.sample(cfg.photo_path, cfg.portrait_cols,
                                  gamma=cfg.portrait_gamma, vignette=cfg.portrait_vignette,
                                  local=cfg.portrait_local)
        else:
            print(f"! no photo at {cfg.photo_path} -- skipping the portrait", file=sys.stderr)

    for theme in THEMES:
        t = theme.name
        if lum is not None:
            write(f"portrait-{t}",
                  portrait.render(lum, theme, width=cfg.portrait_width, ramp=cfg.portrait_ramp,
                                  polarity=cfg.portrait_polarity, weight=cfg.portrait_weight,
                                  scatter=cfg.portrait_scatter, grain=cfg.portrait_grain,
                                  duration=cfg.portrait_duration,
                                  alt=cfg.name or cfg.username),
                  ver, changed)
        elif (path := OUT / f"portrait-{t}.svg").exists():
            ver[f"portrait-{t}"] = digest(path.read_text(**TEXT))
        write(f"hero-{t}", graphics.hero(s, theme), ver, changed)
        write(f"stats-{t}", graphics.stats_panel(s, theme), ver, changed)
        write(f"heatmap-{t}", graphics.heatmap(s, theme), ver, changed)
        if cfg.stack:
            write(f"stack-{t}", graphics.stack_row(cfg.stack, theme), ver, changed)
        for key, label in HEADINGS.items():
            write(f"{key}-{t}", heading(label, theme), ver, changed)

    md = readme.build(cfg, s, ver)
    rp = ROOT / "README.md"
    if not rp.exists() or rp.read_text(**TEXT) != md:
        rp.write_text(md, **WRITE)
        changed.append("README.md")

    print(f"{s.total} contributions · {s.active_days}/{s.span} active days · "
          f"streak {s.current_streak} (best {s.longest_streak})")
    print(f"{len(changed)} file(s) changed" + (": " + ", ".join(changed[:8]) if changed else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
