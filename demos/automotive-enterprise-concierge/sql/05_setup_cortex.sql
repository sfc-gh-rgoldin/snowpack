-- Cortex components: Search service, semantic views, agent
-- @Snowflake Docs: Cortex Search, Cortex Analyst semantics, Cortex Agent

USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Semantic views for Analyst
CREATE OR REPLACE VIEW CUSTOMER_SALES_VIEW AS
SELECT 
    c.CUSTOMER_ID,
    c.FULL_NAME,
    c.DEALERSHIP_ID,
    d.DEALERSHIP_NAME,
    d.REGION,
    d.CURRENT_DMS,
    s.VEHICLE_MODEL,
    s.VEHICLE_CATEGORY,
    s.SALE_DATE,
    s.SALE_AMOUNT
FROM CUSTOMERS c
JOIN DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
LEFT JOIN SALES_HISTORY s ON c.CUSTOMER_ID = s.CUSTOMER_ID;

CREATE OR REPLACE VIEW CUSTOMER_SERVICE_VIEW AS
SELECT 
    c.CUSTOMER_ID,
    c.FULL_NAME,
    d.DEALERSHIP_NAME,
    d.REGION,
    sv.SERVICE_DATE,
    sv.DAYS_SINCE_LAST_SERVICE,
    sv.WARRANTY_EXPIRES_DATE,
    sv.SERVICE_TYPE
FROM CUSTOMERS c
JOIN DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
LEFT JOIN SERVICE_HISTORY sv ON c.CUSTOMER_ID = sv.CUSTOMER_ID;

-- Cortex Search service on EDMUNDS reviews combined text
-- NOTE: Syntax may vary by account/region; consult @Snowflake Docs
CREATE OR REPLACE CORTEX SEARCH SERVICE AUTOMOTIVE_NOTES_SEARCH
ON REVIEW_COMBINED
ATTRIBUTES CUSTOMER_ID, REVIEW_TITLE, VEHICLE_TITLE, RATING
WAREHOUSE = COMPUTE_WH
TARGET_LAG = '1 minute'
AS (
    SELECT REVIEW_COMBINED, CUSTOMER_ID, REVIEW_TITLE, VEHICLE_TITLE, RATING
    FROM EDMUNDS_REVIEWS_VIEW
);

-- Cortex Agent with tools
-- NOTE: This uses the new AGENT syntax (not CORTEX AGENT). Ensure AGENT feature is enabled.
CREATE OR REPLACE AGENT AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_ENTERPRISE_CONCIERGE 
WITH PROFILE = '{"display_name":"Automotive Concierge"}' 
COMMENT = $$Automotive agent for corporate executives at automotive dealership groups.$$
FROM SPECIFICATION $$
{
  "models": {"orchestration": "auto"},
  "instructions": {
    "response": "Anytime you show a dealership name in the response text, note which DMS it uses. If the query doesn't return the DMS directly, use the following information:\n\nCDK Global:\nChevy Denver (CDK)\nKia Spokane (CDK)\nMazda San Jose (CDK)\nToyota Seattle (CDK)\n\nPinewood.ai:\nBMW Phoenix (Pinewood.ai)\nFord of Portland (Pinewood.ai)\nHyundai Fresno (Pinewood.ai)\nNissan Las Vegas (Pinewood.ai)\n\nDealertrack:\nHonda Boise (Dealertrack)\nSubaru Sacramento (Dealertrack)",
    "orchestration": "When the user asks about reviews, look at the Edmunds table. But if they want to find reviews with specific words use the Review Search tool.",
    "sample_questions": [
      {"question": "Which dealerships have the highest predicted demand for the SUV category in the coming quarter, and show me the top 15 most promising customer leads for each location?"},
      {"question": "Which dealerships are using which DMS?"},
      {"question": "Where to send next-quarter SUV/compact inventory? Who are the best leads per store?"},
      {"question": "Which reviews mention the transmission on the rogue?"},
      {"question": "Who is most at risk and why? How do we act this week?"},
      {"question": "Show the top 20 customers in the NORTHWEST region by churn risk score and reasons."},
      {"question": "Which dealerships have customers with warranties expiring in the next 90 days?"},
      {"question": "Which dealerships have customers with >540 days since last service?"},
      {"question": "How many customers have visited multiple dealerships that utilize different DMS systems? And do these customers have different propensity scores or churn risk than other customers?"},
      {"question": "For the most at risk customers, show last service date, service gap, warranty window, and a recommended action."}
    ]
  },
  "tools": [
    {
      "tool_spec": {
        "type": "cortex_analyst_text_to_sql",
        "name": "Structured_Data_Tool",
        "description": "Automotive dealership enterprise data including dealerships, customers, sales, service, propensity scores, and churn risk across multiple DMS systems (Pinewood.ai, CDK, Dealertrack)."
      }
    },
    {
      "tool_spec": {
        "type": "cortex_search",
        "name": "Review_Search",
        "description": "Customer reviews for vehicles and service from Edmunds data"
      }
    },
    {
      "tool_spec": {
        "type": "generic",
        "name": "Churn_Prediction",
        "description": "Retrieves churn risk assessment for a customer including risk score, risk level, and contributing reasons.",
        "input_schema": {
          "type": "object",
          "properties": {
            "customer_id": {
              "description": "The customer id for the churn prediction.",
              "type": "number"
            }
          },
          "required": ["customer_id"]
        }
      }
    },
    {
      "tool_spec": {
        "type": "generic",
        "name": "Propensity_Prediction",
        "description": "Retrieves a customer's propensity score for a specific vehicle category for targeted marketing and sales.",
        "input_schema": {
          "type": "object",
          "properties": {
            "customer_id": {
              "description": "The id of the customer.",
              "type": "number"
            },
            "vehicle_category": {
              "description": "Vehicle category (e.g., SUV, COMPACT SUV, COMPACT, TRUCK, SEDAN)",
              "type": "string"
            }
          },
          "required": ["customer_id", "vehicle_category"]
        }
      }
    }
  ],
  "tool_resources": {
    "Churn_Prediction": {
      "execution_environment": {
        "query_timeout": 60,
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "identifier": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_CHURN_RISK",
      "name": "GET_CHURN_RISK(NUMBER)",
      "type": "function"
    },
    "Propensity_Prediction": {
      "execution_environment": {
        "query_timeout": 300,
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "identifier": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_PROPENSITY_SCORE",
      "name": "GET_PROPENSITY_SCORE(NUMBER, VARCHAR)",
      "type": "function"
    },
    "Review_Search": {
      "max_results": 4,
      "name": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH",
      "title_column": "REVIEW_TITLE"
    },
    "Structured_Data_Tool": {
      "execution_environment": {
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "semantic_model_file": "@AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE/automotive_semantic.yaml"
    }
  }
}
$$;

-- Basic validations
SHOW VIEWS LIKE 'CUSTOMER_%_VIEW';
-- Example calls may require account-specific functions
-- SELECT CORTEX_SEARCH('AUTOMOTIVE_NOTES_SEARCH', 'suv OR compact');


