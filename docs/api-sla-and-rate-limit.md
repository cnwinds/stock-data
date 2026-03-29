# API SLA 与限流规范（V1）

## 1. SLA 定义
- 服务可用性（月）：`>= 99.9%`
- 快照接口延迟（内网）：`p99 <= 10ms`
- 1m 查询（最近 240 根，内网）：`p99 <= 25ms`
- QMT 数据可见延迟：`p99 <= 200ms`

说明：公网调用延迟受网络影响，建议单独约定。

## 2. 限流模型
- 维度：`api_key + endpoint`
- 默认策略（建议初始值）：
  - `/market/snapshot`：100 req/s
  - `/market/bars/1m`：30 req/s
  - `/market/daily`：20 req/s
  - `/pro`：20 req/s

## 3. 配额模型
- 日调用总量按套餐控制（示例）：
  - Basic: 100,000/day
  - Pro: 1,000,000/day
  - Enterprise: 定制

## 4. 超限响应
- HTTP 状态：`429`
- 建议返回：
  - `code=1001`
  - `msg="rate limit exceeded"`
  - `Retry-After: <seconds>`

## 5. 客户端建议
- 对 `429` 使用指数退避：`200ms, 400ms, 800ms ...`，最大 5 次
- 对行情接口增加本地缓存和去抖（300ms-1s）
- 避免对全 A 股票做无差别轮询

## 6. 观测指标
- 每分钟请求量、错误率、P95/P99 延迟
- 每 key 的超限次数与失败原因
- 每 endpoint 的数据新鲜度（lag）

