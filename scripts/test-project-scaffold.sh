#!/bin/bash
# Test the project scaffolder by creating a test project

set -e

TEST_PROJECT="test-scaffold-$(date +%s)"

echo "Testing project scaffolder..."
echo "Creating test project: $TEST_PROJECT"

./project-scaffolder.sh "$TEST_PROJECT" "Test project for validating scaffolder"

PROJECT_DIR="$HOME/clawd/projects/$TEST_PROJECT"

# Verify all expected files exist
echo ""
echo "Verifying created files..."

required_files=(
    "PROJECT.md"
    "AGENTS.md"
    "spec.md"
    "research/DEEP-DIVE.md"
    "DOCS/architecture/README.md"
    "DOCS/quality/README.md"
    "DOCS/quality/golden-principles.md"
    ".gitignore"
    ".env.example"
    "results/.gitkeep"
    "research/.gitkeep"
)

all_good=true
for file in "${required_files[@]}"; do
    if [ -f "$PROJECT_DIR/$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (MISSING)"
        all_good=false
    fi
done

# Verify git initialized
if [ -d "$PROJECT_DIR/.git" ]; then
    echo "  ✓ Git repository initialized"
else
    echo "  ✗ Git repository NOT initialized"
    all_good=false
fi

# Summary
echo ""
if [ "$all_good" = true ]; then
    echo "✓ All checks passed! Scaffolder is working correctly."
    echo ""
    echo "Test project created at: $PROJECT_DIR"
    echo "To clean up: rm -rf $PROJECT_DIR"
    exit 0
else
    echo "✗ Some checks failed. Please review."
    exit 1
fi
