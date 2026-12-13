"""Refresh the "Recently shipped" list in README.md from the latest commits in Kinvecta's public repos."""
import datetime
import json
import os
import re
import urllib.request

ORG = "Kinvecta"
MAX_ROWS = 5
START, END = "<!-- ACTIVITY:START -->", "<!-- ACTIVITY:END -->"


def get(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-refresh"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def clean(text, limit=80):
    text = re.sub(r"\s+", " ", re.sub(r"[\[\]<>|`*_]", "", text)).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def main():
    repos = get(f"https://api.github.com/orgs/{ORG}/repos?type=public&sort=pushed&per_page=20")
    rows = []
    for repo in repos:
        if repo["fork"] or repo["archived"] or repo["private"]:
            continue
        for c in get(f"https://api.github.com/repos/{ORG}/{repo['name']}/commits?per_page=5"):
            msg = c["commit"]["message"].splitlines()[0]
            if msg.lower().startswith("merge"):
                continue
            rows.append((c["commit"]["committer"]["date"], repo["name"], clean(msg), c["html_url"]))
            break
    rows.sort(reverse=True)
    lines = []
    for date, name, msg, url in rows[:MAX_ROWS]:
        day = datetime.datetime.fromisoformat(date.replace("Z", "+00:00")).strftime("%b %d, %Y").replace(" 0", " ")
        lines.append(f"- **[{name}](https://github.com/{ORG}/{name})** · [{msg}]({url}) <sub>· {day}</sub>")
    if not lines:
        return
    readme = open("README.md", encoding="utf-8").read()
    block = f"{START}\n" + "\n".join(lines) + f"\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), block, readme, flags=re.S)
    if new != readme:
        open("README.md", "w", encoding="utf-8").write(new)
        print("README updated")
    else:
        print("No change")


if __name__ == "__main__":
    main()
