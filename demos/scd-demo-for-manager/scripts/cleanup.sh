#!/bin/bash

# =====================================================
# SCD Type 2 Demo - Cleanup Script
# =====================================================

echo "🧹 Starting SCD Demo cleanup..."
echo ""

# Check if snow CLI is available
if ! command -v snow &> /dev/null; then
    echo "❌ Error: Snowflake CLI (snow) not found"
    echo "Please install it or run cleanup.sql manually"
    exit 1
fi

echo "⚠️  WARNING: This will remove:"
echo "   - Database: SCD_DEMO_DB (and all contents)"
echo "   - Task: PROCESS_PRODUCT_SCD"
echo "   - Streamlit App: SCD_DEMO_APP"
echo "   - All schemas, tables, streams, views, procedures"
echo ""
read -p "Continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "❌ Cleanup cancelled"
    exit 0
fi

echo ""
echo "🔄 Executing cleanup SQL..."

# Get the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Run the cleanup SQL from the same directory
snow sql -f "$SCRIPT_DIR/cleanup.sql"

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Cleanup complete!"
    echo ""
    echo "Resources removed:"
    echo "  ✓ Task suspended and dropped"
    echo "  ✓ Streamlit app removed"
    echo "  ✓ Database SCD_DEMO_DB dropped (CASCADE)"
    echo "  ✓ All schemas removed"
    echo "  ✓ All tables removed"
    echo "  ✓ All streams removed"
    echo "  ✓ All dynamic tables removed"
    echo "  ✓ All views removed"
    echo "  ✓ All procedures removed"
else
    echo ""
    echo "❌ Cleanup failed. Please check errors above."
    echo "You can manually run: snow sql -f scripts/cleanup.sql"
    exit 1
fi
