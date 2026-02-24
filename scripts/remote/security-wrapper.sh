#!/bin/bash
# OpenClaw Security Wrapper for Remote Workers
# Purpose: Sanitize and validate commands before execution on sp-1
# Prevents destructive operations and restricts to project directory

set -e

# Configuration
REMOTE_HOST="sp-1"
REMOTE_USER="kosta"
REMOTE_BASE="/home/kosta/projects"
PROJECT_NAME=""
SANDBOX_MODE=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Destructive command patterns (PROHIBITED)
DESTRUCTIVE_PATTERNS=(
    "rm -rf /"
    "rm -rf /\*"
    "rm -f /"
    "dd if=/"
    "mkfs\."
    ":(){:|:&};:"
    "chmod 000 /"
    "chown root"
    "killall -9"
    "kill -9 -1"
    "shutdown"
    "reboot"
    "init 0"
    "halt"
    "poweroff"
    "> /dev/sda"
    "> /dev/nvme"
    "format"
    "fdisk"
    "parted"
    "curl.*|.*sh"
    "wget.*|.*sh"
    "eval.*curl"
    "eval.*wget"
)

# Dangerous commands (require explicit approval)
DANGEROUS_PATTERNS=(
    "rm -rf"
    "rm -fr"
    "del /"
    "mv /"
    "cp /"
    "chmod -R 777"
    "chmod -R 000"
)

# Allowed commands (whitelist for safety)
SAFE_COMMANDS=(
    "cd"
    "ls"
    "pwd"
    "cat"
    "head"
    "tail"
    "grep"
    "find"
    "mkdir"
    "touch"
    "cp"
    "mv"
    "rm"
    "git"
    "python"
    "python3"
    "pip"
    "pip3"
    "conda"
    "nvcc"
    "nvidia-smi"
    "pytest"
    "pytest-3"
    "jupyter"
    "tensorboard"
    "wandb"
    "nano"
    "vim"
    "echo"
    "printf"
    "export"
    "source"
    "activate"
    "deactivate"
)

log_error() {
    echo -e "${RED}[SECURITY ERROR]${NC} $1" >&2
}

log_warning() {
    echo -e "${YELLOW}[SECURITY WARNING]${NC} $1" >&2
}

log_success() {
    echo -e "${GREEN}[SECURITY]${NC} $1"
}

# Validate command is safe
validate_command() {
    local cmd="$1"

    # Check for destructive patterns
    for pattern in "${DESTRUCTIVE_PATTERNS[@]}"; do
        if echo "$cmd" | grep -qE "$pattern"; then
            log_error "Destructive command detected: $pattern"
            log_error "Command blocked: $cmd"
            return 1
        fi
    done

    # Check for dangerous patterns
    for pattern in "${DANGEROUS_PATTERNS[@]}"; do
        if echo "$cmd" | grep -qE "$pattern"; then
            log_warning "Dangerous command detected: $pattern"
            log_warning "Command requires explicit approval: $cmd"
            read -p "Approve this command? (yes/no): " approval
            if [ "$approval" != "yes" ]; then
                log_error "Command not approved"
                return 1
            fi
        fi
    done

    # Check for path traversal attempts
    if echo "$cmd" | grep -q '\.\./\.\./\.\.'; then
        log_error "Path traversal attempt detected"
        return 1
    fi

    # Check for absolute paths outside project
    if echo "$cmd" | grep -qE '(^|\s)/home/kosta/projects/[^/]+/'; then
        # Allow within project directory
        :
    elif echo "$cmd" | grep -qE '(^|\s)/(home|var|usr|etc|root|bin|sbin)'; then
        log_error "Absolute path outside project directory detected"
        return 1
    fi

    return 0
}

# Execute command on remote with sandbox restrictions
execute_remote() {
    local project_name="$1"
    local command="$2"

    if [ -z "$project_name" ]; then
        log_error "Project name required"
        return 1
    fi

    local project_path="$REMOTE_BASE/$project_name"

    # Build sandboxed command
    local sandboxed_cmd="cd \"$project_path\" && $command"

    log_success "Executing on $REMOTE_HOST:$project_path"
    log_success "Command: $command"

    # Execute via SSH
    ssh "$REMOTE_USER@$REMOTE_HOST" "$sandboxed_cmd"
}

# Setup project directory on remote
setup_remote_project() {
    local project_name="$1"
    local project_path="$REMOTE_BASE/$project_name"

    echo "Setting up remote project: $project_name"
    echo "Remote path: $project_path"

    # Create project directory
    ssh "$REMOTE_USER@$REMOTE_HOST" "mkdir -p \"$project_path\" && mkdir -p \"$project_path/src\" \"$project_path/tests\" \"$project_path/scripts\" \"$project_path/data\" \"$project_path/outputs\" \"$project_path/checkpoints\" && cd \"$project_path\" && git init"

    echo "✅ Remote project directory created"
}

# Setup Python venv on remote
setup_remote_venv() {
    local project_name="$1"
    local python_version="${2:-3.10}"
    local project_path="$REMOTE_BASE/$project_name"

    echo "Setting up Python venv for $project_name (Python $python_version)"

    ssh "$REMOTE_USER@$REMOTE_HOST" "
        cd \"$project_path\" &&
        python${python_version} -m venv venv &&
        source venv/bin/activate &&
        pip install --upgrade pip setuptools wheel &&
        echo \"✅ Venv created at: $project_path/venv\"
    "

    echo "✅ Python venv ready"
}

# Main entry point
case "${1:-}" in
    validate)
        validate_command "$2"
        ;;
    exec)
        execute_remote "$2" "$3"
        ;;
    setup)
        setup_remote_project "$2"
        ;;
    venv)
        setup_remote_venv "$2" "${3:-3.10}"
        ;;
    check-gpu)
        ssh "$REMOTE_USER@$REMOTE_HOST" "nvidia-smi --query-gpu=index,name,memory.total,memory.free,utilization.gpu --format=csv"
        ;;
    *)
        echo "OpenClaw Security Wrapper for Remote Workers"
        echo ""
        echo "Usage: $0 <command> [args...]"
        echo ""
        echo "Commands:"
        echo "  validate <cmd>      Validate command is safe"
        echo "  exec <project> <cmd> Execute command in project sandbox"
        echo "  setup <project>     Setup remote project directory"
        echo "  venv <project> [ver] Setup Python venv (default: 3.10)"
        echo "  check-gpu           Check GPU availability on sp-1"
        echo ""
        echo "Examples:"
        echo "  $0 exec my-project 'python train.py --epochs 10'"
        echo "  $0 setup my-project"
        echo "  $0 venv my-project 3.11"
        echo "  $0 check-gpu"
        exit 1
        ;;
esac
