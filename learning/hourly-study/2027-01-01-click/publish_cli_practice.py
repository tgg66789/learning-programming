"""pallets/click 练习: 给发布流水线做 cron 安全的 CLI 入口护栏。

实测坑(click 8.5.1):
- Choice/IntRange/Path(exists=True) 校验失败 exit=2 且函数体不执行 —— 好事,
  坏参数进不了发布逻辑; Choice 默认大小写敏感('TikTok' 被拒)。
- envvar 能悄悄改行为: 给 --dry-run/--live 绑 envvar 后, 环境里 DRY=false
  就能不带任何命令行参数切到 live。安全开关绝不绑 envvar。
- prompt/confirmation 在 cron 里要么挂等 stdin, 要么 EOF 直接 Abort(exit=1);
  定时任务入口用 required 选项(缺失 exit=2 秒退), 确认只给人工入口,
  且 confirmation 默认 No。
- envvar 适合非安全配置(平台名), 命令行显式值优先于 envvar。
"""
import os
import tempfile

import click
from click.testing import CliRunner

CALLS = []


@click.command()
@click.option(
    "--platform",
    type=click.Choice(["xiaohongshu", "tiktok"]),
    envvar="PP_PLATFORM",  # 非安全配置可走 envvar
    required=True,
)
@click.option("--count", type=click.IntRange(1, 5), default=1, show_default=True)
@click.option(
    "--video",
    type=click.Path(exists=True, dir_okay=False),
    required=True,
)
# 安全开关: 默认 dry-run, 只能命令行显式 --live, 不绑 envvar
@click.option("--dry-run/--live", default=True, show_default=True)
@click.option("--tag", multiple=True)
def publish(platform, count, video, dry_run, tag):
    CALLS.append((platform, count, dry_run, tag))
    click.echo(f"{platform} count={count} dry={dry_run} tags={tag}")


@click.command()
@click.confirmation_option("--yes", prompt="Publish live?")
def publish_live():
    click.echo("published")


def main():
    runner = CliRunner()
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        video = f.name
    try:
        # 1) 坏参数 exit=2 且函数体不执行(Choice 大小写/IntRange/文件不存在/未知选项)
        for args, env in [
            (["--platform", "TikTok", "--video", video], {}),
            (["--count", "9", "--video", video], {"PP_PLATFORM": "tiktok"}),
            (["--video", "/nope.mp4"], {"PP_PLATFORM": "tiktok"}),
            (["--video", "/tmp"], {"PP_PLATFORM": "tiktok"}),
            (["--unknown", "--video", video], {"PP_PLATFORM": "tiktok"}),
            (["--video", video], {}),  # required 缺失秒退, 不 prompt 挂 cron
        ]:
            res = runner.invoke(publish, args, env=env)
            assert res.exit_code == 2, (args, res.exit_code, res.output)
        assert CALLS == [], CALLS
        print("PASS 1 bad args exit=2, body never runs, missing required fails fast")

        # 2) envvar 只管非安全配置; 命令行覆盖 envvar; 默认 dry-run
        res = runner.invoke(publish, ["--video", video], env={"PP_PLATFORM": "xiaohongshu"})
        assert res.exit_code == 0 and "xiaohongshu" in res.output and "dry=True" in res.output
        res = runner.invoke(
            publish,
            ["--platform", "tiktok", "--video", video, "--tag", "a", "--tag", "b"],
            env={"PP_PLATFORM": "xiaohongshu"},
        )
        assert res.exit_code == 0 and "tiktok" in res.output and "('a', 'b')" in res.output
        print("PASS 2 envvar for platform, CLI overrides env, dry-run by default")

        # 3) 安全开关不绑 envvar: 环境里塞 DRY=false 也切不到 live
        res = runner.invoke(
            publish, ["--video", video],
            env={"PP_PLATFORM": "tiktok", "DRY": "false", "DRY_RUN": "false"},
        )
        assert res.exit_code == 0 and "dry=True" in res.output, res.output
        res = runner.invoke(publish, ["--video", video, "--live"], env={"PP_PLATFORM": "tiktok"})
        assert res.exit_code == 0 and "dry=False" in res.output
        print("PASS 3 env cannot flip dry-run to live; only explicit --live")

        # 4) confirmation 默认 No / EOF Abort(exit=1), --yes 才直通(人工入口用)
        assert runner.invoke(publish_live, [], input="n\n").exit_code == 1
        assert runner.invoke(publish_live, [], input="").exit_code == 1
        res = runner.invoke(publish_live, [], input="y\n")
        assert res.exit_code == 0 and "published" in res.output
        assert runner.invoke(publish_live, ["--yes"]).exit_code == 0
        print("PASS 4 confirmation defaults No, EOF aborts, --yes bypasses")
    finally:
        os.unlink(video)
    print("ALL 4 TESTS PASSED")


if __name__ == "__main__":
    main()
