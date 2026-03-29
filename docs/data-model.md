# 数据模型设计（V1）

## 1. 设计原则
- 控制面与数据面分离：PostgreSQL 管任务和元数据，ClickHouse 管时序行情。
- 高频实时读写：Redis 缓存快照和热点 1m，保障毫秒级读。
- 全部写入幂等：关键表支持 UPSERT 或版本覆盖。
- 每个数据集都具备 `source / is_final / version / asof_time`。

## 2. PostgreSQL（控制面）

### 2.1 symbol_mapping
- 用途：统一 `instrument_id` 与 `ts_code`、`qmt_code` 映射。
- 关键约束：`ts_code`、`qmt_code` 唯一。

### 2.2 source_checkpoint
- 用途：维护各来源增量抓取水位。
- 粒度：`source + dataset + symbol + freq`

### 2.3 backfill_task
- 用途：补齐任务队列。
- 关键字段：`priority`、`status`、`retries`、`next_run_at`。

### 2.4 data_gap
- 用途：记录缺口检测结果，驱动 backfill。
- 状态：`open / processing / resolved / ignored`。

### 2.5 ingest_audit_log
- 用途：记录每次抓取统计与错误，支持审计与追溯。

## 3. ClickHouse（数据面）

### 3.1 market_snapshot_rt
- 存储实时快照历史（短期回溯）。
- 引擎：`ReplacingMergeTree(version)`。

### 3.2 market_bar_1m
- 存储 1 分钟 K 线。
- 分区：按月。
- 排序键：`(symbol, bar_time)`。

### 3.3 market_daily_merged
- 存储融合后的日线最终视图。
- 日终由 Tushare 覆盖最终化。

## 4. Redis（加速层）

### 4.1 快照缓存
- Key：`snap:{symbol}`（Hash）
- 字段：`price, volume, amount, bid1, ask1, asof_time, source, is_final, version`

### 4.2 热点 1m 缓存
- Key：`bar1m:hot:{symbol}`（List 或 Sorted Set）
- 内容：最近 N（默认 240）根 1m K 线，用于高频查询。

### 4.3 控制辅助
- 限流计数、实时健康状态、QMT 连接状态。

## 5. 关键索引与策略
- PostgreSQL `backfill_task(status, priority, next_run_at)` 复合索引保证抢任务效率。
- ClickHouse 表统一 `version` 字段支持后到数据修订。
- Redis key 采用 symbol 分桶，避免热点倾斜。

## 6. 数据生命周期
- Snapshot 历史保留期可设 7-30 天（在 ClickHouse）。
- 1m 与 daily 建议长期保存，用于回测和研究。
- Redis 仅保留实时/热点窗口，不承担长期归档职责。

