# 在线补齐任务 DAG 设计（V1）

## 1. 任务节点
- `sync_symbol_mapping`: 同步股票基础信息及代码映射。
- `ingest_qmt_snapshot_stream`: 盘中实时快照入流。
- `build_1m_bar`: 基于快照聚合 1m。
- `scan_intraday_gap`: 盘中缺口扫描。
- `seal_day_temp`: 收盘后临时封版。
- `ingest_tushare_daily`: 夜间增量抓取 Tushare。
- `finalize_daily_merge`: 覆盖当日最终值并升版本。
- `scan_recent_window_gap`: 凌晨滑动窗口回补扫描。
- `dispatch_backfill_tasks`: 派发补齐任务。
- `run_backfill_worker`: 消费补齐任务。
- `quality_check`: 完整性与一致性校验。

## 2. 执行时序（北京时间）
- 09:15-15:05：
  - 实时链路运行：`ingest_qmt_snapshot_stream -> build_1m_bar`
  - 每 1 分钟：`scan_intraday_gap`
- 15:10：`seal_day_temp`
- 19:00：`ingest_tushare_daily -> finalize_daily_merge`
- 02:00：`scan_recent_window_gap -> dispatch_backfill_tasks -> run_backfill_worker -> quality_check`

## 3. backfill_task 状态机
- `pending`: 新任务入队。
- `running`: worker 已领取。
- `retry_wait`: 失败后等待重试。
- `succeeded`: 任务完成。
- `failed`: 达到重试上限。
- `canceled`: 手工取消。

状态迁移：
- `pending -> running`
- `running -> succeeded`
- `running -> retry_wait`
- `retry_wait -> pending`
- `running/retry_wait -> failed`
- `pending/running/retry_wait -> canceled`

## 4. 幂等与并发控制
- 领取任务使用 PostgreSQL `FOR UPDATE SKIP LOCKED`。
- 每条任务具备幂等 key：`source+dataset+symbol+freq+start_ts+end_ts`。
- 写入 ClickHouse 使用 ReplacingMergeTree(version) 保证重复执行安全。
- Redis 更新快照时按版本比较，避免低版本覆盖高版本。

## 5. 告警策略
- QMT 断连超过 10 秒：`critical`。
- 当日核心股票缺 1m 超过 3 根：`high`。
- 日终融合偏差（close 偏差 > 0.3%）：`high`。
- backfill 失败率 > 5%：`high`。

