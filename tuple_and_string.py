"""Practice: tuples + strings (Python-100-Days Day10-11)

- A tuple is like a list but immutable: good for fixed values like a color
- Unpacking: r, g, b = (30, 64, 175)
- Strings have methods: strip, title, replace, split, join
"""

main_color = (30, 64, 175)          # deep blue #1E40AF
r, g, b = main_color                # unpack
print(f"主色 RGB: r={r}, g={g}, b={b}")
print("十六进制:", "#" + "".join(f"{v:02X}" for v in main_color))

title = "  ui / web design portfolio  "
clean = title.strip().title()
print("标题:", clean)
slug = "-".join(title.strip().replace("/", " ").split())
print("网址 slug:", slug)

assert (r, g, b) == (30, 64, 175)
assert slug == "ui-web-design-portfolio"
print("全部测试通过 ✓")
