# A股数据平台架构设计（V1）

## 1. 目标与范围

### 1.1 业务目标
- 对外提供统一的 A 股数据服务，兼容 Tushare Pro 的核心调用方式。
- 以 Tushare 补齐历史与最终口径数据，以国金 QMT 提供盘中实时数据。
- 系统运行过程中持续发现并补齐新增数据，不停机。

### 1.2 V1 范围（已确认）
- 实时能力：快照 + 1 分钟 K 线（`snapshot + 1m`）。
- 查询目标：毫秒级（内网）。
- 覆盖标的：全 A 股股票。
- 存储方案：`Redis + ClickHouse + PostgreSQL`。

## 2. 架构总览

```text
                 +------------------------+
                 |   QMT Adapter (Win)    |
                 |  realtime snapshot feed|
                 +-----------+------------+
                             |
                             v
+-------------------+   +----+--------------------+   +------------------+
| Tushare Ingestor  +---> Stream / Merge Engine   +---> Serving Storage  |
| history + daily   |   | normalize + upsert + QC |   | Redis/CH/Postgres|
+---------+---------+   +----+--------------------+   +--------+---------+
          |                   |                                 |
          v                   v                                 v
   +------+-------------------+------+                 +--------+---------+
   |       Scheduler / Backfill DAG   |                 |   API Gateway   |
   | checkpoint / data_gap / task     |                 | REST + WS + Pro |
   +----------------------------------+                 +------------------+
```

## 3. 分层设计

### 3.1 数据分层
- Raw 层：保存源数据原始报文（JSON/Parquet），用于追溯和重放。
- Standard 层：统一字段、类型、主键语义，按 `symbol + time` 存储。
- Serving 层：面向 API 查询优化，聚焦毫秒级读取。

### 3.2 存储职责
- Redis：最新快照与热门 1m 缓存、短期会话和限流计数。
- ClickHouse：1m、daily 历史查询主存储。
- PostgreSQL：任务状态、检查点、映射关系、审计日志。

## 4. 双源融合规则

### 4.1 来源优先级
- 历史日线（`trade_date < today`）：Tushare 为最终值。
- 当日盘中：QMT 为主，`is_final=false`。
- 收盘到 Tushare 到达前：QMT 临时封版，`is_final=false`。
- Tushare 当日数据到达后：覆盖当日最终值，`is_final=true`，版本号递增。

### 4.2 统一返回字段
- `source`: `qmt` / `tushare` / `merged`
- `asof_time`: 数据源时间
- `is_final`: 是否最终值
- `version`: 修订版本
- `lag_ms`: 当前读取时延

### 4.3 代码映射
- 内部统一主键：`instrument_id`。
- 维护 `symbol_mapping` 表，关联 `ts_code` 与 `qmt_code`。

## 5. 在线补齐（不停机）

### 5.1 核心机制
- `source_checkpoint`：每个源、数据集、symbol、频率维度维护水位。
- `data_gap`：自动识别缺口（缺分钟、缺日线、异常值）。
- `backfill_task`：补齐任务队列，支持优先级和重试。

### 5.2 执行策略
- 盘中：QMT 流式更新快照与 1m。
- 收盘后：生成临时封版并触发缺口扫描。
- 夜间：Tushare 增量补齐 + 最终化覆盖。
- 凌晨：滑动窗口回补最近 N 天（默认 5 天）吸收迟到修订。

## 6. 性能与 SLA

### 6.1 V1 SLA（内网）
- 快照查询：`p99 <= 10ms`
- 1m 查询（最近 240 根）：`p99 <= 25ms`
- QMT 到 API 可见链路：`p99 <= 200ms`

### 6.2 关键手段
- 快照走 Redis 内存路径。
- 1m 使用 ClickHouse 主键排序 `symbol, bar_time`。
- 热门 symbols 做主动预热。

## 7. 可用性与降级
- QMT 断连：返回最近快照 + `is_stale=true` + 告警。
- Tushare 延迟：不阻断盘中数据服务，维持 QMT 输出。
- 数据冲突：超过阈值触发人工确认，不静默吞掉。

## 8. 安全与合规
- `TUSHARE_TOKEN`、QMT 连接凭证仅从环境变量读取。
- API key + HMAC 可扩展鉴权。
- 全链路审计日志（请求摘要、耗时、来源、版本）。

## 9. 部署拓扑
- QMT Adapter 建议与 QMT 客户端同机（Windows）。
- 核心服务建议 Linux 部署（Docker Compose 起步）。
- 通过内网专线或安全隧道连接 QMT Adapter。

