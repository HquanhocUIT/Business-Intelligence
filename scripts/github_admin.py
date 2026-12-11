"""Inspect and configure this repository using Git Credential Manager; never print tokens."""

import argparse
import base64
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import urllib.error
import urllib.request

REPO = "HquanhocUIT/Business-Intelligence"
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def github_token():
    credentials = subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        text=True, capture_output=True, check=True,
    )
    fields = dict(line.split("=", 1) for line in credentials.stdout.splitlines() if "=" in line)
    token = fields.get("password")
    if not token:
        raise RuntimeError("Git Credential Manager did not return a GitHub credential")
    return token


def api(method, path, payload=None):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": "Bearer " + github_token(),
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                 "Content-Type": "application/json", "User-Agent": "BI-Superstore-setup"},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        # GitHub error response contains no request credentials.
        raise RuntimeError(f"GitHub HTTP {exc.code}: {exc.read().decode()}") from None


def inspect():
    user = api("GET", "/user")
    repo = api("GET", "/repos/" + REPO)
    print(json.dumps({"login": user["login"], "name": user.get("name"),
                      "id": user["id"], "email": user.get("email"),
                      "owner": repo["owner"]["login"], "owner_type": repo["owner"]["type"],
                      "private": repo["private"], "default_branch": repo["default_branch"],
                      "permissions": repo.get("permissions")}, indent=2))
    print("branches:", json.dumps(api("GET", f"/repos/{REPO}/branches")))
    print("rulesets:", json.dumps(api("GET", f"/repos/{REPO}/rulesets")))
    print("collaborators:", json.dumps([
        {"login": u["login"], "role": u.get("role_name"), "permissions": u.get("permissions")}
        for u in api("GET", f"/repos/{REPO}/collaborators")
    ]))


def configure():
    user = api("GET", "/user")
    if user["login"].lower() != "hquanhocuit":
        raise RuntimeError("Only the repository owner should apply this configuration")
    # Branch protection has NO admin bypass: all required checks and a PR remain mandatory.
    for branch in ["dev", "main"]:
        payload = json.loads((ROOT / f".github/protection/{branch}.json").read_text())
        api("PUT", f"/repos/{REPO}/branches/{branch}/protection", payload)
        print(f"Configured required PR/checks on {branch}")
    # Exempt only the named owner from this separate main-update restriction.
    # Exemption never applies to the PR/check requirements in branch protection.
    payload = json.loads((ROOT / ".github/protection/main-owner.json").read_text())
    existing = api("GET", f"/repos/{REPO}/rulesets")
    matches = [rule for rule in existing if rule["name"] == payload["name"]]
    if matches:
        api("PUT", f"/repos/{REPO}/rulesets/{matches[0]['id']}", payload)
    else:
        api("POST", f"/repos/{REPO}/rulesets", payload)
    print("Restricted main updates to HquanhocUIT; required PR/checks still apply")
    api("PATCH", f"/repos/{REPO}", {"default_branch": "main",
        "delete_branch_on_merge": False, "allow_auto_merge": False})


def verify():
    for branch in ["dev", "main"]:
        result = api("GET", f"/repos/{REPO}/branches/{branch}/protection")
        print(branch, json.dumps(result, indent=2))
    print("main rules:", json.dumps(api("GET", f"/repos/{REPO}/rules/branches/main"), indent=2))


def action_pins():
    for repo, tag in [("actions/checkout", "v6"), ("actions/setup-python", "v6")]:
        commit = api("GET", f"/repos/{repo}/commits/{tag}")
        print(f"{repo}@{tag}: {commit['sha']}")


def ci_status():
    runs = api("GET", f"/repos/{REPO}/actions/runs?per_page=10")
    for run in runs["workflow_runs"]:
        print(json.dumps({key: run.get(key) for key in ["id", "name", "event",
            "head_branch", "status", "conclusion", "html_url"]}))


def probe_create():
    """Create two temporary draft PRs to verify allowed and forbidden routing."""
    state_path = ROOT / ".git/ci-probe.json"
    if state_path.exists():
        raise RuntimeError("A probe already exists; inspect or clean it up first")
    branch = "ci/verify-setup"
    sha = api("GET", f"/repos/{REPO}/git/ref/heads/dev")["object"]["sha"]
    api("POST", f"/repos/{REPO}/git/refs", {"ref": "refs/heads/" + branch, "sha": sha})
    state = {"branch": branch, "pulls": []}
    state_path.write_text(json.dumps(state))
    api("PUT", f"/repos/{REPO}/contents/docs/ci-probe.txt", {
        "branch": branch, "message": "test: verify CI and PR routing without merging",
        "content": base64.b64encode(b"Temporary CI probe. This branch will not be merged.\n").decode(),
    })
    for base in ["dev", "main"]:
        result = api("POST", f"/repos/{REPO}/pulls", {
            "title": f"CI verification: temporary PR to {base} (do not merge)",
            "head": branch, "base": base, "draft": True,
            "body": "Temporary validation of CI and branch routing. Will be closed without merging.",
        })
        state["pulls"].append(result["number"])
        state_path.write_text(json.dumps(state))
        print(result["html_url"])


def probe_status():
    state = json.loads((ROOT / ".git/ci-probe.json").read_text())
    for number in state["pulls"]:
        pr = api("GET", f"/repos/{REPO}/pulls/{number}")
        print(json.dumps({"pr": number, "base": pr["base"]["ref"],
                          "mergeable_state": pr["mergeable_state"], "draft": pr["draft"]}))
        runs = api("GET", f"/repos/{REPO}/actions/runs?event=pull_request&per_page=30")
        for run in runs["workflow_runs"]:
            if run["name"] == "PR routing policy" and any(p["number"] == number for p in run["pull_requests"]):
                print("policy", run["id"], run["status"], run["conclusion"])
        checks = api("GET", f"/repos/{REPO}/commits/{pr['head']['sha']}/check-runs")
        print("head checks:", json.dumps([{k: c.get(k) for k in ["name", "status", "conclusion"]}
                                         for c in checks["check_runs"]]))
    ci_status()


def probe_cleanup():
    state_path = ROOT / ".git/ci-probe.json"
    state = json.loads(state_path.read_text())
    for number in state["pulls"]:
        api("PATCH", f"/repos/{REPO}/pulls/{number}", {"state": "closed"})
        print(f"Closed temporary PR #{number} without merging")
    api("DELETE", f"/repos/{REPO}/git/refs/heads/{state['branch']}")
    state_path.unlink()
    print("Deleted temporary probe branch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {"inspect": inspect, "configure": configure, "verify": verify,
               "action-pins": action_pins, "ci-status": ci_status,
               "probe-create": probe_create, "probe-status": probe_status,
               "probe-cleanup": probe_cleanup}
    parser.add_argument("action", choices=actions)
    args = parser.parse_args()
    actions[args.action]()
