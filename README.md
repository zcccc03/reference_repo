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

维护机按北京时间每天 08:00 运行 PowerShell 脚本。各镜像保留上游默认分支可达的 Git 历史，普通推送成功且提交号核对一致后才更新主仓指针。失败的子仓保留原指针，其余子仓仍可更新。遇到历史改写或镜像分叉时，需人工检查。主仓没有指针变化时不产生新提交。

请将独立开发工作放在其他分支，避免直接修改镜像默认分支。
