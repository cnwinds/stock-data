-- Data plane schema (ClickHouse)

create table if not exists market_snapshot_rt (
  symbol String,
  exch_ts DateTime64(3, 'Asia/Shanghai'),
  recv_ts DateTime64(3, 'Asia/Shanghai'),
  price Float64,
  bid1 Float64,
  ask1 Float64,
  volume Float64,
  amount Float64,
  source LowCardinality(String),
  is_final UInt8,
  is_stale UInt8,
  version UInt64,
  asof_time DateTime64(3, 'Asia/Shanghai')
)
engine = ReplacingMergeTree(version)
partition by toYYYYMM(exch_ts)
order by (symbol, exch_ts)
settings index_granularity = 8192;

create table if not exists market_bar_1m (
  symbol String,
  bar_time DateTime('Asia/Shanghai'),
  open Float64,
  high Float64,
  low Float64,
  close Float64,
  volume Float64,
  amount Float64,
  vwap Float64,
  source LowCardinality(String),
  is_final UInt8,
  version UInt64,
  asof_time DateTime64(3, 'Asia/Shanghai')
)
engine = ReplacingMergeTree(version)
partition by toYYYYMM(bar_time)
order by (symbol, bar_time)
settings index_granularity = 8192;

create table if not exists market_daily_merged (
  symbol String,
  trade_date Date,
  open Float64,
  high Float64,
  low Float64,
  close Float64,
  pre_close Float64,
  change Float64,
  pct_chg Float64,
  volume Float64,
  amount Float64,
  adj_factor Float64,
  source LowCardinality(String),
  is_final UInt8,
  version UInt64,
  asof_time DateTime64(3, 'Asia/Shanghai')
)
engine = ReplacingMergeTree(version)
partition by toYYYYMM(trade_date)
order by (symbol, trade_date)
settings index_granularity = 8192;
