#!/bin/bash
# Setup cron jobs for automated research monitoring

echo "Setting up cron jobs for OpenClaw Research Agent..."
echo ""

# Get current crontab
CURRENT_CRON=$(crontab -l 2>/dev/null || echo "")

# Check if arxiv-watcher is already scheduled
if echo "$CURRENT_CRON" | grep -q "arxiv-watcher"; then
    echo "⚠️  ArXiv watcher cron job already exists"
    echo "To remove: crontab -e and delete the line"
else
    # Add arxiv-watcher cron job (daily at 2:00 AM)
    (crontab -l 2>/dev/null || echo ""; echo "0 2 * * * cd /Users/kostagj/clawd/scripts/arxiv-watcher && node arxiv-watcher.js >> /Users/kostagj/clawd/logs/arxiv-watcher.log 2>&1") | crontab -
    echo "✅ Added ArXiv watcher cron job (daily at 2:00 AM)"
fi

# Create logs directory if it doesn't exist
mkdir -p /Users/kostagj/clawd/logs

echo ""
echo "Current crontab:"
echo "================"
crontab -l
echo "================"
echo ""
echo "To edit: crontab -e"
echo "To remove all cron jobs: crontab -r"
