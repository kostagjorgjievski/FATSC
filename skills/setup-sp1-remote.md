# Skill: Setup sp-1 Remote Access

**Trigger:** Human asks to set up sp-1 remote access

**Execution:**

1. Check if SSH key already exists
2. Generate SSH key if needed
3. Copy public key to sp-1 using provided password
4. Test connection
5. Setup sandbox on remote

**Password Handling:**
- Password: `LPUcp^)9&^`
- Store in environment variable, never in files
- Use sshpass for automated copy

**Commands:**
```bash
# Generate key
ssh-keygen -t ed25519 -f ~/.ssh/openclaw_sp1 -N "" -q

# Copy to remote (requires sshpass)
echo "LPUcp^)9&^" | sshpass -p "$(cat)" ssh-copy-id -i ~/.ssh/openclaw_sp1.pub kosta@sp-1

# Test connection
ssh -o ConnectTimeout=10 kosta@sp-1 "hostname && nvidia-smi --query-gpu=count --format=csv,noheader"

# Setup sandbox on remote
scp ~/clawd/scripts/remote/setup-sandbox-on-remote.sh kosta@sp-1:~/clawd/scripts/remote/
ssh kosta@sp-1 "bash ~/clawd/scripts/remote/setup-sandbox-on-remote.sh"
```

**Success Criteria:**
- SSH connects without password
- `nvidia-smi` returns GPU count
- Sandbox scripts installed on remote

**Output to Human:**
```
✅ sp-1 remote access configured

- SSH key: ~/.ssh/openclaw_sp1
- Connection tested: Working
- GPUs available: 10x NVIDIA 3080 TI
- Sandbox: Installed

You can now create remote projects with:
@ResearchAgentAPP START PROJECT: [name] --remote
```

**Error Handling:**
- If sshpass not installed: Provide manual instructions
- If connection fails: Check network, password, verify sp-1 is reachable
- If nvidia-smi fails: Alert that GPUs may not be available

---

**Usage:**

Human says: "Set up sp-1 access" or "Configure remote GPU server"

Main Communicator executes this skill automatically.
