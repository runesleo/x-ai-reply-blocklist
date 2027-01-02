#!/usr/bin/env python3
"""Stop pull requests from removing accounts without an appeal.

Usage: python3 scripts/check_removals.py BASE_REVISION

Compares the accounts in data/blocklist.json at BASE_REVISION with the working
tree, by user_id. In a GitHub Actions pull_request run, removing an account
passes only if the pull request has the `removal` label, or its description
links an appeal issue in this repository whose title starts with [申诉].
Elsewhere the script only lists removed accounts. Uses only the Python 3
standard library.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = "data/blocklist.json"
LABEL = "removal"
APPEAL_PREFIX = "[申诉]"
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


def linked_issue_numbers(body, repository):
    numbers = []
    own_url = re.escape(f"https://github.com/{repository}/issues/")
    for match in re.finditer(rf"(?<![\w/#])#([0-9]+)\b|{own_url}([0-9]+)\b", body):
        number = int(match.group(1) or match.group(2))
        if number not in numbers:
            numbers.append(number)
    return numbers[:MAX_LINKED_ISSUES]


def appeal_title(number, repository):
    """Return the issue title, or None if it cannot be read or is a pull request."""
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
    except (OSError, ValueError) as exc:
        print(f"Could not read issue #{number}: {exc}")
        return None
    if not isinstance(issue, dict) or "pull_request" in issue:
        return None
    return str(issue.get("title") or "")


def pull_request():
    if os.environ.get("GITHUB_EVENT_NAME") not in ("pull_request", "pull_request_target"):
        return None
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        return json.load(f)["pull_request"]


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    revision = sys.argv[1]
    try:
        before = base_accounts(revision)
        after = read_accounts((ROOT / DATA).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Cannot compare accounts: {exc}. Run python3 scripts/validate.py first.", file=sys.stderr)
        return 1

    removed = [(user_id, username) for user_id, username in before.items() if user_id not in after]
    if not removed:
        print(f"No accounts removed compared with {revision}.")
        return 0
    print(f"{len(removed)} account(s) removed compared with {revision}:")
    for user_id, username in removed:
        print(f"  @{username} ({user_id})")

    pr = pull_request()
    if pr is None:
        print(
            f"A pull request that removes accounts needs the `{LABEL}` label or a link to its "
            f"appeal issue ({APPEAL_PREFIX} …) in the description."
        )
        return 0

    labels = {label.get("name") for label in pr.get("labels") or [] if isinstance(label, dict)}
    if LABEL in labels:
        print(f"Allowed: the pull request has the `{LABEL}` label.")
        return 0
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    for number in linked_issue_numbers(pr.get("body") or "", repository):
        title = appeal_title(number, repository)
        if title is not None and title.strip().startswith(APPEAL_PREFIX):
            print(f"Allowed: the description links appeal issue #{number}.")
            return 0

    print(
        f"\nThis pull request removes accounts without an appeal. Link the appeal issue in the "
        f"description (for example `Closes #12`; its title must start with {APPEAL_PREFIX}), or ask "
        f"a maintainer to add the `{LABEL}` label. If the removal is a mistake, restore the "
        "accounts from the base branch."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
