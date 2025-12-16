-- Export current EDMUNDS table to a single CSV with header in stage
-- @Snowflake Docs: COPY INTO (external locations and stages)
-- @Snowflake Docs: TO_FILE (stage file handling reference)

USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Ensure stage exists (idempotent)
CREATE STAGE IF NOT EXISTS AUTOMOTIVE_SEMANTIC_STAGE;

-- Export as a single, uncompressed CSV with a header row
COPY INTO @AUTOMOTIVE_SEMANTIC_STAGE/edmunds_export/edmunds_export.csv
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS
FILE_FORMAT = (
  TYPE = CSV
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  NULL_IF = ('')
  EMPTY_FIELD_AS_NULL = FALSE
)
HEADER = TRUE
OVERWRITE = TRUE
SINGLE = TRUE;

-- Optional verification
LIST @AUTOMOTIVE_SEMANTIC_STAGE/edmunds_export;


