# pathspec（gitignore 规则匹配 / 上传前防误传）

- 仓库：https://github.com/cpburnz/python-pathspec ，240 stars / 117 forks，pip 实测 1.1.1。gitignore 风格路径匹配，`GitIgnoreSpec.from_lines(lines)` + `match_file/check_file/match_files(negate=True)`。
- 关键区别（实测）：用 `GitIgnoreSpec` 不要用 `PathSpec('gitignore')`。规则 `*` + `!*/` + `!*.py` 时，basic 版把 `d/a.txt` 误放行，GitIgnoreSpec 与 Git 一致挡住。
- `check_file()` 返回 `CheckResult(file, include, index)`：include=True 被忽略、False 被否定规则放回、None 无规则命中。None 不是「安全」，只是没规则；index 能报是哪条规则挡的。
- 实测坑：
  - 大小写敏感：`*.ENV` 匹配不到 `a.env`，`secret/` 匹配不到 `SECRET/k.txt`。防误传要两边都小写化再比。
  - 反斜杠不是分隔符：`secret\key.txt` 绕过 `secret/`。Windows 路径先把 `\` 换 `/`。
  - 目录专用规则 `build/` 不匹配裸 `build`，只匹配 `build/` 和其下文件；扫描结果给目录加尾斜杠。
  - 锚定规则 `/dist/` 只挡根目录；无斜杠规则任意层级命中。绝对路径会被无锚规则松散命中，必须先转根相对路径，`..`/绝对路径直接拒绝。
  - 否定规则能把任何文件放回来（`!.env`），所以密钥文件要加一层 hard-deny（.env*、*.pem、*.key、id_rsa*、*secret* 等），否定规则不能覆盖；`.env.example` 等模板例外。
  - `**` 语义正常：`a/**/b` 命中 `a/b`；`foo/**` 不命中裸 `foo`。
- 练习：`upload_guard_practice.py` 护栏版 `filter_uploadable(paths, gitignore_lines)`，4/4 过（基本规则+否定+目录标记、GitIgnoreSpec 与 basic 差异、大小写/反斜杠/绝对/穿越拦截、否定不能覆盖 hard-deny）。
- 用到 pp：每次 push-files 上传前先过一遍护栏，防 .env/密钥/构建产物误传到 GitHub 学习仓库；外贸站/小商城打包发布前同理。
