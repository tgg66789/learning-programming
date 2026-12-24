"""Practice: lists (Python-100-Days Day08)

- A list holds many values in order: projects = [...]
- Index from 0; [-1] is the last item
- Slicing [start:end] excludes end
- in / not in checks membership
"""

import random

projects = ["个人作品集网页", "小商家落地页", "手机 App 界面"]
print("第一个作品:", projects[0])
print("最后一个作品:", projects[-1])
print("前两个作品:", projects[:2])
print("作品集在列表里吗?", "个人作品集网页" in projects)

# Dice counter: one list instead of six variables
random.seed(24)
counters = [0] * 6
for _ in range(6000):
    face = random.randrange(1, 7)
    counters[face - 1] += 1
for face, count in enumerate(counters, start=1):
    print(f"{face}点出现了{count}次")
assert sum(counters) == 6000
print("全部测试通过 ✓")
