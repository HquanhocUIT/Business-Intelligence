"""Enforce feature -> dev -> main using the GitHub PR event, without API writes."""

import json
import os
from pathlib import Path

REPOSITORY = "HquanhocUIT/Business-Intelligence"
OWNER = "HquanhocUIT"


def validate_pr(pr):
    base = pr["base"]["ref"]
    head = pr["head"]["ref"]
    head_repo = (pr["head"].get("repo") or {}).get("full_name", "")
    base_repo = pr["base"]["repo"]["full_name"]
    author = pr["user"]["login"]
    if base_repo.lower() != REPOSITORY.lower():
        raise ValueError("Unexpected target repository")
    if base == "main":
        if head != "dev" or head_repo.lower() != REPOSITORY.lower():
            raise ValueError("main only accepts the dev branch from this repository")
        if author.lower() != OWNER.lower():
            raise ValueError("Only HquanhocUIT opens the release PR dev -> main")
    elif base == "dev":
        if head == "main":
            raise ValueError("main -> dev PRs are not part of the team workflow")
        if head == "dev" and head_repo.lower() == REPOSITORY.lower():
            raise ValueError("A branch cannot be merged into itself")
    else:
        raise ValueError("Team PRs must target dev or main")


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    validate_pr(event["pull_request"])
    print("PR policy passed")
