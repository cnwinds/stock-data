-- Control plane schema (PostgreSQL)

create extension if not exists pgcrypto;

create table if not exists symbol_mapping (
  instrument_id uuid primary key default gen_random_uuid(),
  ts_code varchar(16) unique not null,
  qmt_code varchar(32) unique,
  exchange varchar(8) not null,
  sec_name varchar(64),
  list_date date,
  delist_date date,
  status varchar(16) not null default 'listed',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_symbol_mapping_exchange on symbol_mapping(exchange);
create index if not exists idx_symbol_mapping_status on symbol_mapping(status);

create table if not exists source_checkpoint (
  source varchar(16) not null,
  dataset varchar(64) not null,
  symbol varchar(16) not null,
  freq varchar(16) not null,
  watermark_ts timestamptz,
  status varchar(16) not null default 'idle',
  last_error text,
  updated_at timestamptz not null default now(),
  primary key (source, dataset, symbol, freq)
);

create index if not exists idx_source_checkpoint_status on source_checkpoint(status);

create table if not exists backfill_task (
  id bigserial primary key,
  source varchar(16) not null,
  dataset varchar(64) not null,
  symbol varchar(16) not null,
  freq varchar(16) not null,
  start_ts timestamptz not null,
  end_ts timestamptz not null,
  priority smallint not null default 50,
  status varchar(16) not null default 'pending',
  retries smallint not null default 0,
  max_retries smallint not null default 5,
  next_run_at timestamptz not null default now(),
  worker_id varchar(64),
  idempotency_key varchar(256) not null,
  error_msg text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint uq_backfill_idempotency unique (idempotency_key)
);

create index if not exists idx_backfill_task_pick
  on backfill_task(status, priority asc, next_run_at asc, id asc);

create table if not exists data_gap (
  id bigserial primary key,
  dataset varchar(64) not null,
  symbol varchar(16) not null,
  freq varchar(16) not null,
  gap_start timestamptz not null,
  gap_end timestamptz not null,
  severity varchar(16) not null default 'medium',
  status varchar(16) not null default 'open',
  note text,
  detected_at timestamptz not null default now(),
  resolved_at timestamptz,
  unique (dataset, symbol, freq, gap_start, gap_end)
);

create index if not exists idx_data_gap_status on data_gap(status, severity);

create table if not exists ingest_audit_log (
  id bigserial primary key,
  source varchar(16) not null,
  dataset varchar(64) not null,
  symbol varchar(16),
  freq varchar(16),
  request_id varchar(64),
  start_ts timestamptz not null,
  end_ts timestamptz,
  rows_in integer not null default 0,
  rows_written integer not null default 0,
  status varchar(16) not null,
  error_msg text,
  created_at timestamptz not null default now()
);

create index if not exists idx_ingest_audit_log_source_dataset
  on ingest_audit_log(source, dataset, created_at desc);
