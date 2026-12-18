#!/usr/bin/env python3
"""Check that every internal reference names the same release.

Callers pin a release by SHA with the version in a comment:
`uses: scify/.github/.github/workflows/<name>.yml@<sha> # v0.3.0`. The docs,
templates and comments of this repository show that form, and also link the
release in `?ref=vX.Y.Z` and raw.githubusercontent.com URLs. After a release,
one commit on main moves all of them to the new release.

This script fails when:
  - a `uses:` reference has no `# vX.Y.Z` comment, or a ref that is neither a
    full SHA nor the placeholder `<commit-sha>`;
  - the references use more than one ref, or more than one version;
  - a `?ref=` or raw URL names another version;
  - the ref is a SHA and it is not the commit of the tag (`refs/tags/vX^{}`).

The placeholder `<commit-sha>` is valid only before the tag exists. The ref
`my-branch` is valid: the docs use it to show how to test an unreleased branch.

Usage: python3 scripts/check-internal-refs.py
"""
import pathlib
import re
import subprocess
import sys

REPO = "https://github.com/scify/.github"
SKIP = {"fixtures"}
BRANCH_EXAMPLE = "my-branch"
USES = re.compile(r"scify/\.github/\.github/(?:workflows|actions)/[\w./-]+@(\S+?)`?(?:\s+#\s+(v\d+\.\d+\.\d+))?(?=[\s`|)]|$)")
LINKS = re.compile(r"\?ref=(v[\d.]+)|raw\.githubusercontent\.com/scify/\.github/(v[\d.]+)/")
SHA = re.compile(r"[0-9a-f]{40}")

refs, versions, problems = {}, {}, []
tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")
for path in map(pathlib.Path, filter(None, tracked)):
    if SKIP & set(path.parts) or path.suffix not in {".md", ".yml", ".yaml"}:
        continue
    for number, line in enumerate(path.read_text().splitlines(), 1):
        where = f"{path}:{number}"
        for ref, version in USES.findall(line):
            if ref == BRANCH_EXAMPLE:
                continue
            if ref != "<commit-sha>" and not SHA.fullmatch(ref):
                problems.append(f"{where}: `@{ref}` is not a full SHA or `<commit-sha>`")
            if not version:
                problems.append(f"{where}: `@{ref}` has no `# vX.Y.Z` comment")
                continue
            refs.setdefault(ref, where)
            versions.setdefault(version, where)
        for groups in LINKS.findall(line):
            versions.setdefault(groups[0] or groups[1], where)

for name, seen in (("refs", refs), ("versions", versions)):
    if len(seen) > 1:
        problems.append(f"more than one of the {name}: " + ", ".join(f"{key} ({where})" for key, where in seen.items()))

if len(refs) == 1 and len(versions) == 1:
    (ref,), (version,) = refs, versions
    tag = subprocess.run(["git", "ls-remote", REPO, f"refs/tags/{version}^{{}}"],
                         capture_output=True, text=True, check=True).stdout.split()
    if ref == "<commit-sha>":
        if tag:
            problems.append(f"{version} is tagged at {tag[0]}: replace `<commit-sha>` with it")
    elif not tag:
        problems.append(f"{version} has no tag, so `@{ref}` cannot be its commit")
    elif tag[0] != ref:
        problems.append(f"`@{ref}` is not the commit of {version} ({tag[0]})")
    print(f"found  every internal reference: @{ref} # {version}")

for problem in problems:
    print(f"::error::{problem}")
sys.exit(1 if problems else 0)
