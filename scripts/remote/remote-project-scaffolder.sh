#!/bin/bash
# Remote Project Scaffolder for sp-1 GPU Server
# Purpose: Create secure project environments on remote machine

set -e

# Source security wrapper
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/security-wrapper.sh"

REMOTE_HOST="sp-1"
REMOTE_USER="kosta"
REMOTE_BASE="/home/kosta/projects"
LOCAL_BASE="$HOME/clawd/projects"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() {
    echo -e "${2}$1${NC}"
}

# Check SSH connection
check_ssh_connection() {
    print_status "Checking SSH connection to sp-1..." "$YELLOW"
    if ssh -o ConnectTimeout=5 "$REMOTE_USER@$REMOTE_HOST" "hostname && nvidia-smi --query-gpu=count --format=csv,noheader" 2>&1 | grep -q "sp-1"; then
        local gpu_count=$(ssh "$REMOTE_USER@$REMOTE_HOST" "nvidia-smi --query-gpu=count --format=csv,noheader")
        print_status "✅ Connected to sp-1 with $gpu_count GPUs available" "$GREEN"
        return 0
    else
        print_status "❌ Cannot connect to sp-1" "$RED"
        return 1
    fi
}

# Create project directory on remote
create_remote_project() {
    local project_name="$1"
    local project_path="$REMOTE_BASE/$project_name"

    print_status "Creating remote project structure..." "$YELLOW"

    ssh "$REMOTE_USER@$REMOTE_HOST" << EOF
        set -e

        # Create project directory
        mkdir -p "$project_path"
        cd "$project_path"

        # Create directory structure
        mkdir -p src tests scripts data outputs checkpoints logs
        mkdir -p src/{models,data,utils}

        # Initialize Git
        git init

        # Create .gitignore
        cat > .gitignore << 'GITIGNORE'
# Python
__pycache__/
*.py[cod]
*\$py.class
*.so
.Python
venv/
env/
ENV/

# Outputs
outputs/
checkpoints/
logs/
*.log

# Data
data/raw/
data/processed/

# Jupyter
.ipynb_checkpoints/
*.ipynb

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db

# But keep directories
!outputs/.gitkeep
!checkpoints/.gitkeep
!data/.gitkeep
GITIGNORE

        # Create placeholder files
        touch outputs/.gitkeep
        touch checkpoints/.gitkeep
        touch data/.gitkeep

        # Create README
        cat > README.md << 'README'
# $project_name

## Remote GPU Setup

**Location:** sp-1:/home/kosta/projects/$project_name
**GPUs:** 10x NVIDIA 3080 TI

## Setup

\`\`\`bash
# Activate venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run training
python train.py
\`\`\`

## Project Structure

\`\`\`
.
├── src/              # Source code
│   ├── models/       # Model definitions
│   ├── data/         # Data loading
│   └── utils/        # Utilities
├── tests/            # Tests
├── scripts/          # Training/eval scripts
├── data/             # Data storage
├── outputs/          # Outputs and logs
├── checkpoints/      # Model checkpoints
└── logs/             # Training logs
\`\`\`

README

        # Create requirements.txt template
        cat > requirements.txt << 'REQUIREMENTS'
torch>=2.0.0
torchvision>=0.15.0
numpy>=1.24.0
pandas>=2.0.0
matplotlib>=3.7.0
tensorboard>=2.13.0
wandb>=0.15.0
pytest>=7.4.0
black>=23.0.0
REQUIREMENTS

        echo "✅ Remote project structure created"
EOF

    print_status "✅ Remote project created at: $REMOTE_USER@$REMOTE_HOST:$project_path" "$GREEN"
}

# Setup Python venv on remote
setup_remote_venv() {
    local project_name="$1"
    local python_version="${2:-3.10}"

    print_status "Setting up Python $python_version venv..." "$YELLOW"

    ssh "$REMOTE_USER@$REMOTE_HOST" << EOF
        set -e
        cd "$REMOTE_BASE/$project_name"

        # Check if python version exists
        if ! command -v python$python_version &> /dev/null; then
            echo "⚠️  Python $python_version not found, using default python3"
            python3 --version
            python3 -m venv venv
        else
            python$python_version --version
            python$python_version -m venv venv
        fi

        # Activate and upgrade
        source venv/bin/activate
        pip install --upgrade pip setuptools wheel

        # Install common packages
        pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
        pip install numpy pandas matplotlib jupyter tensorboard wandb pytest black

        echo "✅ Venv created and packages installed"
EOF

    print_status "✅ Python venv ready" "$GREEN"
}

# Create local project symlink/reference
create_local_reference() {
    local project_name="$1"
    local local_path="$LOCAL_BASE/$project_name"
    local remote_path="$REMOTE_BASE/$project_name"

    if [ -d "$local_path" ]; then
        print_status "Local project already exists at: $local_path" "$YELLOW"
        return 0
    fi

    print_status "Creating local project reference..." "$YELLOW"

    # Create local project directory
    mkdir -p "$local_path"
    cd "$local_path"

    # Create REMOTE.md with connection info
    cat > REMOTE.md << EOF
# Remote Development - $project_name

**Remote Location:** \`ssh://$REMOTE_USER@$REMOTE_HOST$remote_path\`

## Quick Connect

\`\`\`bash
# SSH to remote machine
ssh $REMOTE_USER@$REMOTE_HOST

# Change to project directory
cd $remote_path

# Activate venv
source venv/bin/activate
\`\`\`

## GPU Status

\`\`\`bash
# Check GPU availability
nvidia-smi

# Monitor GPUs
watch -n 1 nvidia-smi
\`\`\`

## Sync Files

\`\`\`bash
# From local to remote
rsync -avz --progress src/ $REMOTE_USER@$REMOTE_HOST:$remote_path/src/

# From remote to local
rsync -avz --progress $REMOTE_USER@$REMOTE_HOST:$remote_path/outputs/ ./outputs/
\`\`\`

## Security

⚠️ **Workers are sandboxed to project directory only**
- Destructive commands are blocked
- Path traversal is prevented
- Only project-scoped operations allowed

---

**Created:** $(date +%Y-%m-%d)
EOF

    # Create .ssh/config alias for quick access
    cat >> "$HOME/.ssh/config" << SSHCFG

# Project alias: $project_name
Host project-$project_name
    HostName $REMOTE_HOST
    User $REMOTE_USER
    RemoteCommand cd "$remote_path" && exec \$SHELL
    RequestTTY yes
SSHCFG

    print_status "✅ Local reference created at: $local_path" "$GREEN"
    print_status "   Use: ssh project-$project_name" "$BLUE"
}

# Main execution
main() {
    if [ -z "$1" ]; then
        echo "Usage: $0 <project-name> [python-version]"
        echo ""
        echo "Example:"
        echo "  $0 my-project 3.10"
        echo ""
        exit 1
    fi

    local project_name="$1"
    local python_version="${2:-3.10}"

    print_status "========================================" "$GREEN"
    print_status "Remote Project Scaffolder" "$GREEN"
    print_status "========================================" "$GREEN"
    echo ""
    print_status "Project: $project_name" "$BLUE"
    print_status "Python: $python_version" "$BLUE"
    print_status "Remote: $REMOTE_USER@$REMOTE_HOST:$REMOTE_BASE/$project_name" "$BLUE"
    echo ""

    # Check SSH connection
    if ! check_ssh_connection; then
        print_status "Please run setup-remote-access.sh first" "$YELLOW"
        exit 1
    fi

    # Create remote project
    create_remote_project "$project_name"

    # Setup venv
    setup_remote_venv "$project_name" "$python_version"

    # Create local reference
    create_local_reference "$project_name"

    echo ""
    print_status "========================================" "$GREEN"
    print_status "✅ Remote project setup complete!" "$GREEN"
    print_status "========================================" "$GREEN"
    echo ""
    print_status "Next steps:" "$YELLOW"
    echo "  1. Connect: ssh project-$project_name"
    echo "  2. Or: ssh $REMOTE_USER@$REMOTE_HOST"
    echo "  3. cd $REMOTE_BASE/$project_name"
    echo "  4. source venv/bin/activate"
    echo ""
}

main "$@"
