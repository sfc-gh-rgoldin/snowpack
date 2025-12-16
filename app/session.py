"""Snowpark session management for Snowpack."""

import time
import logging
from functools import wraps
from typing import Optional, Tuple
import streamlit as st

logger = logging.getLogger(__name__)

AUTH_ERROR_CODES = {
    "390114": "Authentication token has expired",
    "390318": "Session token has expired",
    "390144": "Invalid authentication token",
}

CONNECTION_ERROR_CODES = {
    "08001": "Unable to establish connection",
    "08003": "Connection does not exist",
    "08004": "Connection rejected",
    "08006": "Connection failure",
}

MAX_RETRY_ATTEMPTS = 3
RETRY_BASE_DELAY = 1.0
RETRY_BACKOFF_MULTIPLIER = 2.0


def _is_network_policy_error(error_msg: str) -> bool:
    """Check if error is network policy/IP allowlist violation."""
    error_msg_lower = error_msg.lower()
    network_policy_indicators = [
        "not allowed to access",
        "ip/token",
        "network policy",
        "ip address",
        "allowlist",
        "whitelist",
    ]
    return any(indicator in error_msg_lower for indicator in network_policy_indicators)


def _is_auth_error(error_msg: str) -> bool:
    """Check if error is authentication-related (but not network policy)."""
    if _is_network_policy_error(error_msg):
        return False

    error_msg_lower = error_msg.lower()
    return any(
        code in error_msg or desc.lower() in error_msg_lower
        for code, desc in AUTH_ERROR_CODES.items()
    )


def _is_transient_error(error_msg: str) -> bool:
    """Check if error is transient and retryable."""
    transient_patterns = [
        "timeout",
        "connection reset",
        "temporarily unavailable",
        "503",
        "504",
    ]
    return any(pattern in error_msg.lower() for pattern in transient_patterns)


def _get_error_guidance(error_msg: str) -> str:
    """Provide user-actionable error guidance."""
    if _is_network_policy_error(error_msg):
        return (
            "🌐 **Network Policy Violation**\n\n"
            "Your IP address is not allowed to access Snowflake. This typically happens when:\n\n"
            "**Common Causes:**\n"
            "• VPN disconnected - Reconnect to your VPN\n"
            "• Network change - Switched WiFi or location\n"
            "• IP allowlist configured - Your current IP is not whitelisted\n\n"
            "**To Resolve:**\n"
            "1. **If using VPN:** Reconnect to your VPN\n"
            "2. Wait a few seconds for connection to stabilize\n"
            "3. Refresh this page\n\n"
            "If you're on the correct network and still seeing this, contact your Snowflake administrator to add your IP to the allowlist."
        )
    elif _is_auth_error(error_msg):
        return (
            "🔐 **Authentication Error**\n\n"
            "Your Snowflake session has expired. To resolve:\n"
            "1. Run `snow connection test` in your terminal\n"
            "2. Complete the authentication flow\n"
            "3. Refresh this page\n\n"
            "If the issue persists, check your connection configuration."
        )
    elif _is_transient_error(error_msg):
        return (
            "⚠️ **Connection Issue**\n\n"
            "Temporary network or service issue detected.\n"
            "The application will retry automatically.\n\n"
            "If this persists, check your network connection."
        )
    elif "permission" in error_msg.lower() or "privilege" in error_msg.lower():
        return (
            "🚫 **Permission Error**\n\n"
            "Your account lacks required privileges.\n"
            "Contact your Snowflake administrator for access."
        )
    else:
        return (
            "❌ **Connection Error**\n\n"
            "Unable to connect to Snowflake.\n"
            "Please check your connection settings and try again."
        )


def get_snowpark_session(retry_count: int = 0) -> Tuple[object, bool]:
    """Get Snowpark session - either from SiS or create local connection with retry."""
    is_sis = False

    try:
        from snowflake.snowpark.context import get_active_session

        session = get_active_session()
        is_sis = True
        logger.info("Connected via Streamlit in Snowflake (SiS)")
        return session, is_sis
    except Exception as e_sis:
        logger.debug(f"Not running in SiS: {e_sis}")

    try:
        from snowflake.snowpark import Session

        session = Session.builder.config("connection_name", "default").create()
        logger.info("Connected via local connection (default)")

        try:
            session.sql("USE ROLE SNOWPACK_ADMIN").collect()
            logger.info("Using role: SNOWPACK_ADMIN")
        except Exception as role_error:
            logger.warning(f"Could not set role SNOWPACK_ADMIN: {role_error}")

        return session, is_sis

    except Exception as e:
        error_msg = str(e)
        logger.error(f"Connection attempt {retry_count + 1} failed: {error_msg}")

        if retry_count < MAX_RETRY_ATTEMPTS and (
            _is_transient_error(error_msg) or _is_network_policy_error(error_msg)
        ):
            delay = RETRY_BASE_DELAY * (RETRY_BACKOFF_MULTIPLIER**retry_count)
            logger.info(
                f"Retrying in {delay}s... (network/transient error, attempt {retry_count + 1}/{MAX_RETRY_ATTEMPTS})"
            )
            time.sleep(delay)
            return get_snowpark_session(retry_count + 1)

        raise


def _validate_session(session: object) -> bool:
    """Validate session is alive with lightweight health check."""
    try:
        session.sql("SELECT 1").collect()
        return True
    except Exception as e:
        logger.warning(f"Session validation failed: {e}")
        return False


def _cleanup_session(session: Optional[object] = None):
    """Safely cleanup and remove session from state."""
    if session:
        try:
            if hasattr(session, "close"):
                session.close()
                logger.info("Session closed successfully")
        except Exception as e:
            logger.warning(f"Error closing session: {e}")

    if "snowpark_session" in st.session_state:
        del st.session_state.snowpark_session
    if "running_in_sis" in st.session_state:
        del st.session_state.running_in_sis


def get_session() -> Tuple[object, bool]:
    """Get or create session with automatic refresh on expiry."""

    if (
        "snowpark_session" not in st.session_state
        or "running_in_sis" not in st.session_state
    ):
        try:
            logger.info("Initializing new Snowpark session")
            st.session_state.snowpark_session, st.session_state.running_in_sis = (
                get_snowpark_session()
            )
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to initialize session: {error_msg}")

            guidance = _get_error_guidance(error_msg)
            st.error(guidance)

            with st.expander("🔍 Technical Details"):
                st.code(error_msg)

            st.stop()

    if not _validate_session(st.session_state.snowpark_session):
        logger.warning("Session validation failed, attempting refresh")
        _cleanup_session(st.session_state.snowpark_session)

        try:
            logger.info("Attempting session refresh")
            st.session_state.snowpark_session, st.session_state.running_in_sis = (
                get_snowpark_session()
            )
            logger.info("Session refresh successful")
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Session refresh failed: {error_msg}")

            guidance = _get_error_guidance(error_msg)
            st.error(guidance)

            with st.expander("🔍 Technical Details"):
                st.code(error_msg)

            st.stop()

    return st.session_state.snowpark_session, st.session_state.running_in_sis


def init_session() -> Tuple[object, bool]:
    """Initialize and return the session and SiS flag."""
    return get_session()


def with_connection_retry(func):
    """Decorator to automatically retry operations on connection failures."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        retry_count = 0

        while retry_count <= MAX_RETRY_ATTEMPTS:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_msg = str(e)
                logger.warning(
                    f"Operation failed (attempt {retry_count + 1}): {error_msg}"
                )

                if retry_count < MAX_RETRY_ATTEMPTS and (
                    _is_auth_error(error_msg)
                    or _is_transient_error(error_msg)
                    or _is_network_policy_error(error_msg)
                ):
                    _cleanup_session()
                    delay = RETRY_BASE_DELAY * (RETRY_BACKOFF_MULTIPLIER**retry_count)
                    logger.info(f"Retrying operation in {delay}s...")
                    time.sleep(delay)
                    retry_count += 1
                else:
                    raise

        raise RuntimeError(f"Operation failed after {MAX_RETRY_ATTEMPTS} attempts")

    return wrapper



