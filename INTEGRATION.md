# Plugin Lane 集成说明

## 分支模型

```
main (loushang 主分支)
  └── lane/plugin (集成分支，本 worktree)
        ├── plugin/phase1-step1-runtime    # Step 1: 创建 runtime/
        ├── plugin/phase1-step2-sdk        # Step 2: 创建 sdk/
        ├── plugin/phase1-step3-protocol   # Step 3: 创建 protocol/
        ├── plugin/phase1-step4-adapter    # Step 4: 创建 _abi_adapter.py
        └── plugin/phase1-step5-migrate    # Step 5: 迁移现有插件
```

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
git log --oneline -1         # 应显示 d908ba786
```

## 日常同步

开始工作前：
```bash
cd .worktrees/plugin
git pull origin lane/plugin
```

完成工作后：
```bash
git push origin lane/plugin
```

## 开发流程

1. 创建 feature 分支：`git checkout -b plugin/phase1-stepX-name`
2. 开发完成后 push：`git push -u origin plugin/phase1-stepX-name`
3. 创建 PR 到 `lane/plugin`（不是 main）
4. PR merge 后，删除 feature 分支
5. 同步：`git pull origin lane/plugin`

## 禁止事项

- 禁止直接 push 到 `main`
- 禁止直接 push 到 `lane/plugin`（必须通过 PR）
