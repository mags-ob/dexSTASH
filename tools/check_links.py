"""Checks that every relative link in the repository's Markdown files points at a file that exists.

    python tools/check_links.py            # every .md file git tracks (tools/project-scan.sh runs this too)

A moved or renamed file leaves links behind; this finds them before they reach main. Web links, mail
links and links to a heading in the same file are not checked, and neither is anything inside a fenced
code block. Prints each broken link as file:line and exits 1 if there are any.
"""
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

LINK = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_SCHEMES = ("http://", "https://", "mailto:", "#")


def tracked_markdown(root: Path) -> list[Path]:
    """Gives back the .md files git tracks under root."""
    out = subprocess.run(["git", "ls-files", "*.md"], cwd=root, capture_output=True, text=True, check=True)
    return [root / line for line in out.stdout.splitlines() if line]


def broken_links(path: Path, root: Path) -> list[tuple[int, str]]:
    """Gives back (line number, link) for each relative link in path whose target doesn't exist."""
    found = []
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in LINK.finditer(line):
            target = match.group(1).strip("<>")
            if target.startswith(SKIP_SCHEMES) or "{" in target:
                continue
            target = urllib.parse.unquote(target.split("#", 1)[0])
            base = root if target.startswith("/") else path.parent
            if not (base / target.lstrip("/")).exists():
                found.append((number, match.group(1)))
    return found


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    problems = 0
    for path in tracked_markdown(root):
        if not path.exists():
            continue  # deleted in the working copy but not yet committed
        for number, link in broken_links(path, root):
            print(f"{path.relative_to(root).as_posix()}:{number}: broken link {link}")
            problems += 1
    if problems:
        print(f"check_links: {problems} broken link(s). Point them at the file's new home.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
