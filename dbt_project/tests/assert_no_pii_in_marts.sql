-- Privacy guard: PII may exist in raw/staging extracts but must never reach a
-- published mart. If this returns rows, the test fails.
select
    table_schema,
    table_name,
    column_name
from information_schema.columns
where table_schema = 'marts'
  and regexp_matches(
      lower(column_name),
      '(^|_)(email|phone|address|ip|ip_address|full_name|date_of_birth)($|_)'
  )
