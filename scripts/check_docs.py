#!/usr/bin/env python3
"""Structural checks for this documentation repository.

Runs in CI on every push and pull request. It verifies:

  1. LICENSE exists at the repository root.
  2. Every relative link in README.md and docs/*.md points at a file that exists.
  3. Every in-page anchor (#some-heading) matches a heading in the same file.
  4. README.md contains the required sections, in the required order.

Exits non-zero with a list of problems, so a broken link or a missing
section fails the build instead of shipping.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED_SECTIONS = ["Contributing", "License"]

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)


def slug(heading):
    """Approximate GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = heading.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def strip_code(text):
    """Links inside fenced code blocks are examples, not links to check."""
    return FENCE_RE.sub("", text)


def markdown_files():
    files = ["README.md"]
    docs = os.path.join(ROOT, "docs")
    if os.path.isdir(docs):
        for name in sorted(os.listdir(docs)):
            if name.endswith(".md"):
                files.append(os.path.join("docs", name))
    return files


def check_relative_links(problems):
    for rel in markdown_files():
        path = os.path.join(ROOT, rel)
        text = strip_code(read(path))
        for target in LINK_RE.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE) or target.startswith("//"):
                continue  # external URL, not this script's job
            file_part, _, anchor = target.partition("#")
            if file_part:
                resolved = os.path.normpath(os.path.join(os.path.dirname(path), file_part))
                if not os.path.exists(resolved):
                    problems.append(f"{rel}: link target does not exist: {target}")
                    continue
                target_path, target_rel = resolved, os.path.relpath(resolved, ROOT)
            else:
                target_path, target_rel = path, rel
            if anchor and target_path.endswith(".md"):
                anchors = {slug(text) for _, text in HEADING_RE.findall(read(target_path))}
                if anchor not in anchors:
                    problems.append(f"{rel}: anchor has no matching heading: {target_rel}#{anchor}")


def check_license(problems):
    if not any(os.path.exists(os.path.join(ROOT, n)) for n in ("LICENSE", "LICENSE.md", "COPYING")):
        problems.append("no LICENSE file at the repository root")


def check_sections(problems):
    headings = [h.strip() for _, h in HEADING_RE.findall(strip_code(read(os.path.join(ROOT, "README.md"))))]
    positions = []
    for section in REQUIRED_SECTIONS:
        matches = [i for i, h in enumerate(headings) if h.lower().startswith(section.lower())]
        if not matches:
            problems.append(f"README.md: missing required section: ## {section}")
        else:
            positions.append(matches[-1])
    if len(positions) == len(REQUIRED_SECTIONS) and positions != sorted(positions):
        problems.append("README.md: sections are out of order: " + " -> ".join(REQUIRED_SECTIONS))


def main():
    problems = []
    check_license(problems)
    check_sections(problems)
    check_relative_links(problems)
    if problems:
        print("Documentation checks failed:\n")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("Documentation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
