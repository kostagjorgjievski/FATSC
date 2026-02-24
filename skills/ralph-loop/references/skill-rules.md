# skill-rules.json Configuration

Central configuration for skill auto-activation and enforcement levels.

## Structure

```json
{
  "skill-name": {
    "type": "domain" | "reviewer" | "guardrail",
    "enforcement": "suggest" | "require" | "block",
    "priority": "low" | "medium" | "high",
    "promptTriggers": {
      "keywords": ["keyword1", "keyword2"],
      "intentPatterns": ["regex1", "regex2"]
    },
    "fileTriggers": {
      "pathPatterns": ["glob1", "glob2"],
      "contentPatterns": ["pattern1", "pattern2"]
    }
  }
}
```

## Enforcement Levels

| Level | Behavior |
|-------|----------|
| `suggest` | Reminds agent to consider skill, non-blocking |
| `require` | Skill must be loaded before proceeding |
| `block` | Prevents edits that violate skill rules |

## Example: Ralph Loop Reviewer

```json
{
  "ralph-reviewer-hostile": {
    "type": "reviewer",
    "enforcement": "require",
    "priority": "high",
    "promptTriggers": {
      "keywords": ["review", "check", "verify", "approve"],
      "intentPatterns": [
        "(review|check).*?(code|output|result)",
        "(approve|reject).*?(pr|merge|change)"
      ]
    },
    "fileTriggers": {
      "pathPatterns": ["**/*.py", "**/*.ts", "**/*.js"],
      "contentPatterns": []
    }
  },
  "database-guardrail": {
    "type": "guardrail",
    "enforcement": "block",
    "priority": "high",
    "fileTriggers": {
      "pathPatterns": ["**/migrations/**", "**/schema.prisma"],
      "contentPatterns": ["DROP TABLE", "DELETE FROM", "ALTER TABLE"]
    }
  }
}
```

## Hook Integration

### UserPromptSubmit Hook (Pre-Processing)

Runs before agent sees the message. Injects skill reminders.

```typescript
// Pseudo-code for hook
const skills = loadSkillRules();
const prompt = getUserPrompt();
const relevantSkills = skills.filter(s => 
  s.matchesKeywords(prompt) || 
  s.matchesIntent(prompt)
);

if (relevantSkills.length > 0) {
  injectContext(`🎯 SKILL ACTIVATION CHECK - Load: ${relevantSkills.join(', ')}`);
}
```

### Stop Event Hook (Post-Processing)

Runs after agent responds. Checks for patterns.

```typescript
// Pseudo-code for hook
const editedFiles = getEditedFiles();
const patterns = [
  { regex: /try\s*\{/g, check: "Error handling added?" },
  { regex: /async\s+\w+\s*\(/g, check: "Async error handling?" },
  { regex: /prisma\.\w+\./g, check: "Using repository pattern?" }
];

const reminders = [];
for (const file of editedFiles) {
  for (const pattern of patterns) {
    if (pattern.regex.test(file.content)) {
      reminders.push(pattern.check);
    }
  }
}

if (reminders.length > 0) {
  displayReminder(`Self-check: ${reminders.join(', ')}`);
}
```

## Usage with OpenClaw

OpenClaw doesn't have Claude Code's hook system, but you can simulate it:

1. **Before spawning worker**: Check prompt against skill-rules.json
2. **Inject relevant skills** into worker task prompt
3. **After worker completes**: Run stop-hook checks before reviewers

```python
# Simulated hook in orchestrator
def spawn_worker_with_hooks(task, skill_rules):
    relevant = find_relevant_skills(task, skill_rules)
    if relevant:
        task = f"[SKILL CHECK: Load {relevant}]\n\n{task}"
    return spawn_worker(task)
```
