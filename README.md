# Harness 参考源码

[Harness 基线清单](https://github.com/tile-ai/tilelang-mlir-ascend/blob/ee51812857d2d1e979a3e9a501eb32d00e5f2993/assets/skills/harness-establish-baseline/SKILL.md) 中的 10 个源码仓以 Git 子模块管理。[上游列表](sources.txt) 记录原始地址。每个目录固定到具体提交，各项目沿用其自身许可。

## 下载

```bash
git clone --recurse-submodules https://github.com/zcccc03/reference_repo.git
```

## 更新已有副本

在主仓目录中执行，先保存子仓内的本地改动。

```bash
git pull --ff-only
git submodule sync --recursive
git submodule update --init --recursive
git submodule status
```

## 同步规则

[GitHub Actions](https://github.com/zcccc03/reference_repo/actions/workflows/sync.yml) 每天北京时间 08:00（UTC 00:00）调度 [同步脚本](.github/sync.py)，实际开始时间取决于 GitHub 排队情况。无需本地电脑在线。需要立即同步时，在 Actions 页面选择 **Run workflow**，使用 main 分支并保持测试选项关闭。

各镜像保留上游默认分支可达的 Git 历史。脚本核对镜像提交号后更新主仓指针。有失败时，已核实的子仓仍可更新，失败的子仓保留原指针。同步失败后每隔 30 分钟重试，最多重试 3 次。遇到历史改写或镜像分叉时，需人工检查。主仓没有指针变化时不产生新提交。

主仓通过内置的 GITHUB_TOKEN 更新 main。每个子仓只使用自己的可写部署密钥，私钥存放在主仓 Actions Secrets 中，名称为 MIRROR_ 加上大写仓名，连字符改为下划线。请保持子仓 Actions 关闭，避免执行镜像中的工作流。仅在验证重试时勾选 retry_probe，该模式会在首次同步前模拟一次故障并在 5 秒后重试。

请将独立开发工作放在其他分支，避免直接修改镜像默认分支。
