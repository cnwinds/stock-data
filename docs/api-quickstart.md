# A股数据平台 API 快速接入文档（外部系统）

这份文档面向外部系统对接，目标是 10 分钟内完成可用接入。

## 1. 基本信息
- Base URL: `http://<host>:8080/api/v1`
- 数据时区: `Asia/Shanghai`
- 返回格式: `application/json`
- 请求编码: `UTF-8`

## 2. 认证方式

### 2.1 推荐（原生接口）
- HTTP Header 传递业务侧密钥（后续启用）：
  - `X-API-KEY: <your-api-key>`

### 2.2 Tushare 兼容接口
- `POST /pro` 请求体内传 `token` 字段。

## 3. 统一响应约定

### 3.1 原生接口
- 成功：HTTP `200`
- 失败：HTTP `4xx/5xx`
- 每次响应都包含 `request_id`（用于排障追踪）

### 3.2 Tushare 兼容接口
```json
{
  "code": 0,
  "msg": "",
  "data": {
    "fields": ["..."],
    "items": [["..."]]
  },
  "request_id": "..."
}
```

## 4. 核心接口（推荐优先使用）

### 4.1 实时快照
- `GET /market/snapshot?symbol=000001.SZ`

示例：
```bash
curl -s "http://localhost:8080/api/v1/market/snapshot?symbol=000001.SZ"
```

典型返回：
```json
{
  "symbol": "000001.SZ",
  "price": 12.34,
  "volume": 1234567,
  "amount": 15246000,
  "bid1": 12.33,
  "ask1": 12.34,
  "asof_time": "2026-03-29T15:00:01+08:00",
  "source": "qmt",
  "is_final": false,
  "version": 3,
  "lag_ms": 22,
  "request_id": "..."
}
```

### 4.2 1分钟K线
- `GET /market/bars/1m?symbol=000001.SZ&limit=240`
- 可选参数：
  - `start`：ISO 时间，例如 `2026-03-27T09:30:00+08:00`
  - `end`：ISO 时间
  - `limit`：默认 `240`，最大 `5000`

示例：
```bash
curl -s "http://localhost:8080/api/v1/market/bars/1m?symbol=000001.SZ&limit=120"
```

说明：
- 若未启用 QMT 流服务，`1m` 数据可能为空（该接口主要由实时流驱动）。
- 在仅 Tushare 模式下，建议优先使用 `daily` 与 `snapshot`。

### 4.3 日线（融合后）
- `GET /market/daily?symbol=000001.SZ&start_date=20260101&end_date=20260329&limit=500`
- 日期格式：`YYYYMMDD`

示例：
```bash
curl -s "http://localhost:8080/api/v1/market/daily?symbol=000001.SZ&start_date=20260101&end_date=20260329"
```

### 4.4 数据状态（强烈建议接入）
- `GET /meta/data_status?symbol=000001.SZ`
- 用于感知 `qmt` 连通性、最新延迟、日线是否最终化。

示例：
```bash
curl -s "http://localhost:8080/api/v1/meta/data_status?symbol=000001.SZ"
```

## 5. Tushare兼容接口

### 5.1 统一入口
- `POST /pro`

示例（`daily`）：
```bash
curl -s -X POST "http://localhost:8080/api/v1/pro" \
  -H "Content-Type: application/json" \
  -d '{
    "api_name":"daily",
    "token":"your-token",
    "params":{"ts_code":"000001.SZ","start_date":"20260101","end_date":"20260329"},
    "fields":"ts_code,trade_date,open,high,low,close,vol,amount"
  }'
```

## 6. 字段语义（外部系统必读）
- `source`: 当前记录来源，`qmt/tushare/merged`
- `is_final`: 是否最终值
  - `false`: 盘中或临时封版
  - `true`: 已被官方口径最终化
- `version`: 修订版本，越大越新
- `lag_ms`: 读取时相对源时间的延迟

## 7. 错误码
- `0`: 成功（兼容接口）
- `1001`: 参数错误
- `1002`: 鉴权失败
- `2001`: 上游数据源不可用
- `3001`: 数据不存在
- `5000`: 系统内部错误

## 8. 外部系统高效接入建议
- 优先拉取 `snapshot`，按需请求 `1m/daily`，避免全量轮询。
- 对同一 symbol 做 300ms-1s 本地去抖，减少重复请求。
- 关键交易流程加读 `data_status`：当 `is_final=false` 时避免固化为最终账务。
- 建议记录 `request_id` 到调用日志，便于和平台联合排障。

## 9. 兼容性说明
- V1 以 `snapshot + 1m + daily + /pro` 为核心。
- 完整 OpenAPI 见：`docs/openapi.yaml`
- 详细 API 说明见：`docs/api-spec.md`
