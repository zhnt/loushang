# Plugin Lane 集成说明

## 分支模型

```
main (loushang 主分支)
  └── lane/plugin (集成分支，本 worktree)
        └── plugin/<task> (每项任务使用独立分支和 worktree)
```

## Phase 1 设计与实施顺序

[架构接受记录](docs/internals/architecture/decisions/accepted/ARD-023-plugin-sdk-independence.md) · [交付目标](docs/internals/architecture/harness/plugin/phase1-goal.md)

以 [SDK Independence 设计](docs/internals/architecture/harness/plugin/future-architecture-v3.md#phase-1-sdk-independence)
为准。以下记录实施阶段。长期职责参见[组件模型](docs/internals/architecture/harness/plugin/component-model.md)，实现参见[当前归属](docs/internals/architecture/harness/plugin/current-owner-map.md)。独立评审、架构接受和实现验收分别记录。
独立复审结果见[评审记录](docs/internals/architecture/harness/plugin/phase1-sdk-independence-review.md)。

| 阶段 | 范围 |
| --- | --- |
| 1A | 固定 V2 接口、产物、权限和升级兼容基线 |
| 1B | 共享运行时类型，保留 PLC8 六个公开符号及原导入路径 |
| 1C | 分离声明意图和宿主封存流程 |
| 1D | 统一编解码、离线验证、CLI 和 Wheel 工具 |
| 1E | 由宿主绑定精确依赖并负责回滚和释放 |
| 1F | 覆盖纯数据、内置 Provider 和无特殊授权的 Provider |
| 1G | 验证整包独立、兼容性与回退 |

## 远程机器协同（已有仓库）

远程机器已有 loushang 仓库，直接创建 worktree：

```bash
cd /path/to/loushang  # 远程机器的仓库路径
git fetch origin
git worktree add .worktrees/plugin -b lane/plugin origin/lane/plugin
cd .worktrees/plugin
```

确认：
```bash
git branch --show-current  # 应显示 lane/plugin
git log --oneline -1         # 核对当前集成版本
```

## 开发流程

从主仓库执行，先检查已有 worktree 和未提交修改。以下以设计任务为例，已存在的任务复用原目录。

```bash
git worktree list
git -C .worktrees/plugin status -sb
git -C .worktrees/plugin pull --ff-only origin lane/plugin
git worktree add -b plugin/phase1-design-review .worktrees/plugin-phase1-review lane/plugin
```

在任务目录提交修改并推送任务分支，创建目标为 `lane/plugin` 的 PR。
合并后，在集成目录快进同步 `lane/plugin`。共享集成分支只通过 PR 接收改动。

## 禁止事项

- 禁止直接 push 到 `main`
- 禁止直接 push 到 `lane/plugin`（必须通过 PR）
