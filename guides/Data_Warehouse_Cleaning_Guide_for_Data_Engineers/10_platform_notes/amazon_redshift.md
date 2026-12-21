# Amazon Redshift

**Strengths:** `QUALIFY`, `MERGE`, `SUPER` type for semi-structured data, materialized views (incremental refresh), Redshift Spectrum for lake data, zero-ETL integrations, Redshift ML (including Bedrock LLMs), `CONVERT_TIMEZONE`.

**Gotchas**
- PRIMARY KEY / UNIQUE / FOREIGN KEY are **informational only**, and the planner may *trust* them. Declaring a PK that isn't actually unique can produce **wrong query results**. Test before declaring.
- Safe-cast functions are limited compared with other engines (check your version for `TRY_CAST`). Use regex guards and quarantine.
- `COPY` options matter for messy files: `ACCEPTINVCHARS`, `MAXERROR`, `EMPTYASNULL`, `BLANKSASNULL`, `TRIMBLANKS`, `TIMEFORMAT 'auto'`. Check `STL_LOAD_ERRORS` / `SYS_LOAD_ERROR_DETAIL` for rejected rows and route them to quarantine.
- `MAXERROR` > 0 **silently skips** bad rows unless you read the error tables.
- VARCHAR length is in **bytes**; multi-byte UTF-8 strings can overflow.
- Large `DELETE`/`UPDATE` leave dead rows. Run `VACUUM`/`ANALYZE` (often automatic).
- Distribution/sort keys affect dedup window performance: distribute on the dedup key when possible.
