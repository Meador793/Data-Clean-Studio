# 08 — In-Warehouse AI Cleaning

Running AI **where the data lives** avoids exports, keeps governance (masking, access policies) in force, and turns cleaning into one SQL statement.

## Platform options (names change often, so check current docs)
| Platform | Options |
|---|---|
| Snowflake | **Cortex AI functions** (e.g., `AI_COMPLETE`, `AI_CLASSIFY`, `AI_FILTER`, `AI_EXTRACT`; older `SNOWFLAKE.CORTEX.*` names), embeddings + vector similarity |
| BigQuery | **BigQuery ML / AI functions** (`AI.GENERATE`, `ML.GENERATE_TEXT` with remote Vertex AI models, `ML.GENERATE_EMBEDDING`), `VECTOR_SEARCH` |
| Databricks | **AI Functions** (`ai_query`, `ai_classify`, `ai_extract`, `ai_fix_grammar`, `ai_similarity`, etc.), Model Serving endpoints, Vector Search |
| Fabric | **Fabric AI functions** in notebooks (pandas/Spark) backed by Azure OpenAI; Copilot |
| Redshift | Redshift ML with Amazon Bedrock integration (`CREATE MODEL` with a Bedrock LLM), Lambda UDFs |
| Athena / EMR | Lambda UDFs or Spark jobs calling Amazon Bedrock; batch inference jobs |

## Cost-safe pattern: distinct values + mapping table
```sql
-- 1. only values not yet mapped
CREATE TEMP TABLE to_map AS
SELECT DISTINCT LOWER(TRIM(raw_category)) AS raw_value
FROM silver.products p
LEFT JOIN ref.category_map m ON LOWER(TRIM(p.raw_category)) = m.raw_value
WHERE m.raw_value IS NULL AND p.raw_category IS NOT NULL;

-- 2. classify (Snowflake example; swap the function per platform)
INSERT INTO ref.category_map (raw_value, clean_value, method, model_version, mapped_at)
SELECT raw_value,
       AI_CLASSIFY(raw_value, ['Electronics','Apparel','Home','Grocery','UNKNOWN']):labels[0]::STRING,
       'llm', '<pinned-model>', CURRENT_TIMESTAMP()
FROM to_map;

-- 3. apply deterministically
SELECT p.*, COALESCE(m.clean_value, 'UNMAPPED') AS category
FROM silver.products p LEFT JOIN ref.category_map m ON LOWER(TRIM(p.raw_category)) = m.raw_value;
```
(Verify the exact return structure of your platform's classify function.)

## Rules
1. **Distinct values only;** never call an AI function per row on large tables.
2. **Constrain outputs** (label lists, JSON schemas) and include `UNKNOWN`.
3. **Pin model versions** and record them in the mapping table.
4. **Human review band** for low-confidence results; reviewed rows become a golden test set.
5. **Respect masking:** AI functions run under the caller's role; don't grant broader roles to make AI cleaning "work".
6. **Prefer AI-generated rules** (regex/CASE) that are reviewed once and run deterministically for repeating patterns.
7. **Budget:** dev runs with `LIMIT`; track credits/tokens per job; alert on spikes, since spikes usually mean drift (many new unseen values).
