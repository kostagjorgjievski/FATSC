#!/bin/bash
# OpenClaw Project Scaffolder
# Purpose: Automatically create boilerplate project structure following OpenAI Harness Engineering

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Check if project name provided
if [ -z "$1" ]; then
    print_status "$RED" "Error: Project name required"
    echo "Usage: ./project-scaffolder.sh <project-name> [description] [--remote]"
    echo "Example: ./project-scaffolder.sh quantum-transformers 'Research project on quantum-inspired transformers'"
    echo "         ./project-scaffolder.sh gpu-training 'GPU training project' --remote"
    exit 1
fi

PROJECT_NAME="$1"
PROJECT_DESC="${2:-New research project}"
REMOTE_FLAG=""
PYTHON_VERSION="3.10"

# Parse arguments
for arg in "$@"; do
    case $arg in
        --remote)
            REMOTE_FLAG="--remote"
            shift
            ;;
        --python=*)
            PYTHON_VERSION="${arg#*=}"
            shift
            ;;
    esac
done
PROJECT_DIR="$HOME/clawd/projects/$PROJECT_NAME"
DATE=$(date +%Y-%m-%d)

print_status "$GREEN" "========================================"
print_status "$GREEN" "Creating Project: $PROJECT_NAME"
print_status "$GREEN" "========================================"

# Create project directory
print_status "$YELLOW" "Creating project directory..."
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Create directory structure
print_status "$YELLOW" "Creating directory structure..."
mkdir -p src tests scripts results
mkdir -p research
mkdir -p DOCS/{architecture,plans,decisions,quality,api}

# Create PROJECT.md
print_status "$YELLOW" "Creating PROJECT.md..."
cat > PROJECT.md << EOF
# $PROJECT_NAME

## Objective
$PROJECT_DESC

## Success Criteria
- [ ] [Criteria 1 - measurable outcome]
- [ ] [Criteria 2 - measurable outcome]
- [ ] [Criteria 3 - measurable outcome]

## Team
- Lead: [@mention]
- Contributors: [@mentions]
- Reviewers: [@mentions]

## Constraints
- Budget: [Compute costs, API limits]
- Tools: [GLM 5.0, Gemini Deep Research]
- Platform: [Deployment target]

## OpenAI Principles
- ✅ Humans steer, agents execute
- ✅ Repository as system of record
- ✅ Agent legibility first
- ✅ Enforce architecture mechanically
- ✅ Progressive disclosure

---

**Created:** $DATE
**Status:** Phase 1 - Discussion & Planning
EOF

# Create AGENTS.md
print_status "$YELLOW" "Creating AGENTS.md..."
cat > AGENTS.md << EOF
# AGENTS.md - $PROJECT_NAME

**Purpose:** Table of contents for agents working on this project

---

## Quick Start

**First time here? Read these in order:**
1. \`PROJECT.md\` - Project goals and success criteria
2. \`spec.md\` - Detailed technical specifications
3. \`DOCS/architecture/README.md\` - System architecture
4. \`DOCS/quality/README.md\` - Quality standards

---

## Core Principles

### OpenAI Harness Engineering
- **Humans steer, agents execute**
- **Repository as system of record** - All knowledge in \`DOCS/\`
- **Agent legibility first** - Code optimized for agent understanding
- **Enforce architecture mechanically** - Linters validate structure
- **Progressive disclosure** - Start small, dive deeper when needed

---

## Domain Architecture

[To be filled during Phase 3]

### Layers
- [Layer 1]: [Purpose]
- [Layer 2]: [Purpose]
- [Layer 3]: [Purpose]

### Dependency Rules
- [Rule 1]
- [Rule 2]

---

## Quality Standards

[To be filled during Phase 3]

### Must-Have
- [ ] All code tested
- [ ] Linter passes
- [ ] Documentation updated

### Nice-to-Have
- [ ] Benchmarks included
- [ ] Examples provided

---

## Workflow

### Development
1. Create feature branch: \`feature/[name]\`
2. Implement following \`spec.md\`
3. Run tests: \`npm test\`
4. Run linters: \`npm run lint\`
5. Create PR

### Review
- Agent-to-agent review required
- Human review optional unless requested
- All CI checks must pass

---

## Tools

### Available Skills
[To be configured based on project needs]

### Development Tools
- \`npm test\` - Run tests
- \`npm run lint\` - Run linters
- \`npm run format\` - Format code
- \`./scripts/dev.sh\` - Start dev server

---

**Last Updated:** $DATE
**Version:** 0.1.0
EOF

# Create spec.md template
print_status "$YELLOW" "Creating spec.md template..."
cat > spec.md << EOF
# Technical Specification - $PROJECT_NAME

## System Overview
[To be filled during Phase 3]

## Components

### Component 1: [Name]
**Purpose:** [What it does]
**Interface:** [API/protocol]
**Dependencies:** [What it needs]

### Component 2: [Name]
...

## Data Models
[Schema definitions, types]

## API Design
[Endpoints, protocols]

## Architecture Layers

Following OpenAI strict layering:

\`\`\`
┌─────────────────────────────────┐
│  UI Layer                       │
│  - No business logic            │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Runtime Layer                  │
│  - Business logic               │
│  - Orchestration                │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Service Layer                  │
│  - Data access                  │
│  - External APIs                │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Repository Layer               │
│  - Data storage                 │
└─────────────────────────────────┘
\`\`\`

**Rules:**
- Downstream layers cannot import upstream
- Cross-cutting concerns use Provider pattern
- Enforced by linters

## Testing Strategy

### Unit Tests
- Coverage target: 80%
- All public APIs tested

### Integration Tests
- Critical paths tested
- End-to-end scenarios

### Quality Gates
- All tests must pass before merge
- Linters must pass
- Coverage must not decrease

## Performance Requirements
- [Service startup: < 800ms]
- [API response: < 200ms p95]
- [Memory usage: < 512MB]

## Security Requirements
- [Authentication: [Method]]
- [Authorization: [Method]]
- [Data encryption: [Standard]]

---

**Created:** $DATE
**Status:** Template - To be filled in Phase 3
EOF

# Create DOCS/architecture/README.md
print_status "$YELLOW" "Creating architecture documentation..."
cat > DOCS/architecture/README.md << EOF
# Architecture - $PROJECT_NAME

## Overview
[High-level system architecture]

## Layer Definitions

### UI Layer
**Responsibility:** Presentation only
**What lives here:** Components, views, styling
**What DOES NOT live here:** Business logic, data access

### Runtime Layer
**Responsibility:** Business logic orchestration
**What lives here:** Use cases, workflows, state machines
**What DOES NOT live here:** Data access, UI details

### Service Layer
**Responsibility:** Data access and external APIs
**What lives here:** Database queries, API clients
**What DOES NOT live here:** Business logic, UI

### Repository Layer
**Responsibility:** Data persistence
**What lives here:** Storage implementation
**What DOES NOT live here:** Business logic

## Dependency Rules

**Golden Rule:** Downstream NEVER imports upstream

\`\`\`
✅ ALLOWED:
  Runtime → Service → Repository

❌ FORBIDDEN:
  Service → Runtime
  Repository → Service
  UI → Service (must go through Runtime)
\`\`\`

## Cross-Cutting Concerns

Use Provider pattern for:
- Logging
- Configuration
- Error handling
- Authentication/authorization

## Enforcing Architecture

Mechanical enforcement via linters:
- \`no-upstream-imports\` - Prevents importing from lower layers
- \`provider-only\` - Forces cross-cutting via providers
- \`max-file-size\` - Prevents god files

---

**Created:** $DATE
EOF

# Create DOCS/quality/README.md
print_status "$YELLOW" "Creating quality standards..."
cat > DOCS/quality/README.md << EOF
# Quality Standards - $PROJECT_NAME

## Testing Standards

### Coverage Requirements
- **Minimum:** 80% line coverage
- **Target:** 90% line coverage
- **Critical paths:** 100% coverage

### Test Types
1. **Unit Tests:** Test individual functions/components
2. **Integration Tests:** Test component interactions
3. **E2E Tests:** Test critical user workflows

### Test Quality Standards
- Tests must be deterministic (no flaky tests)
- Tests must be fast (unit tests < 100ms each)
- Tests must be independent (can run in parallel)

## Code Quality Standards

### Legibility (Agent-First)
- **Boring > Clever:** Use standard patterns
- **Explicit > Implicit:** No magic, no hidden behavior
- **Typed:** Strong typing everywhere
- **Small files:** Max 300 lines per file
- **Pure functions:** No side effects where possible

### Naming Conventions
- **Files:** \`kebab-case\` for all files
- **Variables:** \`camelCase\` for variables
- **Constants:** \`UPPER_SNAKE_CASE\` for constants
- **Types:** \`PascalCase\` for types/interfaces

### Documentation
- **Public APIs:** Must have JSDoc comments
- **Complex logic:** Must have inline comments
- **README:** Every package has a README

## Golden Principles

1. **Shared utilities > hand-rolled helpers**
   - Use standard libraries
   - Don't reinvent the wheel

2. **Typed SDKs > YOLO data access**
   - Use generated types from APIs
   - Validate external data

3. **Standard patterns > custom inventions**
   - Follow framework conventions
   - Don't fight the tool

4. **Test coverage > 80%**
   - No excuses
   - No "I'll test it later"

## Enforcement

### Pre-commit Hooks
- Linter must pass
- Tests must pass
- Coverage must not decrease

### CI/CD Gates
- All tests must pass
- Linter must pass
- Security scan must pass
- Performance benchmarks must not regress

---

**Created:** $DATE
EOF

# Create DOCS/quality/golden-principles.md
print_status "$YELLOW" "Creating golden principles..."
cat > DOCS/quality/golden-principles.md << EOF
# Golden Principles - $PROJECT_NAME

*"Taste" encoded mechanically*

## 1. Shared Utilities Over Hand-Rolled Helpers

### Good
\`\`\`typescript
import { formatDate } from 'date-fns';
\`\`\`

### Bad
\`\`\`typescript
function formatDate(date: Date): string {
  // 50 lines of custom date formatting
}
\`\`\`

**Why:** Standard libraries are battle-tested, well-documented, and agent-legible.

---

## 2. Typed SDKs Over YOLO Data Access

### Good
\`\`\`typescript
import { createClient } from '@supabase/supabase-js';
type Database = supabase.Database;
const db = createClient<Database>(url, key);
\`\`\`

### Bad
\`\`\`typescript
const db = await fetch('/api/data');
const data = await db.json(); // any type
\`\`\`

**Why:** Type safety catches bugs at compile time, makes code agent-legible.

---

## 3. Standard Patterns Over Custom Inventions

### Good
\`\`\`typescript
// React Query for data fetching
const { data } = useQuery({
  queryKey: ['user', id],
  queryFn: () => fetchUser(id)
});
\`\`\`

### Bad
\`\`\`typescript
// Custom state management
const [data, setData] = useState();
const [loading, setLoading] = useState();
const [error, setError] = useState();
// 50 more lines of manual state management
\`\`\`

**Why:** Framework patterns are well-documented, optimized, and predictable.

---

## 4. Test Coverage > 80%

### Good
\`\`\`typescript
describe('UserService', () => {
  it('creates user with valid data', async () => {
    const user = await createUser(validData);
    expect(user).toBeDefined();
  });

  it('throws error with invalid email', async () => {
    await expect(
      createUser({ email: 'invalid' })
    ).rejects.toThrow('Invalid email');
  });
});
\`\`\`

### Bad
\`\`\`typescript
// No tests
// "I'll test it manually"
// "Tests take too long"
\`\`\`

**Why:** Tests are the only way to ensure code works, prevent regressions, and enable refactoring.

---

## 5. Progressive Disclosure

### Good
\`\`\`typescript
// Main file: Simple, clear
export async function main() {
  const config = await loadConfig();
  await runApp(config);
}

// Separate files: Details hidden until needed
// - config.ts: Configuration loading
// - app.ts: Application logic
\`\`\`

### Bad
\`\`\`typescript
// 1000-line main.ts file
// Everything mixed together
// Impossible to understand
\`\`\`

**Why:** Small files with clear responsibilities are easier to understand, test, and modify.

---

## Enforcement

These principles are enforced by:
- **Linter rules:** Automated checks
- **Code review:** Human validation
- **CI/CD gates:** Must pass before merge
- **Refactoring PRs:** Continuous improvement

---

**Created:** $DATE
EOF

# Create .gitignore
print_status "$YELLOW" "Creating .gitignore..."
cat > .gitignore << EOF
# Dependencies
node_modules/
__pycache__/
*.pyc
*.pyo
*.pyd
.Python

# Build outputs
dist/
build/
*.egg-info/

# Environment
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Project specific
results/*.tmp
experiments/*/outputs/
*.log

# But keep these
!results/.gitkeep
!experiments/.gitkeep
EOF

# Create placeholder files
touch results/.gitkeep
touch research/.gitkeep

# Initialize Git repository
print_status "$YELLOW" "Initializing Git repository..."
git init
git add .
git commit -m "Initial project scaffold for $PROJECT_NAME

Following OpenAI Harness Engineering principles:
- Repository as system of record
- AGENTS.md as map not manual
- Progressive disclosure structure
- Mechanical enforcement hooks

Created: $DATE
" > /dev/null 2>&1

# Create .env.example
print_status "$YELLOW" "Creating .env.example..."
cat > .env.example << EOF
# Environment Variables - $PROJECT_NAME

# API Keys
OPENAI_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here

# Database
DATABASE_URL=your_database_url_here

# Other Config
LOG_LEVEL=info
NODE_ENV=development
EOF

# Create research/DEEP-DIVE.md placeholder
print_status "$YELLOW" "Creating research placeholders..."
cat > research/DEEP-DIVE.md << EOF
# Deep Dive: $PROJECT_NAME

## Executive Summary
[To be filled during Phase 2]

## State of the Art

### Recent Papers (2024-2026)
- [Paper 1] - [Key insight]
- [Paper 2] - [Key insight]

### Current Approaches
[Summary of existing solutions]

### Gaps and Opportunities
[What's missing, what we can contribute]

## Technical Feasibility

### Requirements
- [Hardware/Compute]
- [Data]
- [Libraries/Tools]

### Implementation Complexity
- Low: [...]
- Medium: [...]
- High: [...]

## Comparative Analysis

### Existing Solutions
| Solution | Pros | Cons |
|----------|------|------|
| [...]    | [...] | [...] |

### Our Approach
[How we'll be different/better]

## Implementation Path

Following OpenAI Harness Engineering:

### Architecture Principles
1. **Layered architecture** - [Specific layers]
2. **Dependency rules** - [What can depend on what]
3. **Provider pattern** - [Cross-cutting concerns]

### Technology Choices
- **Language:** [Rust/Python/TypeScript]
- **Framework:** [...]
- **Database:** [...]
- **Justification:** [Agent legibility, composability]

## Risk Assessment

### Technical Risks
- [Risk 1] - [Mitigation]

### Timeline Risks
- [Risk 2] - [Mitigation]

## Recommendations

### Go/No-Go Decision
**Recommendation:** [GO / NO-GO / RESEARCH MORE]

### Confidence Level
[High/Medium/Low]

### Next Steps
If approved:
1. [Step 1]
2. [Step 2]

---

**Generated by:** Gemini Deep Research
**Date:** [YYYY-MM-DD]
**Reviewed by:** Main Communicator
EOF

# Remote setup if requested
if [ "$REMOTE_FLAG" = "--remote" ]; then
    print_status "$YELLOW" "Setting up remote project on sp-1..."
    echo ""

    # Check if remote scaffolder exists
    REMOTE_SCAFFOLDER="$HOME/clawd/scripts/remote/remote-project-scaffolder.sh"

    if [ -f "$REMOTE_SCAFFOLDER" ]; then
        # Call remote scaffolder
        bash "$REMOTE_SCAFFOLDER" "$PROJECT_NAME" "$PYTHON_VERSION"

        # Update local PROJECT.md with remote info
        cat >> PROJECT.md << REMOTEOF

---

## Remote Development

**Location:** sp-1:/home/kosta/projects/$PROJECT_NAME
**GPUs:** 10x NVIDIA 3080 TI
**Python:** $PYTHON_VERSION

### Quick Connect

\`\`\`bash
# SSH to remote project
ssh project-$PROJECT_NAME

# Or manually
ssh sp-1
cd /home/kosta/projects/$PROJECT_NAME
source venv/bin/activate
\`\`\`

### GPU Access

\`\`\`bash
# Check GPU status
nvidia-smi

# Allocate GPU
openclaw-gpu allocate worker-001
\`\`\`

### Worker Sandboxing

⚠️ **Workers are sandboxed to project directory only**
- Cannot access other projects
- Destructive commands blocked
- Path traversal prevented

See: \`docs/REMOTE-DEVELOPMENT.md\` for details.
REMOTEOF

        # Commit the remote info
        git add PROJECT.md
        git commit -m "Add remote development configuration" > /dev/null 2>&1

        print_status "$GREEN" "✅ Remote setup complete!"
        print_status "$GREEN" "   Use: ssh project-$PROJECT_NAME"
    else
        print_status "$RED" "Remote scaffolder not found at: $REMOTE_SCAFFOLDER"
        print_status "$YELLOW" "Skipping remote setup..."
    fi
    echo ""
fi

# Success message
print_status "$GREEN" "========================================"
print_status "$GREEN" "Project scaffold created successfully!"
print_status "$GREEN" "========================================"
echo ""
print_status "$GREEN" "Project Location:"
echo "  $PROJECT_DIR"
echo ""
print_status "$GREEN" "Next Steps:"

if [ "$REMOTE_FLAG" = "--remote" ]; then
    echo "  1. Connect to remote: ssh project-$PROJECT_NAME"
    echo "  2. Activate venv: source venv/bin/activate"
    echo "  3. Review docs/REMOTE-DEVELOPMENT.md for GPU training"
    echo "  4. Create Slack channel: #project-$PROJECT_NAME"
    echo "  5. When ready: @ResearchAgentAPP Proceed to deep research"
    echo ""
    print_status "$GREEN" "Remote Quick Commands:"
    echo "  ssh project-$PROJECT_NAME           # SSH to project"
    echo "  openclaw-gpu status                 # Check GPUs"
    echo "  openclaw-project shell $PROJECT_NAME # Enter sandbox"
else
    echo "  1. Review PROJECT.md and add specific goals"
    echo "  2. Create dedicated Slack channel: #project-$PROJECT_NAME"
    echo "  3. When ready, post in Slack:"
    echo "     @ResearchAgentAPP Proceed to deep research"
    echo ""
    print_status "$GREEN" "Quick Commands:"
    echo "  cd $PROJECT_DIR"
    echo "  git log                    # View commits"
    echo "  git status                 # Check status"
fi
echo ""
