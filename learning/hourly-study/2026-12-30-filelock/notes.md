# tox-dev/py-filelock（跨进程文件锁，防定时任务重叠）

- 仓库：https://github.com/tox-dev/py-filelock ，pip 实测 filelock 4.7.0，零依赖。
- 核心：`FileLock(path, timeout=0)` 上下文管理器，Unix 走 flock、Windows 走 msvcrt 锁，跨进程互斥。抢不到抛 `Timeout`。
- v4 还有 AsyncFileLock、ReadWriteLock、SoftFileLock（租约式）等，本轮只用最稳的 FileLock。

## 实测结论（4/4）
1. 空闲可进；释放后锁文件仍保留在磁盘——不能靠"文件存在"判断占用，要靠 flock 状态/抢锁结果。
2. 他进程占用时 `timeout=0` 立即抛 Timeout（<1s 返回），适合 cron 重叠时直接跳过本轮、不排队。
3. 持锁进程退出/崩溃后锁自动释放（OS 级 flock），没有 stale 锁文件要手动清理的问题。
4. 同一 FileLock 对象可重入（计数，内层退出外层仍持锁）；同进程新建对象抢同一路径照样被挡——锁是按打开文件描述走的，不是按进程豁免。

## 坑
- timeout 默认 -1 = 无限等。定时任务必须显式 timeout=0（跳过）或给小超时，否则重叠轮次会排队补跑、重复发布。
- 锁文件路径要放在所有轮次都看得见的同一位置（本地磁盘）；NFS 等网络文件系统 flock 不可靠，别把锁放共享盘。
- 锁只防"同时跑"，不防"跑完又跑一遍"——防重复发布还要内容台账/幂等键配合。

## 用到 pp
- 中午/晚间发布 cron、模拟盘每小时检查、GitHub 学习上传：入口先抢单实例锁，抢不到就跳过并汇报，避免上一轮没跑完下一轮叠上重复发视频/重复上传。
- 与 APScheduler（排期）、loguru（日志）、tenacity（重试）拼流水线：它管"同一时刻只跑一个"。
