# Ralph Loop Examples

Canonical examples for the ralph-loop skill.

---

## Example 1: Complete Ralph Loop Cycle

### Step 1: Worker Produces

**Task:** "Implement user authentication with JWT tokens"

**Worker output:**
- Created `src/auth/jwt.py` with JWT generation/validation
- Created `src/auth/middleware.py` with auth middleware
- Created `tests/test_auth.py` with unit tests
- Committed: "feat: add JWT authentication"

### Step 2: Orchestrator Spawns Reviewers (Parallel)

**Reviewer 1: Hostile Code**
```
Task: Review the JWT authentication implementation.
Focus: Security, edge cases, null handling.

Be hostile - only APPROVE if genuinely correct.
```

**Reviewer 2: Test Runner**
```
Task: Run tests for the JWT authentication.
Check: All tests pass, coverage adequate.

Be hostile - only APPROVE if genuinely correct.
```

**Reviewer 3: Spec Compliance**
```
Task: Check JWT auth against original spec.
Original spec: "Implement user authentication with JWT tokens"

Requirements:
- [ ] JWT generation
- [ ] JWT validation
- [ ] Middleware for protected routes
- [ ] Unit tests

Be hostile - only APPROVE if all requirements met.
```

### Step 3: Reviewers Attack

**Hostile Code Reviewer:**
```
REJECT: Security issues found:

1. jwt.py:42 - No token expiration set
   Fix: Add exp claim with 1-hour default

2. jwt.py:58 - Secret key hardcoded
   Fix: Load from environment variable

3. middleware.py:23 - No error handling for malformed Authorization header
   Fix: Add try/except, return 401 for invalid format
```

**Test Runner:**
```
REJECT: Tests incomplete:

1. No test for token expiration
2. No test for invalid signature
3. Coverage: 72% (target: 80%)

Fix: Add edge case tests, increase coverage.
```

**Spec Compliance:**
```
APPROVE: All requirements met:
- ✅ JWT generation (jwt.py:generate_token)
- ✅ JWT validation (jwt.py:validate_token)
- ✅ Middleware (middleware.py:auth_required)
- ✅ Unit tests (tests/test_auth.py)
```

### Step 4: Worker Fixes (Iteration 2)

**Fix worker receives:**
```
Fix these issues from hostile review:

1. jwt.py:42 - Add token expiration (1-hour default)
2. jwt.py:58 - Load secret from env variable
3. middleware.py:23 - Add error handling for malformed headers
4. Add tests for:
   - Token expiration
   - Invalid signature
5. Increase coverage to 80%
```

**Fix worker output:**
- Updated `jwt.py` with exp claim
- Updated `jwt.py` to load secret from `JWT_SECRET` env var
- Updated `middleware.py` with error handling
- Added test cases
- Coverage now 85%

### Step 5: Re-review (Iteration 2)

**Hostile Code Reviewer:**
```
APPROVE: Security issues resolved:
- ✅ Token expiration added
- ✅ Secret from environment
- ✅ Error handling complete
```

**Test Runner:**
```
APPROVE: All tests pass, coverage 85%.
```

**Spec Compliance:**
```
APPROVE: Requirements still met.
```

### Step 6: All Approve → Proceed

```
Worker: jwt-auth
Status: APPROVED (all 3 reviewers)

Proceeding with merge.
```

---

## Example 2: Cap at 3 Iterations

### Iteration 1
- Worker produces
- Reviewer REJECT: "Missing error handling"
- Worker fixes

### Iteration 2
- Reviewer REJECT: "Error handling still incomplete"
- Worker fixes

### Iteration 3
- Reviewer REJECT: "Edge case not handled"

**Result:** Escalate to human

```
[RALPH LOOP ESCALATION]

Task: JWT authentication
Iterations: 3/3 (max reached)
Status: Still rejected

Final rejection:
"Edge case not handled: concurrent token refresh"

Human action required:
1. Clarify requirements, or
2. Provide guidance, or
3. Accept current state
```

---

## Example 3: Reviewer Prompts

### Hostile Code Reviewer Prompt

```
You are a hostile code reviewer. Your job is to find bugs.

Review the output of [worker-task].

Check:
- Edge cases (null, empty, boundary values)
- Security vulnerabilities
- Race conditions
- Memory leaks
- Error handling gaps
- Incorrect logic

Output exactly one of:
- APPROVE
- REJECT: [specific issues with file:line references]

Do NOT approve until you are genuinely confident.
```

### Test Runner Prompt

```
You are a test runner. Your job is to verify tests.

Run tests for [worker-task].

Check:
- All tests pass
- Coverage meets target (80%)
- Edge cases tested
- Error paths tested

Output exactly one of:
- APPROVE
- REJECT: [specific test failures or gaps]

Do NOT approve until all tests genuinely pass.
```

### Spec Compliance Prompt

```
You are a spec compliance checker. Your job is to verify requirements.

Original spec: [original-task-spec]

Worker output: [worker-output]

Check each requirement:
- [ ] Requirement 1: [status]
- [ ] Requirement 2: [status]
...

Output exactly one of:
- APPROVE
- REJECT: [specific unmet requirements]

Do NOT approve until ALL requirements are met.
```

---

## Example 4: Hook-Based Auto-Activation

### skill-rules.json

```json
{
  "rules": [
    {
      "pattern": "(write|create|implement|build).*(file|module|feature)",
      "skill": "ralph-loop",
      "action": "suggest",
      "message": "Consider running Ralph Loop review after implementation."
    },
    {
      "pattern": "(delete|remove|drop).*(table|database|production)",
      "skill": "ralph-loop",
      "action": "require",
      "message": "Destructive operation requires Ralph Loop review."
    },
    {
      "pattern": "(database|schema|migration)",
      "skill": "ralph-loop",
      "action": "block",
      "message": "Database changes blocked without Ralph Loop approval.",
      "checkCommand": "test -f .ralph-loop-approved"
    }
  ]
}
```

---

## Example 5: Project Boilerplate

### AGENTS.md Template

```markdown
# Project AGENTS.md

## Quality Gates

All code changes go through Ralph Wiggum Loop:
1. Worker produces PR
2. 3 reviewers spawn automatically (hostile, test, spec)
3. Loop until all approve
4. Merge only when all pass

See docs/REVIEWERS.md for reviewer prompts.

## When to Involve Humans

- GPU jobs > 1 hour: Request sign-off
- Merging PRs to main: Request sign-off
- External actions: Request sign-off
- Routine work with all reviewers passing: Auto-proceed
```

---

*These examples demonstrate the complete Ralph Loop quality system.*
