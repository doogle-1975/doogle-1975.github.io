#!/usr/bin/env python3
"""Check staged or committed blog content without printing matched values."""

import argparse
import html
import re
import subprocess
from urllib.parse import unquote

PUBLIC_NAMES = {"doogle-1975", "doogle"}
PUBLIC_EMAIL = "101008927+doogle-1975@users.noreply.github.com"
GITHUB_COMMITTER = ("GitHub", "noreply@github.com")
EMAIL = re.compile(r"[\w.+-]+@(?:[a-z0-9-]+\.)+[a-z]{2,}", re.I)
PERSONAL_PATH = re.compile(r"(?:/home/|/Users/|[a-z]:\\Users\\)[\w.-]+", re.I)
AUTHOR_SEARCH = re.compile(r"lore\.kernel\.org/\S*\?[\w=&%:+./-]*q=(?:f|from):", re.I)
SIGN_OFF = re.compile(r"^Signed-off-by:", re.I | re.M)


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def check_identity(name, email, where, problems, committer=False):
    public_identity = name in PUBLIC_NAMES and email == PUBLIC_EMAIL
    service_committer = committer and (name, email) == GITHUB_COMMITTER
    if not (public_identity or service_committer):
        problems.add(f"{where}: use the public Git identity configured in README.md")


def check_text(text, where, problems):
    for number, line in enumerate(text.splitlines(), 1):
        line = unquote(html.unescape(line))
        if any(match.group().lower() not in {PUBLIC_EMAIL, GITHUB_COMMITTER[1]} for match in EMAIL.finditer(line)):
            problems.add(f"{where}:{number}: email address")
        if PERSONAL_PATH.search(line):
            problems.add(f"{where}:{number}: absolute home path")
        if AUTHOR_SEARCH.search(line):
            problems.add(f"{where}:{number}: author-specific email archive search")


def check_blobs(entries, seen, problems):
    for path, oid in entries:
        if oid in seen:
            continue
        seen.add(oid)
        blob = git("cat-file", "blob", oid)
        if b"\0" not in blob:
            check_text(blob.decode("utf-8", errors="replace"), path, problems)


def staged_blobs():
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            mode, oid, stage = metadata.decode().split()
            if stage == "0" and mode != "160000":
                yield path.decode(), oid


def commit_blobs(commit):
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            _, kind, oid = metadata.decode().split()
            if kind == "blob":
                yield path.decode(), oid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("revisions", nargs="*")
    args = parser.parse_args()
    problems = set()
    seen = set()
    if args.staged:
        for role in ("AUTHOR", "COMMITTER"):
            ident = git("var", f"GIT_{role}_IDENT").decode()
            name, email_and_date = ident.split(" <", 1)
            email = email_and_date.split(">", 1)[0]
            check_identity(name, email, role, problems)
        check_blobs(staged_blobs(), seen, problems)
    else:
        revisions = args.revisions or ["HEAD"]
        for commit in git("rev-list", "--end-of-options", *revisions, "--").decode().splitlines():
            parts = git("show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", commit)
            author, author_email, committer, committer_email, message = parts.decode().split("\0", 4)
            check_identity(author, author_email, f"{commit[:12]} author", problems)
            check_identity(committer, committer_email, f"{commit[:12]} committer", problems, committer=True)
            check_text(message, f"{commit[:12]} message", problems)
            if SIGN_OFF.search(message):
                problems.add(f"{commit[:12]} message: Signed-off-by trailer")
            check_blobs(commit_blobs(commit), seen, problems)
    for problem in sorted(problems):
        print(problem)
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
