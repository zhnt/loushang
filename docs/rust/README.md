# Loushang Rust — 设计文档

本分支 `rust/design-docs` 是 Loushang Rust 的独立设计分支，仅用于记录产品、架构及工程设计，不存放实现代码。

目标是形成一个全新、独立、原生 Rust Loushang 的设计基线。继承已经确认的产品目标与工程约束，重新审视技术架构；不以现有实现结构限制设计。

参考项目：

- [Python 上游 zhnt/loushang](https://github.com/zhnt/loushang)：产品、设计和行为参考，不是运行时依赖。
- [现有 Rust 实现 rust/first-loop](https://github.com/chesterlincoln/loushang/tree/rust/first-loop)：参考及验证原型，保留已有成果，不在此分支修改。

设计工作遵守 [AGENTS.md](AGENTS.md)。正式文档见[设计文档索引](design-docs-index.md)，仅将已经确认的决策作为设计基线。
