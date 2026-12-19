#!/usr/bin/env python3
"""Updates the Latest Public Projects section in README.md using GitHub's API."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "cadubarbosabr")
LIMIT = int(os.environ.get("LATEST_LIMIT", "6"))
START_MARKER = "<!-- LATEST-REPOS:START -->"
END_MARKER = "<!-- LATEST-REPOS:END -->"
README_PATH = Path("README.md")


def fetch_repos(username: str) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?type=owner&sort=pushed&per_page=30"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{username}-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def format_date(iso_str: str) -> str:
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt.strftime("%Y-%m-%d")


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def build_table(repos: list[dict]) -> str:
    filtered = [
        r
        for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and not r.get("private")
        and r.get("name", "").lower() != USERNAME.lower()
    ]
    filtered.sort(key=lambda r: r.get("pushed_at", ""), reverse=True)
    top = filtered[:LIMIT]

    lines = [
        "| Project | What it does | Stack | Live | Updated |",
        "| :--- | :--- | :--- | :---: | :---: |",
    ]

    for r in top:
        name = r["name"]
        url = r["html_url"]
        desc = escape_cell(r.get("description") or "—")
        if len(desc) > 160:
            desc = desc[:157].rsplit(" ", 1)[0].rstrip(",;:") + "..."
        lang = r.get("language") or "Docs"
        homepage = (r.get("homepage") or "").strip()
        live = f"[Demo]({homepage})" if homepage else "—"
        updated = format_date(r["pushed_at"])
        lines.append(f"| **[{name}]({url})** | {desc} | `{lang}` | {live} | `{updated}` |")

    lines.append("")
    lines.append(
        "<sub>Auto-updated daily from GitHub API based on latest push activity (excludes forks, archived repos, and this profile README).</sub>"
    )
    return "\n".join(lines)


def main() -> int:
    readme = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in readme or END_MARKER not in readme:
        raise RuntimeError(f"Markers {START_MARKER} / {END_MARKER} not found in README.md")

    repos = fetch_repos(USERNAME)
    block = f"{START_MARKER}\n{build_table(repos)}\n{END_MARKER}"
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    updated = pattern.sub(block, readme, count=1)

    if updated != readme:
        README_PATH.write_text(updated, encoding="utf-8")
        print("README.md updated with latest repositories.")
    else:
        print("README.md already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
