"""Practice: list methods + list comprehension (Python-100-Days Day09)

- append adds to the end, insert adds at a position
- remove deletes by value, pop deletes by index and returns it
- sort / reverse reorder in place
- [x for x in items if condition] builds a new list in one line
"""

services = ["网页设计", "落地页设计"]
services.append("App 界面设计")          # add to end
services.insert(0, "作品集网页")          # add at front
print("服务列表:", services)

removed = services.pop()                 # remove last, get it back
print("暂时移除:", removed)
if "落地页设计" in services:
    services.remove("落地页设计")
print("更新后:", services)

prices = [500, 1200, 800, 2000, 300]
affordable = [p for p in prices if p <= 1000]   # list comprehension
print("1000以内的报价:", affordable)
print("从低到高:", sorted(prices))

assert services == ["作品集网页", "网页设计"]
assert affordable == [500, 800, 300]
print("全部测试通过 ✓")
