# 外部系统接入模板（可直接复用）

## 1. 调用前准备
- 申请 `api_key`（以及签名 secret，若启用）
- 确认接入环境 Base URL
- 确认调用频率与日配额

## 2. 最小调用链路
1. 调 `GET /api/v1/meta/data_status?symbol=000001.SZ` 检查可用性
2. 调 `GET /api/v1/market/snapshot?symbol=000001.SZ` 获取实时值
3. 调 `GET /api/v1/market/bars/1m?...` 拉取短周期历史
4. 调 `GET /api/v1/market/daily?...` 拉取日线

## 3. 异常处理模板
- 若返回 `429`：指数退避并记录告警
- 若返回 `2001`：切换兜底策略（使用本地缓存）
- 若返回 `5000`：重试后上报 `request_id`

## 4. 数据消费规则
- `is_final=false`：仅用于盘中展示或临时决策
- `is_final=true`：可用于落账与归档
- `version` 变大表示数据修订，需要覆盖旧值

## 5. 日志规范
每次调用记录：
- 请求时间
- endpoint
- symbol
- http_status
- code
- latency_ms
- request_id

