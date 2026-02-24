#!/usr/bin/env bash
#
# Build paper bundle for FATSC project
# Assembles figures, tables, and data into a paper/ directory
# Generates reproducibility stamp and bundle manifest
#
# Usage:
#   ./scripts/10_build_paper_bundle.sh
#   ./scripts/10_build_paper_bundle.sh --output-dir /path/to/custom/paper
#

set -euo pipefail

# Script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Default paths
DEFAULT_OUTPUT_DIR="${PROJECT_ROOT}/paper"
SOURCE_FIGS_DIR="${PROJECT_ROOT}/figs"
SOURCE_TABLES_DIR="${PROJECT_ROOT}/tables"
SOURCE_RESULTS_CSV="${PROJECT_ROOT}/runs/results/aggregated_results.csv"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[info]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[done]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[warn]${NC} $1"
}

log_error() {
    echo -e "${RED}[error]${NC} $1" >&2
}

# Print usage
print_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Build paper bundle by assembling figures, tables, and results.

OPTIONS:
    --output-dir PATH     Custom output directory (default: ./paper)
    -h, --help            Show this help message

EXAMPLES:
    # Default: build to ./paper
    $0

    # Custom output directory
    $0 --output-dir /path/to/custom/paper

EOF
}

# Parse command-line arguments
parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --output-dir)
                OUTPUT_DIR="$2"
                shift 2
                ;;
            -h|--help)
                print_usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                print_usage
                exit 1
                ;;
        esac
    done

    # Use default if not set
    OUTPUT_DIR="${OUTPUT_DIR:-$DEFAULT_OUTPUT_DIR}"
}

# Initialize output directory structure
init_output_dir() {
    log_info "Creating output directory structure..."
    mkdir -p "${OUTPUT_DIR}/figs"
    mkdir -p "${OUTPUT_DIR}/tables"
    mkdir -p "${OUTPUT_DIR}/data"
    log_success "Directory structure created: ${OUTPUT_DIR}"
}

# Copy figures from source to output
copy_figures() {
    log_info "Copying figures from ${SOURCE_FIGS_DIR}..."

    if [[ ! -d "${SOURCE_FIGS_DIR}" ]]; then
        log_warn "Source figures directory not found: ${SOURCE_FIGS_DIR}"
        log_warn "Skipping figure copy..."
        return
    fi

    # Count figures to copy
    FIG_COUNT=$(find "${SOURCE_FIGS_DIR}" -type f 2>/dev/null | wc -l)

    if [[ $FIG_COUNT -eq 0 ]]; then
        log_warn "No figures found in ${SOURCE_FIGS_DIR}"
        return
    fi

    # Copy all figures
    cp -r "${SOURCE_FIGS_DIR}"/* "${OUTPUT_DIR}/figs/" 2>/dev/null || true

    # Count copied figures
    COPIED_COUNT=$(find "${OUTPUT_DIR}/figs" -type f 2>/dev/null | wc -l)

    log_success "Copied ${COPIED_COUNT} figure(s) to ${OUTPUT_DIR}/figs/"
}

# Copy tables from source to output
copy_tables() {
    log_info "Copying tables from ${SOURCE_TABLES_DIR}..."

    if [[ ! -d "${SOURCE_TABLES_DIR}" ]]; then
        log_warn "Source tables directory not found: ${SOURCE_TABLES_DIR}"
        log_warn "Skipping table copy..."
        return
    fi

    # Count tables to copy
    TABLE_COUNT=$(find "${SOURCE_TABLES_DIR}" -type f 2>/dev/null | wc -l)

    if [[ $TABLE_COUNT -eq 0 ]]; then
        log_warn "No tables found in ${SOURCE_TABLES_DIR}"
        return
    fi

    # Copy all tables
    cp -r "${SOURCE_TABLES_DIR}"/* "${OUTPUT_DIR}/tables/" 2>/dev/null || true

    # Count copied tables
    COPIED_COUNT=$(find "${OUTPUT_DIR}/tables" -type f 2>/dev/null | wc -l)

    log_success "Copied ${COPIED_COUNT} table(s) to ${OUTPUT_DIR}/tables/"
}

# Copy aggregated results CSV
copy_results_csv() {
    log_info "Copying aggregated results CSV..."

    if [[ ! -f "${SOURCE_RESULTS_CSV}" ]]; then
        log_error "Results CSV not found: ${SOURCE_RESULTS_CSV}"
        log_error "Please run scripts/07_aggregate_results.py first"
        return 1
    fi

    # Copy CSV to data directory
    cp "${SOURCE_RESULTS_CSV}" "${OUTPUT_DIR}/data/aggregated_results.csv"

    # Display basic stats
    ROW_COUNT=$(wc -l < "${OUTPUT_DIR}/data/aggregated_results.csv")
    # Subtract 1 for header
    DATA_ROWS=$((ROW_COUNT - 1))

    log_success "Copied results CSV: ${DATA_ROWS} data rows to ${OUTPUT_DIR}/data/"
}

# Generate reproducibility stamp
generate_repro_stamp() {
    log_info "Generating reproducibility stamp..."

    local stamp_file="${OUTPUT_DIR}/REPRO_STAMP.md"
    local timestamp
    local git_commit
    local git_status
    local command_used

    # Get current timestamp
    timestamp=$(date -u +"%Y-%m-%d %H:%M:%S UTC")

    # Get git information
    if git rev-parse --git-dir > /dev/null 2>&1; then
        git_commit=$(git rev-parse HEAD)
        git_status=$(git status --porcelain | wc -l)
        if [[ $git_status -gt 0 ]]; then
            git_status_msg="${git_status} uncommitted change(s)"
        else
            git_status_msg="Clean working directory"
        fi
    else
        git_commit="N/A (not a git repository)"
        git_status_msg="N/A"
    fi

    # Get command used
    command_used="$0 $@"

    # Count files in bundle
    local fig_count=$(find "${OUTPUT_DIR}/figs" -type f 2>/dev/null | wc -l)
    local table_count=$(find "${OUTPUT_DIR}/tables" -type f 2>/dev/null | wc -l)
    local csv_size=""
    if [[ -f "${OUTPUT_DIR}/data/aggregated_results.csv" ]]; then
        csv_size=$(du -h "${OUTPUT_DIR}/data/aggregated_results.csv" | cut -f1)
    fi

    # Generate stamp file
    cat > "${stamp_file}" << EOF
# Reproducibility Stamp

**Generated**: ${timestamp}
**Git Commit**: \`${git_commit}\`
**Git Status**: ${git_status_msg}
**Command**: \`${command_used}\`

## Bundle Contents

- **Figures**: ${fig_count} file(s)
- **Tables**: ${table_count} file(s)
- **Results CSV**: ${csv_size:-Not copied}

## Directory Structure

\`\`\`
${OUTPUT_DIR}/
├── figs/           # Figure files
├── tables/         # Table files
├── data/           # Data files
│   └── aggregated_results.csv
├── bundle_manifest.txt
└── REPRO_STAMP.md
\`\`\`

## Verification

To verify the bundle contents:
\`\`\`bash
# Check figures
ls -la ${OUTPUT_DIR}/figs/

# Check tables
ls -la ${OUTPUT_DIR}/tables/

# Check results CSV
wc -l ${OUTPUT_DIR}/data/aggregated_results.csv

# View manifest
cat ${OUTPUT_DIR}/bundle_manifest.txt
\`\`\`

---

**Stamp Generated**: ${timestamp}
EOF

    log_success "Reproducibility stamp written to ${stamp_file}"
}

# Generate bundle manifest
generate_manifest() {
    log_info "Generating bundle manifest..."

    local manifest_file="${OUTPUT_DIR}/bundle_manifest.txt"

    # Write header
    cat > "${manifest_file}" << EOF
# Paper Bundle Manifest
# Generated: $(date -u +"%Y-%m-%d %H:%M:%S UTC")
# Git commit: $(git rev-parse HEAD 2>/dev/null || echo "N/A")
#

EOF

    # List figures
    echo "## Figures" >> "${manifest_file}"
    if [[ -d "${OUTPUT_DIR}/figs" ]]; then
        find "${OUTPUT_DIR}/figs" -type f 2>/dev/null | sort | while read -r file; do
            local size=$(du -h "$file" | cut -f1)
            local hash=$(md5sum "$file" 2>/dev/null | cut -d' ' -f1 || echo "N/A")
            echo "  ${file##*/} - ${size} - MD5: ${hash}" >> "${manifest_file}"
        done
    else
        echo "  (none)" >> "${manifest_file}"
    fi
    echo "" >> "${manifest_file}"

    # List tables
    echo "## Tables" >> "${manifest_file}"
    if [[ -d "${OUTPUT_DIR}/tables" ]]; then
        find "${OUTPUT_DIR}/tables" -type f 2>/dev/null | sort | while read -r file; do
            local size=$(du -h "$file" | cut -f1)
            local hash=$(md5sum "$file" 2>/dev/null | cut -d' ' -f1 || echo "N/A")
            echo "  ${file##*/} - ${size} - MD5: ${hash}" >> "${manifest_file}"
        done
    else
        echo "  (none)" >> "${manifest_file}"
    fi
    echo "" >> "${manifest_file}"

    # List data files
    echo "## Data Files" >> "${manifest_file}"
    if [[ -d "${OUTPUT_DIR}/data" ]]; then
        find "${OUTPUT_DIR}/data" -type f 2>/dev/null | sort | while read -r file; do
            local size=$(du -h "$file" | cut -f1)
            local rows=0
            if [[ ${file##*.} == "csv" ]]; then
                rows=$(wc -l < "$file")
            fi
            local hash=$(md5sum "$file" 2>/dev/null | cut -d' ' -f1 || echo "N/A")
            echo "  ${file##*/} - ${size} - ${rows} rows - MD5: ${hash}" >> "${manifest_file}"
        done
    else
        echo "  (none)" >> "${manifest_file}"
    fi
    echo "" >> "${manifest_file}"

    # Summary
    local total_files=$(find "${OUTPUT_DIR}" -type f 2>/dev/null | wc -l)
    local total_size=$(du -sh "${OUTPUT_DIR}" 2>/dev/null | cut -f1)

    echo "## Summary" >> "${manifest_file}"
    echo "  Total files: ${total_files}" >> "${manifest_file}"
    echo "  Total size: ${total_size}" >> "${manifest_file}"

    log_success "Bundle manifest written to ${manifest_file}"
}

# Print summary
print_summary() {
    log_success "========================================"
    log_success "Paper bundle created successfully!"
    log_success "========================================"
    echo ""
    log_info "Output directory: ${OUTPUT_DIR}"
    echo ""
    log_info "Next steps:"
    echo "  1. Review the bundle: ls -la ${OUTPUT_DIR}"
    echo "  2. Check reproducibility stamp: cat ${OUTPUT_DIR}/REPRO_STAMP.md"
    echo "  3. Verify manifest: cat ${OUTPUT_DIR}/bundle_manifest.txt"
    echo ""
}

# Main execution
main() {
    # Save original arguments for command_used
    ORIGINAL_ARGS=("$@")

    # Parse arguments
    parse_args "$@"

    # Change to project root
    cd "${PROJECT_ROOT}"

    log_info "Starting paper bundle build..."
    log_info "Project root: ${PROJECT_ROOT}"
    log_info "Output directory: ${OUTPUT_DIR}"
    echo ""

    # Execute build steps
    init_output_dir
    copy_figures
    copy_tables
    copy_results_csv
    generate_repro_stamp "${ORIGINAL_ARGS[@]}"
    generate_manifest
    echo ""

    # Print summary
    print_summary
}

# Run main function
main "$@"
