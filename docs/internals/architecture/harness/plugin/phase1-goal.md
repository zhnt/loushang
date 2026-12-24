# Plugin Phase 1 交付目标

- Authority: delivery plan under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: draft
- Implementation status: not-implemented
- Owner: Plugin SDK、Harness 与 Coding

## 完成定义

插件作者可以在无法导入 Harness 的环境中声明、打包和校验插件。宿主可继续加载既有合规插件，
保持原有权限、行为、文件格式和失败恢复语义。用户升级后能沿用原工作区、插件选择和会话历史。

| 场景 | 唯一负责方 | 可观察的完成证据 |
| --- | --- | --- |
| 离线创作 | SDK | 独立进程阻断 Harness 后，公开入口和离线 CLI 可用。整包直接与传递依赖检查均无 Harness 依赖，无豁免或跳过。 |
| 产物交换 | 共享协议维护者 | 同一份编解码实现服务宿主和作者。新旧版本双向读取，固定样例字节、指纹和诊断一致，拒绝非法输入。 |
| 声明 | Harness Authoring | 纯数据不执行代码。仅接受宿主签发的 Builder 封存的原结果，声明成功不授予激活权限。 |
| 激活与释放 | Harness Binder 与 Component Host 按生命周期分工 | 新旧无特权 Provider 均可运行。越权访问被拒绝，失败不发布，重试不重复释放。 |
| 升级与回退 | Coding 集成 | 三个内置插件按各自路径运行。现有工作区升级与回退均无需重置状态。 |

## 详细设计顺序

1. 先完成 1A。固定现状样例、依赖清单和失败表现。每个跨边界调用写明调用者要完成的任务、最少输入、结果、不变量和唯一决策者。
2. 联合设计 1B、1C、1E。分别走查声明与激活，从调用方所需行为提取小型 Protocol。明确哪些对象必须保持身份、谁签发、何时失效和失败由谁清理。避免为每个现有类机械增加接口。
3. 设计 1D。按数据归属定义不可变值、协议版本、错误语义和唯一编解码入口。将文件访问、可信来源判断和产品策略留在相应边界。
4. 用 1F 和 1G 的样例反查上述接口是否充分。按[已接受方案](future-architecture-v3.md#phase-1-sdk-independence)逐项保存版本、样例和实际结果。详细设计顺序不要求提前切换生产路径。

新增容器、Session 权限、通用注册和 JSONL 均不在本目标内。交付证据沿用本地验证，不新增 PR 门禁。
