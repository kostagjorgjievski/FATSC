# Ralph Loop for Skill Creation

This guide extends the OpenClaw skill-creator with Ralph Loop quality review.

---

## When to Apply Ralph Loop

Apply Ralph Loop **after Step 5 (Packaging)** but **before Step 6 (Iteration)**:

```
1. Understand → 2. Plan → 3. Initialize → 4. Edit → 5. Package
                               ↓
                    ┌─────────────────────┐
                    │   RALPH LOOP REVIEW │
                    └─────────────────────┘
                               ↓
6. Iterate (if needed)
```

---

## Ralph Loop for Skills

### Step 5.5: Ralph Loop Review

After packaging but before iteration, run Ralph Loop:

```
Worker: Created SKILL.md with references/examples.md
    ↓
Reviewer 1: Anthropic Standards (token efficiency, altitude, examples)
Reviewer 2: OpenClaw Standards (frontmatter, description, structure)
Reviewer 3: Examples Auditor (canonical examples present and useful)
    ↓
All APPROVE → Proceed to iteration
Any REJECT → Fix and loop (max 3 iterations)
```

---

## Reviewer Prompts

### Reviewer 1: Anthropic Standards

```
Task: Review skills/X/SKILL.md against Anthropic best practices.

Check:
1. TOKEN EFFICIENCY: Does each section justify its token cost?
2. RIGHT ALTITUDE: Specific enough to guide, flexible enough to adapt?
3. EXAMPLES: Are there canonical examples? ("pictures worth 1000 words")
4. PROGRESSIVE DISCLOSURE: Is there a references/ folder for details?

Output: APPROVE or REJECT: [specific issues]
```

### Reviewer 2: OpenClaw Standards

```
Task: Review skills/X/ against skill-creator guidelines.

Check:
1. YAML frontmatter: name and description present?
2. Description quality: Includes WHEN to use (not just what)?
3. SKILL.md under 500 lines?
4. No unnecessary files (README, CHANGELOG, etc.)?
5. References/ folder for progressive disclosure?

Output: APPROVE or REJECT: [specific issues]
```

### Reviewer 3: Examples Auditor

```
Task: Review skills/X/ for canonical examples.

Check:
1. Is there a references/examples.md or equivalent?
2. Are examples concrete (actual commands/outputs)?
3. Do examples cover major use cases?
4. Are examples diverse (not all same pattern)?

Output: APPROVE or REJECT: [specific issues]
```

---

## Quality Checklist

Before submitting for Ralph Loop, verify:

### Structure

- [ ] SKILL.md has YAML frontmatter (name, description)
- [ ] Description includes "Use when:" triggers
- [ ] SKILL.md under 500 lines
- [ ] No README.md, CHANGELOG.md, etc.

### Content

- [ ] Core principle stated clearly
- [ ] Instructions use imperative form
- [ ] Examples are provided (in SKILL.md or references/examples.md)
- [ ] References linked with relative paths

### Examples

- [ ] At least 3-5 canonical examples
- [ ] Examples show actual commands/outputs
- [ ] Examples cover different use cases
- [ ] Examples are diverse patterns

---

## Example Ralph Loop Cycle

### Iteration 0: Worker Creates Skill

**Worker creates:**
- `skills/my-skill/SKILL.md` (150 lines)
- `skills/my-skill/references/examples.md` (200 lines)

### Iteration 1: Review

**Reviewer 1 (Anthropic):** REJECT - No examples in SKILL.md, only in references
**Reviewer 2 (OpenClaw):** APPROVE
**Reviewer 3 (Examples):** REJECT - Examples are too similar, need diversity

**Fix:** Add 3 diverse examples to SKILL.md, expand examples.md with different patterns

### Iteration 2: Re-review

**Reviewer 1:** APPROVE - Examples now present
**Reviewer 2:** APPROVE
**Reviewer 3:** APPROVE - Examples now diverse

**Result:** All approve, proceed to iteration

---

## Integration with Skill-Creator

Update skill-creator Step 5 (Packaging) to include Ralph Loop:

### Step 5.5: Ralph Loop Review (NEW)

After packaging:

1. **Spawn 3 reviewers** in parallel (Anthropic, OpenClaw, Examples)
2. **Collect approvals**
   - All APPROVE → Proceed to Step 6
   - Any REJECT → Create fix worker, loop
3. **Cap at 3 iterations**
   - Still rejected after 3 → Escalate to human

### Step 6: Iterate (UPDATED)

Iteration now includes:
- User feedback from real usage
- Ralph Loop fixes (if any)

---

## Why Ralph Loop for Skills

1. **Consistency:** All skills meet the same quality bar
2. **Examples:** Forces inclusion of canonical examples
3. **Bloat prevention:** Reviewers catch token waste
4. **Self-improvement:** Quality system improves itself

---

*This guide extends the OpenClaw skill-creator with Ralph Loop review.*
