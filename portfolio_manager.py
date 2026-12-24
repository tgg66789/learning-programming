"""Capstone practice: set + dict + function + class + exception + JSON

Combines the core Python ideas into one small portfolio manager:
- dict: each project is {"title": ..., "tags": [...], "url": ...}
- set: collect unique tags without duplicates
- function: reusable logic with parameters and return values
- class: bundle data and behavior together
- try/except: handle errors instead of crashing
- json: save and load data as text
"""

import json


class Portfolio:
    def __init__(self, owner):
        self.owner = owner
        self.projects = []

    def add(self, title, tags, url):
        if not title:
            raise ValueError("标题不能为空")
        self.projects.append({"title": title, "tags": tags, "url": url})

    def all_tags(self):
        tags = set()
        for project in self.projects:
            tags.update(project["tags"])
        return sorted(tags)

    def find_by_tag(self, tag):
        return [p["title"] for p in self.projects if tag in p["tags"]]

    def to_json(self):
        return json.dumps(
            {"owner": self.owner, "projects": self.projects},
            ensure_ascii=False, indent=2,
        )


def main():
    portfolio = Portfolio("pp")
    portfolio.add("个人作品集网页", ["UI", "网页"], "https://tgg66789.github.io/portfolio/")
    portfolio.add("小商家落地页", ["网页", "落地页"], "")
    portfolio.add("手机 App 界面", ["UI", "App"], "")

    try:
        portfolio.add("", [], "")
    except ValueError as error:
        print("成功拦住错误:", error)

    print("全部标签(去重后):", portfolio.all_tags())
    print("带 UI 标签的作品:", portfolio.find_by_tag("UI"))
    data = json.loads(portfolio.to_json())
    assert data["owner"] == "pp" and len(data["projects"]) == 3
    assert set(portfolio.all_tags()) == {"App", "UI", "网页", "落地页"}
    print("全部测试通过 ✓")


if __name__ == "__main__":
    main()
