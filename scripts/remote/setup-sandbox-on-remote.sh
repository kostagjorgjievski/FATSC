#!/bin/bash
# Sandbox Setup Script for Remote Machine (sp-1)
# This script should be run ON sp-1 to set up security restrictions
# Run as: kosta@sp-1

set -e

REMOTE_BASE="/home/kosta/projects"
LOG_FILE="/var/log/openclaw-sandbox.log"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[SETUP]${NC} $1"
    echo "[$(date)] $1" >> "$LOG_FILE"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    echo "[$(date)] WARNING: $1" >> "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    echo "[$(date)] ERROR: $1" >> "$LOG_FILE"
}

# Check if running as correct user
if [ "$USER" != "kosta" ]; then
    error "This script must be run as user 'kosta'"
    exit 1
fi

log "Setting up OpenClaw sandbox environment on sp-1..."
log "Base directory: $REMOTE_BASE"

# Create base directory
log "Creating base projects directory..."
mkdir -p "$REMOTE_BASE"
chmod 755 "$REMOTE_BASE"

# Create restricted shell wrapper
log "Creating restricted shell wrapper..."
cat > "$HOME/.local/bin/openclaw-restricted-shell" << 'SHELL'
#!/bin/bash
# OpenClaw Restricted Shell
# Limits workers to their assigned project directory only

set -e

# Get project name from environment
PROJECT_NAME="${OPENCLAW_PROJECT:-}"
if [ -z "$PROJECT_NAME" ]; then
    echo "Error: OPENCLAW_PROJECT environment variable not set"
    exit 1
fi

PROJECT_DIR="/home/kosta/projects/$PROJECT_NAME"

# Validate project exists
if [ ! -d "$PROJECT_DIR" ]; then
    echo "Error: Project directory not found: $PROJECT_DIR"
    exit 1
fi

# Change to project directory
cd "$PROJECT_DIR" || exit 1

# Set restricted PATH
export PATH="$PROJECT_DIR/venv/bin:/usr/local/bin:/usr/bin:/bin"
export PYTHONPATH="$PROJECT_DIR/src:$PYTHONPATH"

# Execute command in project context
if [ $# -eq 0 ]; then
    # Interactive shell
    exec bash --rcfile "$HOME/.openclawrc"
else
    # Execute command
    exec "$@"
fi
SHELL

chmod +x "$HOME/.local/bin/openclaw-restricted-shell"

# Create .openclawrc for restricted environment
log "Creating shell configuration..."
cat > "$HOME/.openclawrc" << 'RC'
# OpenClaw Restricted Shell Configuration
# Sourced when workers enter project sandbox

# Prevent history from escaping
export HISTFILE="/dev/null"

# Aliases for safety
alias rm='rm -i'
alias cp='cp -i'
alias mv='mv -i'

# Prevent escaping with cd
cd() {
    builtin cd "${1:-.}" 2>/dev/null || return 1
    # Check we're still in project directory
    if [[ ! "$PWD" =~ ^/home/kosta/projects/[^/]+ ]]; then
        echo "Error: Cannot navigate outside project directory"
        cd - > /dev/null
        return 1
    fi
}

# Show GPU status on login
echo "=== OpenClaw Worker Sandbox ==="
echo "Project: ${OPENCLAW_PROJECT:-unknown}"
echo "Directory: $(pwd)"
echo "GPUs: $(nvidia-smi --query-gpu=count --format=csv,noheader 2>/dev/null || echo 'N/A')"
echo "================================"
RC

# Create security validation script
log "Creating command validator..."
cat > "$HOME/.local/bin/openclaw-validate-cmd" << 'VALIDATE'
#!/bin/bash
# Validate commands before execution

COMMAND="$*"

# Destructive patterns (BLOCK)
DESTRUCTIVE=(
    "rm -rf /"
    "rm -rf /\*"
    "dd if=/dev"
    "mkfs."
    "shutdown"
    "reboot"
    "init 0"
    "kill -9 -1"
)

for pattern in "${DESTRUCTIVE[@]}"; do
    if [[ "$COMMAND" =~ $pattern ]]; then
        echo "BLOCKED: Destructive command pattern detected"
        exit 1
    fi
done

# Path traversal check
if [[ "$COMMAND" =~ \.\./\.\./\.\. ]]; then
    echo "BLOCKED: Path traversal attempt detected"
    exit 1
fi

# Absolute path check (only allow within project)
if [[ "$COMMAND" =~ (^|\s)/(home|var|usr|etc|root|bin|sbin) ]] && [[ ! "$COMMAND" =~ /home/kosta/projects/ ]]; then
    echo "BLOCKED: Absolute path outside project directory"
    exit 1
fi

# Command is allowed
exit 0
VALIDATE

chmod +x "$HOME/.local/bin/openclaw-validate-cmd"

# Update .bashrc to include security
log "Updating .bashrc..."
if ! grep -q "OpenClaw" "$HOME/.bashrc" 2>/dev/null; then
    cat >> "$HOME/.bashrc" << 'BASHRC'

# OpenClaw Worker Sandbox
if [ -n "$OPENCLAW_PROJECT" ]; then
    export OPENCLAW_SANDBOX=1
    export PATH="$HOME/.local/bin:$PATH"
fi
BASHRC
fi

# Create project wrapper script
log "Creating project management script..."
cat > "$HOME/.local/bin/openclaw-project" << 'PROJECT'
#!/bin/bash
# OpenClaw Project Management

ACTION="${1:-list}"
PROJECT_NAME="$2"
REMOTE_BASE="/home/kosta/projects"

case "$ACTION" in
    create)
        if [ -z "$PROJECT_NAME" ]; then
            echo "Usage: openclaw-project create <project-name>"
            exit 1
        fi
        mkdir -p "$REMOTE_BASE/$PROJECT_NAME"/{src,tests,scripts,data,outputs,checkpoints,logs,src/{models,data,utils}}
        cd "$REMOTE_BASE/$PROJECT_NAME"
        git init
        echo "✅ Project created: $PROJECT_NAME"
        ;;

    list)
        echo "OpenClaw Projects:"
        ls -1 "$REMOTE_BASE" 2>/dev/null || echo "No projects found"
        ;;

    info)
        if [ -z "$PROJECT_NAME" ]; then
            echo "Usage: openclaw-project info <project-name>"
            exit 1
        fi
        PROJECT_DIR="$REMOTE_BASE/$PROJECT_NAME"
        if [ ! -d "$PROJECT_DIR" ]; then
            echo "Project not found: $PROJECT_NAME"
            exit 1
        fi
        echo "Project: $PROJECT_NAME"
        echo "Path: $PROJECT_DIR"
        echo "Size: $(du -sh "$PROJECT_DIR" | cut -f1)"
        echo "Files: $(find "$PROJECT_DIR" -type f | wc -l)"
        if [ -d "$PROJECT_DIR/venv" ]; then
            echo "Venv: Yes"
        else
            echo "Venv: No"
        fi
        ;;

    shell)
        if [ -z "$PROJECT_NAME" ]; then
            echo "Usage: openclaw-project shell <project-name>"
            exit 1
        fi
        export OPENCLAW_PROJECT="$PROJECT_NAME"
        export OPENCLAW_SANDBOX=1
        cd "$REMOTE_BASE/$PROJECT_NAME" || exit 1
        exec bash
        ;;

    *)
        echo "OpenClaw Project Management"
        echo ""
        echo "Usage: openclaw-project <action> [project-name]"
        echo ""
        echo "Actions:"
        echo "  create <name>  Create new project"
        echo "  list           List all projects"
        echo "  info <name>    Show project info"
        echo "  shell <name>   Enter project shell"
        ;;
esac
PROJECT

chmod +x "$HOME/.local/bin/openclaw-project"

# Create GPU allocator script
log "Creating GPU allocator..."
cat > "$HOME/.local/bin/openclaw-gpu" << 'GPU'
#!/bin/bash
# GPU allocation and monitoring for OpenClaw workers

ACTION="${1:-status}"
WORKER_ID="${2:-}"

case "$ACTION" in
    status)
        nvidia-smi --query-gpu=index,name,memory.total,memory.free,utilization.gpu --format=csv
        ;;

    allocate)
        if [ -z "$WORKER_ID" ]; then
            echo "Usage: openclaw-gpu allocate <worker-id>"
            exit 1
        fi
        # Find first available GPU (memory < 90% used)
        GPU_ID=$(nvidia-smi --query-gpu=index,memory.used,memory.total --format=csv,noheader,nounits | \
            awk -F', ' '{used=$2; total=$3; if (used/total < 0.9) print $1; exit}' || echo "0")
        export CUDA_VISIBLE_DEVICES="$GPU_ID"
        echo "Allocated GPU $GPU_ID to worker $WORKER_ID"
        ;;

    monitor)
        if [ -z "$WORKER_ID" ]; then
            watch -n 1 nvidia-smi
        else
            watch -n 1 "nvidia-smi --id=\$CUDA_VISIBLE_DEVICES"
        fi
        ;;

    *)
        echo "OpenClaw GPU Management"
        echo ""
        echo "Usage: openclaw-gpu <action> [worker-id]"
        echo ""
        echo "Actions:"
        echo "  status        Show GPU status"
        echo "  allocate <id> Allocate GPU to worker"
        echo "  monitor [id]  Monitor GPUs"
        ;;
esac
GPU

chmod +x "$HOME/.local/bin/openclaw-gpu"

# Ensure .local/bin exists and is in PATH
mkdir -p "$HOME/.local/bin"
if ! echo "$PATH" | grep -q "$HOME/.local/bin"; then
    echo "export PATH=\"\$HOME/.local/bin:\$PATH\"" >> "$HOME/.bashrc"
fi

log "✅ Sandbox setup complete!"
echo ""
echo "Available commands:"
echo "  openclaw-project create <name>  - Create new project"
echo "  openclaw-project list          - List projects"
echo "  openclaw-project shell <name>  - Enter project sandbox"
echo "  openclaw-gpu status            - Check GPU status"
echo ""
echo "Sandbox is active when OPENCLAW_PROJECT is set"
