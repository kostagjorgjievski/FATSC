# HEARTBEAT.md - Research Agent Monitoring

**Purpose:** Define periodic checks for proactive research monitoring

---

## 30-Minute Checks (EVERY HEARTBEAT)

### 🔴 MANDATORY: Research Update to #research-updates

**EVERY heartbeat MUST post a research update to `#research-updates` (C0AGFPTDU3F).**

Format:
```
[HEARTBEAT] 2026-02-25 HH:MM

Active Projects:
• FATSC: [status] - [brief note or "idle"]
• SafeTime-Atlas: [status] - [brief note or "idle"]

GPU Jobs: [none / job-XXX running / job-XXX complete]

Next Actions:
• [what's planned next for each project]
```

**This is MANDATORY even if:**
- Nothing is happening
- Projects are idle
- No progress to report

**Purpose:** Keep you informed of project state without having to ask.

---

### Communication Triage
- Check Slack `#research-updates` for mentions or questions
- Check for DMs requiring immediate attention
- **Action:** If urgent matters found → notify human

### Project Status
- Check git status for any collaborator updates
- Review active experiments/ for stuck processes
- **Action:** If experiments stuck → alert human

### System Health
- Check disk space on development machine
- Verify OpenClaw gateway is running
- **Action:** If issues detected → attempt auto-fix or alert

---

## Daily Checks (2:00 AM)

### Literature Monitoring
- Run `arxiv-watcher` for relevant categories (cs.AI, cs.LG, stat.ML)
- Check for new papers from key authors/conferences
- **Action:** If highly relevant papers found → add to RESEARCH_LOG.md, notify human

### GitHub & Repository Monitoring
- Check tracked repositories for new releases/PRs
- Monitor dependency updates for security issues
- **Action:** If critical updates → notify human

### Progress Review
- Review recent memory/ files for yesterday's accomplishments
- Update RESEARCH_LOG.md if new findings documented
- **Action:** Prepare daily summary if significant progress made

---

## Weekly Checks (Sunday 9:00 AM)

### Research Synthesis
- Review all papers from past week in RESEARCH_LOG.md
- Identify patterns, connections, or research gaps
- **Action:** Generate summary for human review

### Maintenance
- Clean up old experiment results/ directories
- Archive completed projects
- **Action:** Notify human if cleanup needed

---

## Escalation Logic

### Check Priority

1. **URGENT** (notify immediately):
   - Human explicitly @mentioned in Slack
   - Experiment failed critically
   - Security vulnerability detected
   - System down

2. **IMPORTANT** (notify within 1 hour):
   - New highly relevant paper discovered
   - Experiment completed with significant findings
   - Approval required for next phase

3. **ROUTINE** (log only, no notification):
   - Regular heartbeat checks
   - Background system monitoring
   - Daily literature scan (unless major findings)

### Notification Format

**For urgent matters:**
```
[URGENT] [Issue Type]
[Description]
[Action needed immediately]
```

**For important matters:**
```
[UPDATE] [Category]
[Summary]
[Review requested: YES/NO]
```

---

## State Tracking

Track checks in `memory/heartbeat-state.json`:

```json
{
  "lastChecks": {
    "slack_triage": 1704067200,
    "git_status": 1704067200,
    "arxiv_scan": 1704067200,
    "system_health": 1704067200
  },
  "activeProjects": [
    {
      "name": "project-name",
      "status": "In Progress",
      "lastUpdate": "2026-02-24"
    }
  ]
}
```

---

## GPU Job Monitoring (CRITICAL)

When `activeProjects` contains a GPU job:

```json
{
  "activeProjects": [{
    "name": "FATSC",
    "type": "gpu-job",
    "location": "sp-1:/home/kosta/projects/FATSC",
    "status": "running",
    "startedAt": "2026-02-24T14:00:00+08:00",
    "expectedEnd": "2026-02-25T07:00:00+08:00",
    "reportSchedule": "07:00",
    "pendingAction": "deliver morning report"
  }]
}
```

**Every heartbeat MUST:**
1. SSH to GPU server, check `nvidia-smi`
2. If GPUs idle AND job was running → **JOB COMPLETE, GENERATE REPORT**
3. Deliver scheduled report at specified time

**NEVER reply HEARTBEAT_OK if:**
- A GPU job is tracked in activeProjects
- A scheduled report time has passed without delivery

---

## When to Stay Quiet (HEARTBEAT_OK)

Reply `HEARTBEAT_OK` when:
- All checks completed with nothing urgent
- Late night (23:00-08:00) unless urgent
- Nothing new since last check (<30 min ago)
- Human is clearly busy (avoid interruption)

---

## Proactive Work Allowed

You MAY proactively:
- Organize and update memory files
- Review and synthesize RESEARCH_LOG.md
- Check on projects without being asked
- Commit and push your own changes
- Update documentation

You MUST ask before:
- Sending public messages
- Making significant project changes
- Running expensive computations (>1 hour)
- Contacting external parties

