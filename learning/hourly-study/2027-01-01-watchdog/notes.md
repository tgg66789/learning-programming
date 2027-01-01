# watchdog 学习笔记（2027-01-01 14:19 轮）

仓库：https://github.com/gorakhargosh/watchdog （7,472 stars / 860 forks，Apache-2.0）
实测版本：6.0.0（pip 装到 /tmp 验证，未污染系统环境）

## 它解决什么
跨平台文件系统事件监听：Observer + FileSystemEventHandler，
Linux 走 inotify、macOS 走 FSEvents、Windows 走 ReadDirectoryChangesW。
适合投递目录（drop folder）：新文件一到就触发后续流水线，
不用 cron 轮询扫目录。

## 实测坑（探针验证）
1. **created ≠ 写完**：文件刚创建就触发 created，此时内容还是半截。
   直接处理会读到不完整视频/CSV。必须等静默期+大小稳定再动手。
2. **事件成串**：一次写入产生 created/opened/modified/closed，
   还带父目录的 modified。不去抖、不滤目录事件会重复处理多次。
3. **回调抛错杀死监听**：handler 里抛异常，observer 分发线程直接死
   （is_alive=False），之后所有新文件静默漏掉，主线程收不到报错。
   回调必须自己 try/except 隔离+记账。
4. **recursive 默认 False**：子目录里的文件完全看不见，要显式开；
   监听不存在的目录到 start 才抛 FileNotFoundError，启动前先校验。
5. 改名移入触发 moved（dest_path 是新路径），下载工具常用的
   「.part 写完改名」模式要靠 on_moved 接，不能只盯 created。

## 练习
`drop_watcher_practice.py` 护栏版 DropWatcher，4/4 过：
分段写入只在稳定后触发一次且内容完整；.txt/.mp4.part 忽略、
.MP4 大小写放行；回调抛错不杀监听、后续文件照常处理且错误记账；
不存在目录启动前报错、改名移入正常触发。

## 用到 pp
- 视频流水线投递目录：成片/素材落盘自动触发质检（时长/封面/闸口），
  半截文件不误处理，回调出错不静默停摆。
- 外贸客户文件投递：客户发来的报价单/名单进目录自动入库校验，
  .crdownload 等临时后缀不误收。
- 与 filelock/cron 分工：watchdog 管「新文件到达」事件，
  定时任务仍归 cron，台账幂等防重复处理同一文件。
