# 测试资产说明（TESTING）

> 本目录及 `docs/` 下的 `test-cases/`、`jmeter/` 均为**测试资产，不是业务代码**，不参与运行时打包与部署。
> 内容包括：接口自动化脚本（JMeter）、接口测试用例（XMind）、UI 手工测试用例（XMind）。

## 一、资产清单

| 类型 | 路径 | 格式 | 规模 |
| --- | --- | --- | --- |
| 接口自动化脚本 | `docs/jmeter/IMCS-接口测试-认证与Agent.jmx` | JMeter 5.6.3 | 131 个采样器 / 315 条断言 |
| 接口测试用例 | `docs/test-cases/IMCS-接口测试用例-登录与Agent.xmind` | XMind | 103 条用例 |
| UI 手工测试用例 | `docs/test-cases/IMCS-UI测试用例-手动.xmind` | XMind | 173 条用例 / 17 个模块 |

## 二、接口自动化脚本结构

按线程组执行顺序划分，共 131 个采样器：

| 线程组 | 采样器数 | 作用 |
| --- | --- | --- |
| 00 setUp | 13 | 登录各角色、取 token 与 thread_id，注入线程变量 |
| 01 认证模块 | 61 | 登录 / 注册 / 改密 / 角色 / 用户管理等接口的正向、反向、越权用例 |
| 02 Agent 模块 | 41 | 会话 CRUD、多轮对话、分诊等，依赖 00 组产出的 token 与会话 |
| 03 关联校验 | 10 | 跨接口数据一致性校验（如会话归属、报告与订单关联） |
| 04 性能基线（默认禁用） | 3 | 仅做演示，需手动开启 |
| 05 清理（tearDown，默认禁用） | 3 | 删除测试期创建的会话与账号 |

## 三、执行方式

```bash
# 命令行无人值守执行（推荐，需先关闭 JMeter GUI，避免 GUI 保存覆盖脚本）
jmeter -n -t docs/jmeter/IMCS-接口测试-认证与Agent.jmx -l result.jtl -e -o report

# 只跑 Agent 组、脱离 00 前置：注入已存在的 token 与会话 id
jmeter -n -t docs/jmeter/IMCS-接口测试-认证与Agent.jmx \
  -Jtoken=<access_token> -Jthread_id=<会话id> -l agent.jtl
```

**环境要求**：JMeter 5.6.3、JDK 17+。脚本内嵌脚本为 **BeanShell**（非 Groovy）——JMeter 内置 Groovy 3.0.20 在 JDK 25 下会报 `Unsupported class file major version 69`，故全部脚本改写为 BeanShell。

**注意**：完整执行会真实写库（创建 `jt_*` 测试账号与会话）。执行完请开启清理线程组，或用 `python scripts/init_db.py --reset` 复原。

## 四、用例设计口径

- **接口用例**：以「6 类角色 × 67 个接口鉴权矩阵 + 预约/处方状态流转 + 等价类边界值」为骨架，区分正向、反向、越权、边界四类；反向用例固化期望状态码与错误码。
- **UI 用例**：按模块组织，标注优先级（P0/P1/P2），覆盖正常流、异常流、并发冲突与界面文案校验。
- **Agent 测试**：大模型输出不确定，采用四层确定性梯度——工具层（pytest 直调工具断言出入参）→ 图结构层（假模型注入断言 `active_workflow` 路由分支）→ 轨迹层（断言 `tool_calls` 序列与次数）→ 语义层（评委模型 / 人工抽检）。

## 五、已知约定

1. 期望 4xx 的反向用例，在**第一个断言**上启用 `Assertion.assume_success`（Ignore status）忽略状态码，否则 JMeter 会按 `isSuccessCode`（仅 200–399 成功）在断言前判失败。
2. 修改 `.jmx` 后必须先关闭 JMeter 再重新打开，否则 GUI 保存会用旧内存状态覆盖文件。
3. `*.xmind` 在 `.gitattributes` 中标记为 binary，避免换行转换损坏压缩包。
