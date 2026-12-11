"""Validate the PR title and the team's three-part Markdown description."""

import argparse
import json
import os
from pathlib import Path
import re
import unicodedata

TITLE_PATTERN = re.compile(
    r"(?:feat|fix|docs|test|ci|refactor|perf|build|chore|revert)"
    r"(?:\([a-z0-9][a-z0-9_-]*\))?!?: \S[^\r\n]*"
)
SECTIONS = ("1. Vấn đề", "2. Sửa", "3. Minh chứng")
PLACEHOLDERS = {"todo", "tbd", "n/a", "na", "none", "...", "…"}


def strip_comments(text):
    return re.sub(r"<!--.*?(?:-->|$)", "", text, flags=re.DOTALL)


def meaningful_content(text):
    """Comments, empty checkboxes and template markers are not evidence/content."""
    for line in text.splitlines():
        line = line.strip()
        if re.fullmatch(r"(?:`{3,}|~{3,}).*", line):
            continue
        line = re.sub(r"^(?:[-*+]\s+)?\[[ xX]\]\s*", "", line)
        line = line.strip(" \t-*#_`>.")
        if line and line.casefold() not in PLACEHOLDERS:
            return True
    return False


def validate_format(title, body):
    if not isinstance(title, str) or not TITLE_PATTERN.fullmatch(title) or len(title) > 100:
        raise ValueError("Title: use type(scope): summary or type: summary, max 100 characters")
    subject = title.split(": ", 1)[1]
    if subject != subject.strip() or subject.casefold() in PLACEHOLDERS:
        raise ValueError("Title: replace the placeholder with a specific summary")
    if not isinstance(body, str):
        raise ValueError("Description: all three required sections must have content")
    body = strip_comments(unicodedata.normalize("NFC", body.replace("\r\n", "\n")))
    sections = []
    fence = None
    for line in body.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            run, suffix = marker.groups()
            if fence is None:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip():
                fence = None
        heading = re.match(r"^##[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$", line) if fence is None else None
        if heading:
            sections.append((heading.group(1).strip(), []))
        elif sections:
            sections[-1][1].append(line)
    if [name.casefold() for name, _ in sections] != [name.casefold() for name in SECTIONS]:
        raise ValueError("Description: use exactly ## 1. Vấn đề, ## 2. Sửa, ## 3. Minh chứng in order")
    for name, lines in sections:
        if not meaningful_content("\n".join(lines)):
            raise ValueError(f"Description: section '{name}' needs real content, not a placeholder")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-path", default=os.environ.get("GITHUB_EVENT_PATH"))
    args = parser.parse_args()
    if not args.event_path:
        parser.error("Provide --event-path or GITHUB_EVENT_PATH")
    pr = json.loads(Path(args.event_path).read_text(encoding="utf-8"))["pull_request"]
    try:
        validate_format(pr.get("title"), pr.get("body"))
    except ValueError as exc:
        parser.exit(1, f"PR format failed: {exc}\n")
    print("PR format passed")
