#!/usr/bin/env python3
"""Stop pull requests from removing accounts without an appeal.

Usage: python3 scripts/check_removals.py BASE_REVISION

Compares the accounts in data/blocklist.json at BASE_REVISION with the working
tree, by user_id. In a GitHub Actions pull_request run, removing accounts
passes only if the pull request has the `removal` label, or its description
links open appeal issues in this repository whose titles start with [申诉] and
name every removed account by username or user_id. Elsewhere the script only
lists removed accounts. Uses only the Python 3 standard library.
"""

import http.client
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = "data/blocklist.json"
LABEL = "removal"
APPEAL_PREFIXES = ("[申诉]", "【申诉】")
MAX_LINKED_ISSUES = 20


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)


def read_accounts(text):
    """Return {user_id: username} in file order."""
    accounts = json.loads(text)["accounts"]
    return {
        account["user_id"]: account.get("username")
        for account in accounts
        if isinstance(account, dict) and isinstance(account.get("user_id"), str)
    }


def base_accounts(revision):
    if git("rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}").returncode != 0:
        raise ValueError(f"unknown git revision {revision!r}")
    if git("cat-file", "-e", f"{revision}:{DATA}").returncode != 0:
        return {}
    return read_accounts(git("show", f"{revision}:{DATA}").stdout.decode("utf-8"))


def pull_request():
    """Return the pull request of a pull_request run, or None outside one."""
    if os.environ.get("GITHUB_EVENT_NAME") not in ("pull_request", "pull_request_target"):
        return None
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        pr = json.load(f).get("pull_request")
    if not isinstance(pr, dict):
        raise ValueError("the event has no pull request")
    return pr


def linked_issue_numbers(body, repository):
    # Template comments contain example references such as `Closes #12`. GitHub also
    # hides everything after an unclosed comment.
    body = re.sub(r"<!--.*?(?:-->|\Z)", "", body, flags=re.DOTALL)
    own_url = re.escape(f"https://github.com/{repository}/issues/")
    numbers = []
    for match in re.finditer(rf"(?<![\w/#])#([0-9]+)\b|{own_url}([0-9]+)\b", body, re.IGNORECASE):
        number = int(match.group(1) or match.group(2))
        if number not in numbers:
            numbers.append(number)
    return numbers[:MAX_LINKED_ISSUES]


def fetch_issue(number, repository):
    """Return the issue as a dict, or None if it cannot be read or is a pull request."""
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    request = urllib.request.Request(
        f"{api}/repos/{repository}/issues/{number}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "x-ai-reply-blocklist"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            issue = json.load(response)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        print(f"Could not read issue #{number}: {exc}")
        return None
    if not isinstance(issue, dict) or "pull_request" in issue:
        return None
    return issue


def appeal_names(issue):
    """Lower-cased words in the title of an open appeal issue; empty for anything else."""
    title = str(issue.get("title") or "").strip()
    if issue.get("state") != "open" or not title.startswith(APPEAL_PREFIXES):
        return set()
    return {word.lower() for word in re.findall(r"[A-Za-z0-9_]+", title)}


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    revision = sys.argv[1]
    try:
        before = base_accounts(revision)
        after = read_accounts((ROOT / DATA).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"Cannot compare accounts: {exc}. Run python3 scripts/validate.py first.", file=sys.stderr)
        return 1

    removed = [(user_id, username) for user_id, username in before.items() if user_id not in after]
    if not removed:
        print(f"No accounts removed compared with {revision}.")
        return 0
    print(f"{len(removed)} account(s) removed compared with {revision}:")
    for user_id, username in removed:
        print(f"  @{username} ({user_id})")

    try:
        pr = pull_request()
    except (OSError, ValueError, KeyError, AttributeError, RecursionError) as exc:
        print(f"Cannot read the pull request event: {exc}")
        return 1
    if pr is None:
        print(
            f"A pull request that removes accounts needs the `{LABEL}` label, or links to open "
            f"appeal issues ({APPEAL_PREFIXES[0]} …) that name each removed account."
        )
        return 0

    labels = pr.get("labels") if isinstance(pr.get("labels"), list) else []
    if LABEL in {label.get("name") for label in labels if isinstance(label, dict)}:
        print(f"Allowed: the pull request has the `{LABEL}` label.")
        return 0

    body = pr.get("body") if isinstance(pr.get("body"), str) else ""
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    appeals, named = [], set()
    for number in linked_issue_numbers(body, repository):
        issue = fetch_issue(number, repository)
        names = appeal_names(issue) if issue else set()
        if names:
            appeals.append(f"#{number}")
            named |= names
    unnamed = [
        (user_id, username)
        for user_id, username in removed
        if user_id not in named and str(username).lower() not in named
    ]
    if appeals and not unnamed:
        print(f"Allowed: appeal issue(s) {', '.join(appeals)} name every removed account.")
        return 0
    if appeals:
        missing = ", ".join(f"@{username} ({user_id})" for user_id, username in unnamed)
        print(f"Appeal issue(s) {', '.join(appeals)} do not name: {missing}")

    print(
        "\nThis pull request removes accounts without a matching appeal. Link the open appeal "
        f"issue for each removed account in the description (for example `Closes #12`; its title "
        f"must start with {APPEAL_PREFIXES[0]} and name the account, as in the appeal template), "
        f"or ask a maintainer to add the `{LABEL}` label. If the removal is a mistake, restore "
        "the accounts from the base branch."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
