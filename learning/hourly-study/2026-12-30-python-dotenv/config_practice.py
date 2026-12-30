"""python-dotenv practice: layered config loader with loud failures.

Learned from theskumar/python-dotenv (v1.2.5, probed locally):
- load_dotenv() override=False by default: real environment wins over .env.
- Missing .env file is silent: load_dotenv -> False, dotenv_values -> {}.
- A line without '=' parses to None (not ''), empty value parses to ''.
- Duplicate keys: last one wins silently.
- ${VAR} expands (from file + os.environ); bare $VAR does NOT expand.
- Every value is a string; bool/int parsing is on you.

So this loader: dotenv_values layering (shared < secret < os.environ),
required-key check that fails loudly, None rejection, strict typed getters,
and secret masking so config can be logged safely.
"""
import io
import os

from dotenv import dotenv_values

SECRET_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD")


def load_config(shared_text, secret_text, environ, required):
    config = {
        **dotenv_values(stream=io.StringIO(shared_text)),
        **dotenv_values(stream=io.StringIO(secret_text)),
        **{k: v for k, v in environ.items() if k in required or k in
           dotenv_values(stream=io.StringIO(shared_text)) or
           k in dotenv_values(stream=io.StringIO(secret_text))},
    }
    problems = []
    for key in required:
        if key not in config:
            problems.append(f"missing {key}")
        elif config[key] is None:
            problems.append(f"{key} has no '=' (parsed as None)")
        elif config[key] == "":
            problems.append(f"{key} is empty")
    if problems:
        raise ValueError("config invalid: " + "; ".join(problems))
    return config


def get_bool(config, key):
    raw = config[key].strip().lower()
    if raw in ("true", "1", "yes"):
        return True
    if raw in ("false", "0", "no"):
        return False
    raise ValueError(f"{key}={config[key]!r} is not a bool")  # 'false' is truthy as str!


def get_int(config, key, lo, hi):
    value = int(config[key])  # raises on 'abc'
    if not lo <= value <= hi:
        raise ValueError(f"{key}={value} outside {lo}..{hi}")
    return value


def masked(config):
    return {k: ("***" if any(h in k.upper() for h in SECRET_HINTS) else v)
            for k, v in config.items()}


def test_layering_env_wins():
    cfg = load_config(
        "DOMAIN=example.org\nROOT=https://${DOMAIN}/app\nRETRIES=3\n",
        "API_KEY=file-secret\n",
        {"API_KEY": "env-secret", "UNRELATED": "x"},
        required=["DOMAIN", "ROOT", "API_KEY", "RETRIES"],
    )
    assert cfg["ROOT"] == "https://example.org/app"   # ${} expansion
    assert cfg["API_KEY"] == "env-secret"             # real env beats file
    assert "UNRELATED" not in cfg                     # don't dump whole environ
    assert get_int(cfg, "RETRIES", 0, 10) == 3


def test_missing_and_none_fail_loudly():
    # dotenv itself stays silent on missing file / no-'=' lines; we must not.
    for shared, secret, req in [
        ("A=1\n", "", ["A", "B"]),          # B missing entirely
        ("BROKENLINE\n", "", ["BROKENLINE"]),  # parses to None
        ("EMPTY=\n", "", ["EMPTY"]),        # empty string
    ]:
        try:
            load_config(shared, secret, {}, required=req)
        except ValueError:
            pass
        else:
            raise AssertionError(f"should have raised: {shared!r} {req}")


def test_string_traps():
    cfg = {"DEBUG": "false", "BARE": "$DOMAIN-x", "DUP": "2"}
    assert get_bool(cfg, "DEBUG") is False   # bool('false') would be True
    try:
        get_bool({"DEBUG": "maybe"}, "DEBUG")
    except ValueError:
        pass
    else:
        raise AssertionError("bad bool accepted")
    # bare $VAR is NOT expanded by dotenv (probed) -> guard against it
    vals = dotenv_values(stream=io.StringIO("DOMAIN=a.org\nBARE=$DOMAIN-x\n"))
    assert vals["BARE"] == "$DOMAIN-x"
    # duplicate keys: last wins silently (probed) -> know it, don't rely on first
    assert dotenv_values(stream=io.StringIO("D=1\nD=2\n"))["D"] == "2"


def test_masking():
    cfg = {"API_KEY": "s3cr3t", "DOMAIN": "example.org", "TG_TOKEN": "abc"}
    m = masked(cfg)
    assert m == {"API_KEY": "***", "DOMAIN": "example.org", "TG_TOKEN": "***"}
    assert "s3cr3t" not in str(m)


if __name__ == "__main__":
    test_layering_env_wins()
    test_missing_and_none_fail_loudly()
    test_string_traps()
    test_masking()
    print("4/4 passed")
