-- Upload semantic model YAML to stage (uncompressed)
-- @Snowflake Docs: PUT (upload file to stage), ALTER STAGE DIRECTORY, LIST

USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

CREATE STAGE IF NOT EXISTS AUTOMOTIVE_SEMANTIC_STAGE;
ALTER STAGE AUTOMOTIVE_SEMANTIC_STAGE SET DIRECTORY = (ENABLE = TRUE);

-- Upload the YAML file from local filesystem to the stage uncompressed
-- Note: Requires Snow CLI context with proper credentials and file access
PUT 'file:///Users/rgoldin/Programming/Automotive Concierge/automotive_semantic.yaml' @AUTOMOTIVE_SEMANTIC_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Verify file presence
LIST @AUTOMOTIVE_SEMANTIC_STAGE;


