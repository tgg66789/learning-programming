# 2026-12-29 Jinja (pallets/jinja)

- Repo: https://github.com/pallets/jinja 11,862 stars / 1,986 forks, BSD-3, pip jinja2 3.1.6 tested.
- Template engine: placeholders + Python-like syntax, inheritance/macros, compiled to Python and cached, custom filters/tests, async + i18n optional.
- Safety defaults are traps: autoescape OFF by default (enable select_autoescape(['html'])); default Undefined prints missing vars as '' silently (use StrictUndefined so missing price/number fails loudly).
- Pitfalls found by tests: (1) missing var through a custom filter raises TypeError (StrictUndefined.__format__), not UndefinedError — catch both or validate fields first; (2) keep_trailing_newline=False strips final newline; trim_blocks/lstrip_blocks control block whitespace.
- Untrusted templates need jinja2.sandbox.SandboxedEnvironment; our own templates use plain Environment. Logic stays in Python, template only loops/formats.
- Practice: template_practice.py 4/4 passed (script loop render, StrictUndefined loud fail, HTML-only autoescape + money filter, default-Undefined silent-blank trap).
- Use for pp: video script outlines / Telegram posts / foreign-trade quote emails batch-rendered from data, with missing numbers blocked before publish/send instead of blank copy.
