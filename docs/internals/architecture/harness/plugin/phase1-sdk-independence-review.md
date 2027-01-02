# Plugin V3 Phase 1 独立架构复审

2026-12-24，评审对象为 [SDK Independence](future-architecture-v3.md#phase-1-sdk-independence)。
本记录提供设计评审证据。[V2](architecture.md) 和 [PLC8](plugin-lifecycle-plc8-contract.md)
继续有效。V3 其他阶段、正式架构接受和实现验收均不在本次结论范围内。

## 版本与方法

- 源码与原方案基线为 main `d908ba786`。Plugin 集成基线为 `2d1367282`。
- 独立复审使用 GPT-6.3 Astra，推理强度 high，独立上下文。先审 `e32027744`，
  再核验 `e8215f3fd` 的失败处理和协议细节，以及 `75ee868ea` 的导入边界。
- 本地架构方法为干净的 master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。
  按项目治理约定核对公开契约、职责、权限、失败恢复、升级兼容和验证方法。
- 场景来自既有设计、源码及测试契约。未采集新的用户访谈，未执行产品或测试。
  下表说明方案能否指导实现，所有运行结果留待 1G 记录。

## 复审结论

六项设计问题均已关闭，未发现阻止提交架构接受决策的问题。
核心取舍是保留一个公开的 Provider ABI 和一个声明封存入口，代价是先抽离共享类型和工具，
再验证宿主与离线调用者的一致性。新容器权限、Session 访问和 JSONL 不在本期引入。

| 初评发现 | 复审依据与处置 | 实施阶段仍须举证 |
| --- | --- | --- |
| P0 构造权限 | 1E 保留 Binder 和 Component Host 的所有权。按 requirement 限制 facet，沿用已有 collector。对照 `capabilities/provider_binding.py`、`graph_binding.py`。 | 双依赖、越权拒绝、过期代、失败回滚及终态清理 |
| P0 Provider ABI | 1B 保留 PLC8 六个符号的对象身份与精确导入路径。对照 `capabilities/component_host.py` 和 `resources/plugins/python_symbols.py`。 | 无特殊授权的新旧 Provider 均可加载和销毁，错误类型与非法导入均被拒绝 |
| P0 声明封存 | 1C 由宿主签发 Builder，宿主唯一封存并核对元组身份。对照 `plugin_authoring/evaluator.py`、`builder.py`。 | 纯文档路径不执行代码，外来等值元组、缺项和重复声明被拒绝 |
| P1 整包独立 | 1A、1D 覆盖 12 个文件的 36 条直接导入。共享编解码，宿主保留可信来源和描述符决策。 | 双向读取、指纹、CLI、Wheel、现有工作区升级和回退 |
| P1 Worker 帧 | 保持 `worker/protocol.py` 的四字节大端长度与有界规范 UTF-8 JSON。 | 旧帧、非规范字节、畸形帧和取消 |
| P1 纯净性证据 | Phase 0 和 1G 区分历史依赖清单和零豁免。现有 `tests/architecture/test_plugin_sdk_purity.py` 的跳过项不算通过。 | 全树扫描、隔离导入、类型泄漏和故意违规样例均实际执行 |

表中宿主源码路径相对 `src/loushang/harness/`。复审另核对了两条失败路径。
导入开始后不能取消租约，加载失败会污染导入环境，工厂失败也不撤回已提交的包锁。
释放失败仅按既有可重试状态重试，终态保留诊断。依据为 `resources/plugins/import_realm.py`
和 `runtime/registration.py`。Definition 前缀、Provider 精确白名单和发行包来源授权需要分别验证。

若实施需要放宽导入许可、改变持久格式或扩大权限，应重新评审受影响契约。
本次评审未授权任何新增或扩大的 PR 门禁。
