#!/bin/bash
# Setup SSH key-based authentication to sp-1
set -e

REMOTE_USER="kosta"
REMOTE_HOST="sp-1"
SSH_KEY="$HOME/.ssh/openclaw_sp1.pub"
PASSWORD="LPUcp^)9&^"

echo "Setting up SSH key-based authentication to sp-1..."
echo ""

# Check if key exists
if [ ! -f "$SSH_KEY" ]; then
    echo "Error: SSH public key not found at $SSH_KEY"
    echo "Please generate it first: ssh-keygen -t ed25519 -f ~/.ssh/openclaw_sp1"
    exit 1
fi

# Read the public key
PUB_KEY=$(cat "$SSH_KEY")

echo "This will copy your SSH public key to $REMOTE_HOST"
echo "You will be prompted for the remote password."
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# Use sshpass to copy the key (requires sshpass on macOS)
if command -v sshpass &> /dev/null; then
    sshpass -p "$PASSWORD" ssh-copy-id -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST"
else
    echo "Note: sshpass not installed. You'll need to manually copy the key."
    echo "Public key content:"
    echo "$PUB_KEY"
    echo ""
    echo "On the remote machine (sp-1):"
    echo "1. mkdir -p ~/.ssh"
    echo "2. chmod 700 ~/.ssh"
    echo "3. echo '$PUB_KEY' >> ~/.ssh/authorized_keys"
    echo "4. chmod 600 ~/.ssh/authorized_keys"
    echo ""
    read -p "Have you added the key manually? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Test connection
echo ""
echo "Testing SSH connection..."
if ssh -i ~/.ssh/openclaw_sp1 -o ConnectTimeout=10 "$REMOTE_USER@$REMOTE_HOST" "echo 'Connection successful!' && hostname" 2>&1; then
    echo "✅ SSH key-based authentication configured successfully!"
    echo ""
    echo "You can now connect without password:"
    echo "  ssh sp-1"
else
    echo "❌ Connection test failed. Please verify:"
    echo "1. Key was added to ~/.ssh/authorized_keys on sp-1"
    echo "2. Permissions are correct (700 for .ssh, 600 for authorized_keys)"
    exit 1
fi
