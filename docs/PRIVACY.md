# Privacy and sensitive data

## The data is synthetic

- 2,500 members, 9,000 listings and ~1,500 reports are generated locally.
- Emails use the reserved `.test` domain (`member000001@example.test`).
- Phone numbers are fake.
- No real marketplace data, member data or personal data is used.
- This project is not affiliated with any marketplace operator.

Even though the data is fake, the project is designed as if the PII were real,
because that is the part worth demonstrating.

## PII lifecycle

| Layer | Contains PII? | Why |
|---|---|---|
| `raw.members` | **yes** — synthetic email and phone | represents a landing zone from an operational system |
| `stg_members` | no | select list deliberately excludes email and phone |
| `dim_members` | no | built from `stg_members` |
| facts and marts | no | built from staging/dimensions |
| dashboard / report | no | read marts only; no member identifiers |

The raw PII exists on purpose. It makes the boundary visible and testable rather
than assuming it away.

## The executable guard

`dbt_project/tests/assert_no_pii_in_marts.sql` scans
`information_schema.columns` for the `marts` schema and looks for PII-shaped
column names:

```sql
where table_schema = 'marts'
  and regexp_matches(
      lower(column_name),
      '(^|_)(email|phone|address|ip|ip_address|full_name|date_of_birth)($|_)'
  )
```

The test returns rows if a violation exists, so `dbt build` fails. It runs in CI.
This is a small example of turning a privacy requirement into an automated control.

## GDPR-oriented design choices

The project is a demo, not a compliance artefact, but the choices map to familiar
principles:

- **Data minimisation:** raw PII is not propagated; marts use opaque IDs.
- **Purpose limitation:** the raw PII exists only to demonstrate the boundary; the
  analytics use case does not need it.
- **Storage limitation:** the local DuckDB file is generated on demand and
  gitignored; it can be deleted with `make clean`.
- **Integrity and confidentiality:** the published layer contains no direct
  identifiers; access to raw would be restricted in a real environment.
- **Accountability:** the privacy test, model docs and this document record the
  intended boundary.
- **No special-category data:** the generator does not create health, ethnicity,
  religion or other special-category attributes.

## Production additions

If this were a real marketplace dataset, I would add:

1. **Column-level security** on raw member attributes (Snowflake masking policies,
   BigQuery policy tags, or equivalent).
2. **Role-based access**: analysts read marts; only the ingestion service reads raw.
3. **Retention and deletion jobs** for raw extracts, with lineage so deletions
   propagate to downstream tables.
4. **A DPIA / record of processing** covering trust and safety analytics.
5. **Pseudonymisation at ingestion** where the use case does not need direct
   identifiers.
6. **Audit logging** for access to sensitive tables.
7. **Data contracts** so a new source cannot silently add a PII column.
8. **Synthetic or masked data in lower environments**, never production PII.

## What not to do

- Do not join raw PII into a mart “just for a dashboard filter”.
- Do not rely on a naming convention alone; enforce it with a test.
- Do not put member-level identifiers in a broadly shared scorecard or JSON file.
- Do not treat “synthetic data” as a reason to skip the privacy design; the design
  is the point.
