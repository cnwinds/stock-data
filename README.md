# AShare Data Platform

A 股数据平台（`Tushare 历史 + QMT 实时`），对外统一 API 服务。

## 核心能力
- 历史数据：Tushare 拉取 + 本地沉淀
- 实时数据：QMT 盘中接入
- 融合策略：历史以 Tushare 为最终口径，盘中以 QMT 为主
- 对外服务：Tushare 兼容接口 + 原生实时接口
- 存储架构：`Redis + ClickHouse + PostgreSQL`

## 文档入口
- 文档总索引：`docs/INDEX.md`
- 架构设计：`docs/architecture.md`
- 数据模型：`docs/data-model.md`
- 调度与补齐：`docs/dag.md`
- 外部快速接入：`docs/api-quickstart.md`
- API 详细说明：`docs/api-spec.md`
- OpenAPI：`docs/openapi.yaml`
- API 治理规范：`docs/api-governance.md`
- 认证与权限规范：`docs/api-auth-spec.md`
- SLA 与限流规范：`docs/api-sla-and-rate-limit.md`
- 错误/重试/幂等规范：`docs/api-error-retry-idempotency.md`
- 外部接入模板：`docs/external-integration-template.md`
- 发布与回滚清单：`docs/release-checklist.md`

## 本地启动

### 1) 启动基础组件
```bash
docker compose up -d
```

### 2) 配置环境变量
```bash
cp .env.example .env
```

将 `.env` 中 `TUSHARE_TOKEN` 改为你的 token。

### 3) 安装依赖
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

### 4) 启动 API
```bash
uvicorn services.api.app.main:app --host 0.0.0.0 --port 8080 --reload
```

### 5) 启动 ingest/stream（可选）
```bash
python -m services.ingest.app.main sync-stock-basic
python -m services.ingest.app.main sync-daily --symbol 000001.SZ --start-date 20250101 --end-date 20260329
python -m services.stream.app.main
```

## 当前开发状态
- 已完成：
  - 三库架构设计文档
  - API 对外接入文档与治理规范
  - SQL 初始化脚本（PostgreSQL / ClickHouse）
  - FastAPI 外部接口骨架
  - Tushare ingest 与 QMT stream runner 起步代码
- 待完成：
  - 真实 QMT SDK 适配
  - 回补任务 worker 与任务编排
  - 鉴权/配额/审计能力落库与联调

