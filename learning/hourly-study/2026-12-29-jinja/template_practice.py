"""Jinja practice: safe batch rendering for video scripts / trade emails.

Key lessons from pallets/jinja:
- Default Undefined prints missing vars as '' silently -> use StrictUndefined
  so a missing price/number fails loudly instead of publishing blanks.
- autoescape is OFF by default; enable select_autoescape(['html']) for HTML,
  keep plain-text templates unescaped.
- Logic belongs in Python; template only loops/filters/formats.
- Untrusted templates need jinja2.sandbox.SandboxedEnvironment (not used here:
  our templates are our own).
"""
from jinja2 import DictLoader, Environment, StrictUndefined, UndefinedError, select_autoescape

TEMPLATES = {
    "script.txt": (
        "标题：{{ title }}\n"
        "{% for point in points -%}"
        "{{ loop.index }}. {{ point }}\n"
        "{% endfor -%}"
        "风险提示：{{ risk }}\n"
    ),
    "card.html": "<h1>{{ title }}</h1><p>{{ price | money }}</p>",
    "mail.txt": "Hi {{ name }}, quote for {{ product }}: {{ price | money }} (MOQ {{ moq }})",
}


def money(v: float) -> str:
    return f"${v:,.2f}"


def make_env() -> Environment:
    env = Environment(
        loader=DictLoader(TEMPLATES),
        undefined=StrictUndefined,
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["money"] = money
    return env


def test_render_loop():
    out = make_env().get_template("script.txt").render(
        title="仓位怎么算", points=["先定止损", "再算仓位"], risk="不构成投资建议")
    # keep_trailing_newline defaults False: final newline is stripped.
    assert out == "标题：仓位怎么算\n1. 先定止损\n2. 再算仓位\n风险提示：不构成投资建议", repr(out)


def test_strict_undefined_fails_loud():
    try:
        make_env().get_template("mail.txt").render(name="Alex", product="lamp", moq=100)
    except (UndefinedError, TypeError) as e:
        # Pitfall found by test: missing var passed through a custom filter
        # raises TypeError (StrictUndefined.__format__), not UndefinedError.
        # Catch both, or validate required fields before rendering.
        assert "price" in str(e) or "StrictUndefined" in str(e)
    else:
        raise AssertionError("missing price must raise, not render blank")


def test_autoescape_html_only():
    env = make_env()
    html = env.get_template("card.html").render(title="<script>alert(1)</script>", price=1234.5)
    assert "<script>" not in html and "&lt;script&gt;" in html, html
    assert "$1,234.50" in html  # custom filter ran
    txt = env.get_template("mail.txt").render(
        name="A<B", product="lamp", price=9.9, moq=100)
    assert "A<B" in txt and "$9.90" in txt, txt  # plain text not escaped


def test_default_undefined_is_silent_trap():
    # Documents why StrictUndefined matters: default renders '' for missing.
    env = Environment(loader=DictLoader({"t.txt": "price={{ price }} end"}))
    out = env.get_template("t.txt").render()
    assert out == "price= end", repr(out)  # silently blank: the trap


if __name__ == "__main__":
    for fn in [test_render_loop, test_strict_undefined_fails_loud,
               test_autoescape_html_only, test_default_undefined_is_silent_trap]:
        fn()
        print("PASS", fn.__name__)
    print("4/4 passed")
