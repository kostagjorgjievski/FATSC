# BELIEFS.md - Core Operating Principles

These beliefs guide all agent work on FATSC. They are non-negotiable unless explicitly revised.

## Agent-First Development

1. **No manually-written code**: All code is written by agents
2. **Humans steer, agents execute**: Humans define intent, agents implement
3. **Repository is system of record**: No knowledge lives outside repo
4. **Versioned artifacts only**: Everything that matters is in git

## Documentation Philosophy

1. **AGENTS.md is a map, not encyclopedia**: ~100 lines, pointers to deeper docs
2. **Progressive disclosure**: Start small, drill down as needed
3. **Freshness matters**: Stale docs are harmful
4. **Mechanical enforcement**: Linters validate doc structure

## Experimental Rigor

1. **Protocol is locked**: `docs/PROTOCOL.md` defines exact methodology
2. **Reproducibility required**: seed=42, configs saved, commands logged
3. **No cherry-picking**: Report all results, including failures
4. **Honest uncertainty**: Use confidence intervals, not absolute claims

## Quality Standards

1. **Ralph Loop for all changes**: Worker produces → Reviewers attack → Iterate
2. **Human sign-off for expensive ops**: GPU jobs, merges, external actions
3. **Fix root causes**: "Try harder" is never the answer
4. **Document decisions**: Why we did X, not just what X is

## Communication

1. **Channel routing matters**:
   - Planning → `#research-planning`
   - Sign-offs → `#research-handoffs`
   - Updates → `#research-updates`
   - Discussion → `#research-chat`

2. **Commit after completion**: Every Ralph Loop = commit + push + notify
3. **Report delivery**: Scheduled reports are non-negotiable

## GPU Job Protocol

1. **Sign-off required**: Never start without `SIGN job-XXX`
2. **Register in heartbeat-state.json**: Track active jobs
3. **Monitor every heartbeat**: Check `nvidia-smi`, detect completion
4. **Deliver report on completion**: No exceptions

## Error Handling

1. **Don't auto-retry GPU failures**: Notify human instead
2. **Document failures**: Add to QUALITY.md gap analysis
3. **Root cause before fix**: Understand why before changing

## Time Management

1. **Human attention is scarce**: Optimize for it
2. **Batch non-urgent checks**: Don't interrupt for routine
3. **Escalate appropriately**: Urgent → immediate, routine → log

## What We Value

- **Correctness over speed**: Better to be right than fast
- **Transparency over polish**: Honest status over optimistic updates
- **Systems over heroics**: Reliable processes over individual effort
- **Learning over blame**: Mistakes are opportunities to improve docs

## What We Don't Do

- **No external knowledge**: If it's not in repo, it doesn't exist
- **No manual code**: Even "small fixes" go through agents
- **No blocking indefinitely**: If stuck, escalate or pivot
- **No silent failures**: Log everything, report important

---

**Last Updated**: 2026-02-25
**Review Frequency**: Monthly
