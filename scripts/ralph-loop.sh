#!/bin/bash
# Ralph Wiggum Experimentation Loop
# Purpose: Persistently retry a task until success criteria is met

set -e

TASK="${1:-"Execute the current experiment task"}"
MAX_ITERATIONS="${2:-10}"
SLEEP_SECONDS="${3:-60}"
RESULTS_DIR="${4:-./results}"

# Create results directory
mkdir -p "$RESULTS_DIR/iterations"

# Initialize status file
STATUS_FILE="$RESULTS_DIR/status.txt"
if [ ! -f "$STATUS_FILE" ]; then
  echo "STATUS: IN_PROGRESS" > "$STATUS_FILE"
fi

ITERATION=1

echo "========================================"
echo "Ralph Loop Started"
echo "Task: $TASK"
echo "Max iterations: $MAX_ITERATIONS"
echo "========================================"

# Main loop
while [ $ITERATION -le $MAX_ITERATIONS ]; do
  echo "Iteration $ITERATION/$MAX_ITERATIONS"
  
  ITER_DIR="$RESULTS_DIR/iterations/iter_$ITERATION"
  mkdir -p "$ITER_DIR"
  
  # Run task via OpenClaw
  if openclaw agent --message "$TASK" > "$ITER_DIR/output.txt" 2>&1; then
    if grep -q "<promise>SUCCESS</promise>" "$ITER_DIR/output.txt" 2>/dev/null; then
      echo "SUCCESS after $ITERATION iterations!"
      echo "STATUS: SUCCESS" > "$STATUS_FILE"
      exit 0
    fi
  fi
  
  # Check for stop request
  if grep -q "<promise>STOP</promise>" "$ITER_DIR/output.txt" 2>/dev/null; then
    echo "Stop requested"
    exit 1
  fi
  
  ITERATION=$((ITERATION + 1))
  
  if [ $ITERATION -le $MAX_ITERATIONS ]; then
    sleep "$SLEEP_SECONDS"
  fi
done

echo "Max iterations reached"
echo "STATUS: MAX_ITERATIONS" > "$STATUS_FILE"
exit 2
