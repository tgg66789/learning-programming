"""Guarded version checks with pypa/packaging (PEP 440).

Trap summary (verified locally, packaging 24.0):
- String compare is wrong: "1.9" < "1.10" is False as strings, True as Versions.
- SpecifierSet excludes prereleases by default: ">=1.0" does NOT contain
  2.0a1 unless prereleases=True. A pipeline silently skipping a beta is
  good; a check that must accept a beta must say so explicitly.
- "~=1.4.5" means >=1.4.5, ==1.4.*  (compatible release), not <1.5 loosely
  written by hand. "==1.1.*" / "!=1.1.*" are prefix matches.
- Invalid versions ("latest", "") raise InvalidVersion; invalid specifiers
  raise InvalidSpecifier. Never fall back to string compare.
- Epoch beats everything: 1!1.0 > 2.0. Local label: 1.0+local > 1.0 but
  still matches "==1.0".
"""
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version


def check_versions(required: dict[str, str], installed: dict[str, str],
                   allow_prereleases: bool = False) -> list[str]:
    """Return a list of problems; empty means every requirement is met."""
    problems: list[str] = []
    for name, spec_text in required.items():
        try:
            spec = SpecifierSet(spec_text)
        except InvalidSpecifier:
            problems.append(f"{name}: invalid specifier {spec_text!r}")
            continue
        raw = installed.get(name)
        if raw is None:
            problems.append(f"{name}: not installed (need {spec_text})")
            continue
        try:
            version = Version(raw)
        except InvalidVersion:
            problems.append(f"{name}: unparsable installed version {raw!r}")
            continue
        if version.is_prerelease and not allow_prereleases:
            problems.append(f"{name}: prerelease {raw} not allowed")
            continue
        if not spec.contains(version, prereleases=allow_prereleases):
            problems.append(f"{name}: {raw} does not satisfy {spec_text}")
    return problems


def newest(versions: list[str]) -> str:
    """Pick the newest valid version; invalid entries are an error, not skipped."""
    if not versions:
        raise ValueError("no versions given")
    parsed = [Version(v) for v in versions]  # InvalidVersion propagates
    return str(max(parsed))


def test_string_compare_trap_and_normalization():
    assert Version("1.9") < Version("1.10")
    assert Version("v1.2") == Version("1.2.0")
    assert Version("1.0a1") < Version("1.0") < Version("1.0+local")
    assert Version("1!1.0") > Version("2.0")  # epoch wins
    assert newest(["1.9", "1.10", "1.10a1"]) == "1.10"


def test_specifier_semantics():
    assert check_versions({"httpx": ">=0.27,<0.30"}, {"httpx": "0.29.0"}) == []
    assert check_versions({"httpx": "~=0.27.0"}, {"httpx": "0.28.0"}) != []
    assert check_versions({"x": "==1.1.*"}, {"x": "1.1.5"}) == []
    assert check_versions({"x": "!=1.1.*"}, {"x": "1.1.5"}) != []


def test_prerelease_excluded_by_default():
    # packaging default: ">=1.0" does not contain 2.0a1
    assert check_versions({"x": ">=1.0"}, {"x": "2.0a1"}) != []
    assert check_versions({"x": ">=1.0"}, {"x": "2.0a1"},
                          allow_prereleases=True) == []


def test_invalid_input_is_loud():
    problems = check_versions(
        {"a": "=>1.0", "b": ">=1.0", "c": ">=1.0"},
        {"b": "latest"},
    )
    assert len(problems) == 3, problems  # bad spec, unparsable, missing
    try:
        newest(["1.0", "garbage"])
    except InvalidVersion:
        pass
    else:
        raise AssertionError("invalid version must raise, not be skipped")


if __name__ == "__main__":
    test_string_compare_trap_and_normalization()
    test_specifier_semantics()
    test_prerelease_excluded_by_default()
    test_invalid_input_is_loud()
    print("4/4 tests passed")
