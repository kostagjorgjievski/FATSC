---
name: skill-creator
description: "Create or update AgentSkills with Ralph Loop quality review. Use when: (1) designing new skills, (2) structuring skill packages, (3) creating skill resources (scripts, references, assets), (4) the user mentions 'create skill', 'new skill', or 'skill creator'. Automatically applies Ralph Loop review for quality."
metadata:
  { "openclaw": { "emoji": "🛠️" } }
---

# Skill Creator (Extended)

This skill extends the OpenClaw skill-creator with **Ralph Loop quality review**.

## Base Documentation

Read the system skill-creator for full documentation:
`/opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/SKILL.md`

## Extension: Ralph Loop Review

**All new skills go through Ralph Loop before iteration.**

See [references/ralph-loop-integration.md](references/ralph-loop-integration.md) for:
- When to apply Ralph Loop (after packaging, before iteration)
- Reviewer prompts (Anthropic, OpenClaw, Examples)
- Quality checklist
- Example Ralph Loop cycle

## Quick Reference

### Example: Creating a Skill with Ralph Loop

```bash
# 1. Initialize
python scripts/init_skill.py my-skill --path skills/ --resources references

# 2. Edit SKILL.md and add references/examples.md

# 3. Package
python scripts/package_skill.py skills/my-skill

# 4. Ralph Loop Review (automatic)
# - Reviewer 1: Anthropic Standards
# - Reviewer 2: OpenClaw Standards
# - Reviewer 3: Examples Auditor

# 5. If REJECT: Fix issues and repackage
# 6. If APPROVE: Skill ready for use
```

### Skill Creation Process (with Ralph Loop)

```
1. Understand → 2. Plan → 3. Initialize → 4. Edit → 5. Package
                               ↓
                    ┌─────────────────────┐
                    │   RALPH LOOP REVIEW │
                    │   (3 reviewers)     │
                    └─────────────────────┘
                               ↓
6. Iterate (if needed)
```

### Ralph Loop Reviewers

| Reviewer | Focus |
|----------|-------|
| Anthropic Standards | Token efficiency, altitude, examples |
| OpenClaw Standards | Frontmatter, description, structure |
| Examples Auditor | Canonical examples present and useful |

### Quality Gates

Before Ralph Loop:
- [ ] SKILL.md has YAML frontmatter (name, description)
- [ ] Description includes "Use when:" triggers
- [ ] SKILL.md under 500 lines
- [ ] At least 3-5 canonical examples

### Commands

```bash
# Initialize new skill
scripts/init_skill.py <name> --path skills/

# Package skill
scripts/package_skill.py skills/<name>

# Run Ralph Loop (spawn reviewers)
# (handled by orchestrator)
```

## References

- [references/ralph-loop-integration.md](references/ralph-loop-integration.md) - Ralph Loop for skill creation
- System skill-creator: `/opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/SKILL.md`

---

*This skill extends the OpenClaw skill-creator with Ralph Loop quality review.*
