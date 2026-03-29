# API 设计说明（V1）

> 外部系统快速接入请先看：`docs/api-quickstart.md`

## 1. 协议约定
- 对外统一前缀：`/api/v1`
- 返回格式统一带 `request_id`
- 实时接口统一返回 `source/asof_time/is_final/version/lag_ms`

## 2. Tushare 兼容接口

### 2.1 `POST /api/v1/pro`
- 作用：兼容 Tushare Pro 调用方式。
- 请求字段：
  - `api_name`: 接口名（如 `daily`、`stock_basic`、`trade_cal`）
  - `token`: 客户端 token（平台侧鉴权）
  - `params`: 查询参数
  - `fields`: 返回字段列表（逗号分隔）
- 响应字段：
  - `code`, `msg`
  - `data.fields`
  - `data.items`

## 3. 原生实时接口

### 3.1 `GET /api/v1/market/snapshot`
- 参数：`symbol`
- 说明：返回最新快照。

### 3.2 `GET /api/v1/market/bars/1m`
- 参数：`symbol,start,end,limit`
- 说明：查询 1 分钟 K 线。

### 3.3 `GET /api/v1/market/daily`
- 参数：`symbol,start_date,end_date,limit`
- 说明：查询融合后的日线数据。

### 3.4 `GET /api/v1/meta/data_status`
- 参数：`symbol`
- 说明：返回来源健康、最终化状态和数据时延。

## 4. WebSocket（预留）
- `GET /api/v1/ws/snapshot`
- 订阅消息：`{"action":"subscribe","symbols":["000001.SZ"]}`
- 推送字段与 HTTP 快照一致。

## 5. 错误码（建议）
- `0`: 成功
- `1001`: 参数错误
- `1002`: 鉴权失败
- `2001`: 上游数据源不可用
- `3001`: 数据不存在
- `5000`: 系统内部错误

