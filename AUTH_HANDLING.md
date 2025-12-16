# Authentication Error Handling - Best Practices

## Overview

Enhanced authentication error handling for the Snowpack Streamlit application with automatic connection refresh, retry logic, and improved user guidance.

## Features

## Features

### 1. Comprehensive Error Detection

**Authentication Errors:**
- `390114` - Authentication token has expired
- `390318` - Session token has expired  
- `390144` - Invalid authentication token

**Connection Errors:**
- `08001` - Unable to establish connection
- `08003` - Connection does not exist
- `08004` - Connection rejected
- `08006` - Connection failure

**Network Policy Violations (VPN Issues):**
- Detects IP allowlist violations
- Identifies "not allowed to access" errors
- Recognizes network policy restrictions
- Distinguishes VPN disconnection from auth expiration

### 2. Automatic Connection Refresh

When session validation fails, the system automatically:
- Cleans up the expired session
- Attempts to create a new connection
- Maintains session state consistency
- Logs all retry attempts

### 3. Intelligent Retry with Exponential Backoff

For transient errors (timeouts, network issues), automatic retry with:
- Max 3 retry attempts (configurable)
- Base delay: 1 second
- Backoff multiplier: 2x (1s → 2s → 4s)
- Only retries on recoverable errors

### 4. User-Friendly Error Messages

Context-aware error messages provide specific guidance:

**Network Policy Violation (VPN Issue):**
```
🌐 Network Policy Violation

Your IP address is not allowed to access Snowflake. This typically happens when:

Common Causes:
• VPN disconnected - Reconnect to your VPN
• Network change - Switched WiFi or location
• IP allowlist configured - Your current IP is not whitelisted

To Resolve:
1. If using VPN: Reconnect to your VPN
2. Wait a few seconds for connection to stabilize
3. Refresh this page

If you're on the correct network and still seeing this, contact your 
Snowflake administrator to add your IP to the allowlist.
```

**Authentication Error:**
```
🔐 Authentication Error

Your Snowflake session has expired. To resolve:
1. Run `snow connection test` in your terminal
2. Complete the authentication flow
3. Refresh this page

If the issue persists, check your connection configuration.
```

**Transient Connection Issue:**
```
⚠️ Connection Issue

Temporary network or service issue detected.
The application will retry automatically.

If this persists, check your network connection.
```

**Permission Error:**
```
🚫 Permission Error

Your account lacks required privileges.
Contact your Snowflake administrator for access.
```

### 5. Structured Logging

All connection events are logged with context:

```python
logger.info("Connected via local connection (default)")
logger.warning("Session validation failed, attempting refresh")
logger.error(f"Connection attempt {retry_count + 1} failed: {error_msg}")
```

### 6. Connection Health Validation

Lightweight health check before operations:
```python
def _validate_session(session: object) -> bool:
    """Validate session is alive with lightweight health check."""
    session.sql("SELECT 1").collect()
```

## Usage

### Basic Session Initialization

```python
from app.session import init_session

# Initialize session with automatic error handling
session, is_sis = init_session()
```

### Using the Retry Decorator

For critical operations that should auto-retry on connection failures:

```python
from app.session import with_connection_retry, get_session

@with_connection_retry
def fetch_critical_data():
    session, _ = get_session()
    return session.sql("SELECT * FROM critical_table").collect()

# Automatically retries on auth/transient errors
data = fetch_critical_data()
```

### Manual Session Management

```python
from app.session import get_session

# Get existing or create new session
session, is_sis = get_session()

# Use session
result = session.sql("SELECT CURRENT_TIMESTAMP()").collect()
```

## Configuration

Settings in `app/config.py`:

```python
# Session management configuration
SESSION_MAX_RETRY_ATTEMPTS = 3
SESSION_RETRY_BASE_DELAY = 1.0
SESSION_RETRY_BACKOFF_MULTIPLIER = 2.0
SESSION_VALIDATION_ENABLED = True
```

## Error Handling Flow

```
┌─────────────────────────┐
│  User Request Received  │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│  Session Exists?        │
├─────────────────────────┤
│  No: Create new session │
│  Yes: Validate session  │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│  Validation Passed?     │
└───────────┬─────────────┘
            │
      ┌─────┴─────┐
      │           │
     Yes         No
      │           │
      ▼           ▼
  ┌────────┐  ┌──────────────────┐
  │Success │  │ Cleanup + Refresh │
  └────────┘  └─────────┬────────┘
                        │
                        ▼
              ┌──────────────────┐
              │ Retry Successful? │
              └─────────┬────────┘
                        │
                  ┌─────┴─────┐
                  │           │
                 Yes         No
                  │           │
                  ▼           ▼
              ┌────────┐  ┌─────────────┐
              │Success │  │ Show Error  │
              └────────┘  │ & Guidance  │
                          └─────────────┘
```

## Best Practices

1. **Always use `init_session()` or `get_session()`** - Never create sessions manually
2. **Use `@with_connection_retry` for critical operations** - Adds automatic recovery
3. **Monitor logs** - Check for auth patterns indicating config issues
4. **Set appropriate timeouts** - Balance between responsiveness and retry attempts
5. **Test with expired credentials** - Validate error handling works as expected

## Troubleshooting

### Issue: Network Policy Violation / VPN Disconnected

**Symptoms:** Error message about IP not allowed to access Snowflake, error code 250001 or 08001

**Solutions:**
1. **Check VPN connection:** Ensure you're connected to the required VPN
2. **Verify network:** Confirm you're on the correct WiFi/network
3. **Wait for retry:** The app will automatically retry (gives time to reconnect VPN)
4. **Check IP allowlist:** Contact Snowflake admin if your IP needs whitelisting
5. **Verify account URL:** Ensure connecting to correct Snowflake account

**Example Error:**
```
250001 (08001): Failed to connect to DB: ...
Incoming request with IP/Token 73.15.210.19 is not allowed to access Snowflake.
```

### Issue: Repeated Authentication Failures

**Symptoms:** User sees auth error repeatedly despite running `snow connection test`

**Solutions:**
1. Verify connection configuration: `snow connection list`
2. Test connection directly: `snow connection test`
3. Check if PAT/password has been revoked
4. Verify network connectivity to Snowflake account

### Issue: Slow Page Loads

**Symptoms:** Application hangs before showing error message

**Solutions:**
1. Reduce `SESSION_MAX_RETRY_ATTEMPTS` if network is unstable
2. Decrease `SESSION_RETRY_BASE_DELAY` for faster failure detection
3. Check Snowflake warehouse availability and quotas

### Issue: Session State Corruption

**Symptoms:** Unexpected errors about missing session state

**Solutions:**
1. Ensure `_cleanup_session()` is called on all error paths
2. Check that session state keys match: `snowpark_session`, `running_in_sis`
3. Clear browser cache and restart Streamlit

## Implementation Details

### File Structure
```
snowpack/app/
├── session.py          # Core session management with error handling
├── config.py           # Configuration constants
└── snowpack_app.py     # Main application using session management
```

### Key Functions

- `get_snowpark_session(retry_count)` - Creates session with retry logic
- `_validate_session(session)` - Lightweight health check
- `_cleanup_session(session)` - Safe session cleanup
- `get_session()` - Get/create session with auto-refresh
- `with_connection_retry(func)` - Decorator for auto-retry
- `_is_network_policy_error(error_msg)` - Detect IP allowlist/VPN issues
- `_is_auth_error(error_msg)` - Detect authentication errors (excluding network policy)
- `_is_transient_error(error_msg)` - Detect retryable errors
- `_get_error_guidance(error_msg)` - Provide user guidance

## Testing Recommendations

1. **Network Policy Violation Test**
   - Disconnect from VPN while app is running
   - Verify network policy error message displayed
   - Verify automatic retry activates
   - Reconnect VPN and confirm recovery

2. **Expired Token Test**
   - Let PAT expire naturally
   - Verify error message and guidance displayed
   - Verify refresh after re-authentication

2. **Network Failure Test**
   - Simulate network interruption (disconnect WiFi briefly)
   - Verify retry logic activates
   - Verify eventual recovery or clear error

3. **Permission Error Test**
   - Use account without required privileges
   - Verify permission-specific guidance shown

4. **Transient Error Test**
   - Simulate warehouse suspension/resumption
   - Verify automatic retry and recovery

## Migration Notes

**Before (Old Implementation):**
```python
# Simple error detection, manual intervention required
if "390114" in error_msg or "Authentication token has expired" in error_msg:
    st.error("Auth expired. Run snow connection test.")
```

**After (New Implementation):**
```python
# Comprehensive error detection, automatic refresh, user guidance
guidance = _get_error_guidance(error_msg)
st.error(guidance)  # Context-aware message
with st.expander("🔍 Technical Details"):
    st.code(error_msg)  # Full error for debugging
```

## Additional Resources

- [Snowflake Error Codes](https://docs.snowflake.com/en/user-guide/error-codes)
- [Snowflake Python Connector Authentication](https://docs.snowflake.com/en/developer-guide/python-connector/python-connector-connect)
- [Streamlit Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)
