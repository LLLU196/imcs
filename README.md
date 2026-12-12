# 智能医疗预约诊疗系统（IMCS）

面向患者、医生、检验科、收费员、药师和超级管理员的门诊一体化系统，打通智能分诊、预约挂号、医生接诊、检查申请、报告录入、AI 报告解读、病历、处方、收费和发药全流程。

## 技术栈

| 层次 | 选型 |
| --- | --- |
| Web 框架 | Python 3.12、FastAPI、SQLAlchemy 2.0 Async、Pydantic v2 |
| 数据存储 | PostgreSQL（业务库与 LangGraph 会话检查点）、Milvus（知识库向量检索） |
| 向量检索 | Milvus 稠密向量 + 内置 BM25 混合检索、gte-rerank-v2 重排、父子块召回 |
| 智能编排 | LangGraph StateGraph + Command 意图路由，DeepSeek 主模型、通义千问兜底 |
| 异步任务 | Celery + Redis（知识库入库、报告解读），无 Redis 时自动降级为进程内后台任务 |
| 前端 | Vue 3 + TypeScript + Element Plus + Vite + Pinia |
| 部署 | Docker Compose + Nginx |

## 目录结构

```
app/
  agents/        智能体编排：意图路由、分诊、报告解读工作流、工具集
  core/          配置、日志、鉴权、依赖注入、事件循环适配
  infra/         数据库、Redis、Milvus、检查点、统一 LLM 服务层
  modules/       业务模块：auth patient catalog appointment encounter lab pharmacy billing knowledge monitor ai
  rag/           文档切分入库、混合检索与父块回填
  tasks/         Celery 任务与本地调度
data/knowledge/  预置知识库文档（诊疗指南、检验参考区间）
scripts/         建表初始化脚本
web/             Vue 3 前端
```

## 本地启动

1. 准备依赖服务：PostgreSQL 16、Milvus 2.5+、Ollama（`ollama pull qwen3-embedding:0.6b`）。
2. 复制 `.env.example` 为 `.env`，填写数据库、Milvus、模型密钥。
3. 安装依赖并建表：

```bash
uv sync
python scripts/init_db.py --seed
```

4. 启动后端（Windows 下必须走这个入口，psycopg 异步连接池不支持 Proactor 事件循环）：

```bash
python -m app.main
```

5. 启动前端：

```bash
cd web
npm install
npm run dev
```

前端默认 `http://localhost:5273`，通过 Vite 代理访问 `http://127.0.0.1:8000`。接口文档在 `http://127.0.0.1:8000/docs`。

## 初始账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 超级管理员 | admin | Admin@123 |
| 患者 | patient01 / patient02 | Patient@123 |
| 医生 | doctor01 ~ doctor06 | Doctor@123 |
| 检验科 | lab01 | Lab@123 |
| 收费员 | cashier01 | Cashier@123 |
| 药师 | pharmacist01 | Pharm@123 |

## 部署（CentOS 虚拟机）

数据库与 Milvus 已经部署在虚拟机内，容器通过 `.env` 中的地址直连。Redis 由 Compose 提供：

```bash
docker compose up -d --build
docker compose exec api python scripts/init_db.py --seed
```

- 前端与反向代理：`http://<虚拟机IP>/`
- 后端接口：`http://<虚拟机IP>/api/`
- 数据初始化只需执行一次；`--reset` 会清空重建，同时删除向量集合与对话检查点，需要重新触发文档入库。

Nginx 对 `/api/ai/chat` 单独关闭了缓冲，保证流式响应不被攒包。

容器与 PostgreSQL、Milvus 不在同一网段，需要确认宿主机的 `pg_hba.conf` 允许 Docker 网段（默认 `172.17.0.0/16`）连接，Milvus 的 19530 端口也需对容器网段放开。

## 关键实现说明

- **统一 LLM 服务层**（`app/infra/llm.py`）：按用户按天统计 token 预算，超限直接拦截；调用带超时与重试，主模型失败自动切到通义千问；输出做敏感表述审核；每次调用写入 `ai_call_logs`，可在管理端监控页查看。
- **RAG 链路**（`app/rag/`）：Markdown 按标题切父块、递归切子块，子块入 Milvus 并保留 `parent_id`；检索时向量与 BM25 混合召回，再用 cross-encoder 重排，最后按父块回填上下文，避免切片割裂。
- **编排**（`app/agents/orchestrator.py`）：入口节点做意图识别并返回 `Command` 直接跳转分支；分诊与预约分支是带工具的子 Agent，报告解读是独立的四节点工作流（加载 → 检索 → 解读 → 兜底声明）。
- **异步任务**：报告出具后立即投递解读任务，`CELERY_TASK_ALWAYS_EAGER=true` 时在当前事件循环内后台执行，本地无 Redis 也能跑通。

## 测试资产

测试相关文件集中在 `docs/`，均为**测试资产，非业务代码**：

| 类型 | 路径 |
| --- | --- |
| 测试资产总说明 | `docs/TESTING.md` |
| 接口自动化脚本（JMeter，131 采样器 / 315 断言） | `docs/jmeter/IMCS-接口测试-认证与Agent.jmx` |
| 接口测试用例（XMind，103 条） | `docs/test-cases/IMCS-接口测试用例-登录与Agent.xmind` |
| UI 手工测试用例（XMind，173 条 / 17 模块） | `docs/test-cases/IMCS-UI测试用例-手动.xmind` |

