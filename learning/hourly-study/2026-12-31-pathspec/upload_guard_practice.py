"""Upload guard built on pathspec's GitIgnoreSpec (cpburnz/python-pathspec 1.1.1).

Lessons encoded here (all measured, not guessed):
- Use GitIgnoreSpec, not PathSpec('gitignore'): with ["*", "!*/", "!*.py"]
  the basic spec wrongly un-ignores "d/a.txt"; GitIgnoreSpec matches Git.
- Matching is case-sensitive ("*.ENV" misses "a.env") and backslash is not
  a separator ("secret\\key.txt" slips past "secret/"). Normalize both.
- check_file() include=None means "no rule matched", not "safe".
- A gitignore negation can re-include anything, so secret files get a
  hard-deny layer that negation cannot override.
- Directory-only patterns ("build/") do not match bare "build"; scan
  results must mark directories with a trailing slash.
- Paths must be root-relative: absolute paths / ".." are rejected instead
  of being matched loosely.
"""
from __future__ import annotations

import fnmatch
import re

from pathspec import GitIgnoreSpec

# Hard deny: never uploadable, whatever .gitignore says.
HARD_DENY_BASENAMES = [
    ".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx",
    "id_rsa*", "id_ed25519*", "credentials*", "*secret*",
]
HARD_DENY_EXCEPTIONS = {".env.example", ".env.sample", ".env.template"}
_DRIVE = re.compile(r"^[a-zA-Z]:")


def _normalize(path: str) -> str:
    """Return a root-relative POSIX path or raise ValueError."""
    if not path or not path.strip():
        raise ValueError("empty path")
    p = path.strip().replace("\\", "/")
    if p.startswith("/") or _DRIVE.match(p):
        raise ValueError(f"absolute path not allowed: {path!r}")
    parts = [seg for seg in p.split("/") if seg not in ("", ".")]
    if ".." in parts:
        raise ValueError(f"path escapes root: {path!r}")
    if not parts:
        raise ValueError(f"empty path: {path!r}")
    out = "/".join(parts)
    if p.endswith("/"):
        out += "/"  # keep directory marker for dir-only patterns
    return out


def _hard_denied(normalized: str) -> bool:
    base = normalized.rstrip("/").rsplit("/", 1)[-1].lower()
    if base in HARD_DENY_EXCEPTIONS:
        return False
    return any(fnmatch.fnmatchcase(base, pat) for pat in HARD_DENY_BASENAMES)


def filter_uploadable(paths, gitignore_lines):
    """Split root-relative paths into (allowed, blocked[(path, reason)]).

    Matching is done lower-cased on both sides so case cannot smuggle a
    secret past a rule; original spelling is preserved in the output.
    """
    spec = GitIgnoreSpec.from_lines(
        [line.lower() for line in gitignore_lines]
    )
    allowed, blocked = [], []
    for raw in paths:
        try:
            norm = _normalize(raw)
        except ValueError as exc:
            blocked.append((raw, str(exc)))
            continue
        if _hard_denied(norm):
            blocked.append((raw, "hard-deny secret file"))
            continue
        result = spec.check_file(norm.lower())
        if result.include:  # True = ignored by gitignore
            blocked.append((raw, f"gitignore rule #{result.index}"))
        else:  # False = negated back in, None = no rule; both pass here
            allowed.append(raw)
    return allowed, blocked


def _tests() -> None:
    # 1) gitignore basics + negation + dir-only marker
    allowed, blocked = filter_uploadable(
        ["notes.md", "build/out.js", "build/", "keep.log", "a.log",
         ".env.example"],
        ["build/", "*.log", "!keep.log", ".env*", "!.env.example"],
    )
    assert allowed == ["notes.md", "keep.log", ".env.example"], allowed
    assert [p for p, _ in blocked] == ["build/out.js", "build/", "a.log"], blocked

    # 2) GitIgnoreSpec vs basic: "*" + "!*/" + "!*.py" must keep d/a.txt out
    allowed, blocked = filter_uploadable(
        ["a.py", "d/a.py", "d/a.txt"], ["*", "!*/", "!*.py"])
    assert allowed == ["a.py", "d/a.py"], allowed
    assert [p for p, _ in blocked] == ["d/a.txt"], blocked

    # 3) case / backslash / absolute / traversal cannot smuggle secrets
    allowed, blocked = filter_uploadable(
        [".ENV", "SECRET\\key.txt", "/home/u/.env", "../.env",
         "certs/Server.PEM", "docs/readme.md"],
        ["secret/"],
    )
    assert allowed == ["docs/readme.md"], allowed
    assert len(blocked) == 5, blocked

    # 4) negation cannot override hard deny; check_file None != blocked
    allowed, blocked = filter_uploadable(
        [".env", "id_rsa", "plain.txt"], [".env*", "!.env", "!id_rsa"])
    assert allowed == ["plain.txt"], allowed
    assert all("hard-deny" in why for _, why in blocked), blocked

    print("4/4 passed")


if __name__ == "__main__":
    _tests()
