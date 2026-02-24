# ArXiv Watcher

Automated literature monitoring for the OpenClaw Research Agent system.

## Purpose

Queries ArXiv API for recent papers in relevant categories and logs findings to `RESEARCH_LOG.md` for review.

## Usage

### Manual Run

Monitor all configured categories:
```bash
cd ~/clawd/scripts/arxiv-watcher
node arxiv-watcher.js
```

Monitor specific category:
```bash
node arxiv-watcher.js cs.AI
node arxiv-watcher.js cs.LG
node arxiv-watcher.js stat.ML
```

### Automated (Cron)

Add to crontab for daily runs at 2:00 AM:
```bash
crontab -e

# Add this line:
0 2 * * * cd /Users/kostagj/clawd/scripts/arxiv-watcher && node arxiv-watcher.js >> /var/log/arxiv-watcher.log 2>&1
```

## Configuration

Edit `arxiv-watcher.js` to customize:

- **categories**: ArXiv categories to monitor
- **maxResults**: Number of papers to fetch per category
- **keywords**: Relevance scoring keywords
- **researchLogPath**: Output file location

## Output

Papers are appended to `~/clawd/RESEARCH_LOG.md` in this format:

```markdown
## [YYYY-MM-DD] Paper Title
**Authors:** Author names
**Venue:** ArXiv Preprint
**ArXiv ID:** [arXiv:XXXX.XXXXX](https://arxiv.org/abs/XXXX.XXXXX)
**Relevance Score:** N/10

### Key Contributions
*Pending detailed review*

### Methodology
*Pending detailed review*
```

## Relevance Scoring

Papers are scored based on keyword matches in title + abstract:
- Default keywords: transformer, attention, llm, language model, diffusion, etc.
- Threshold: Only papers with score >= 1 are logged
- High relevance: Score >= 5 triggers notification

## State Tracking

- **State file**: `.arxiv-state.json`
- Tracks: Last run time, papers already seen
- Prevents duplicate logging of same papers

## Integration

This script integrates with the heartbeat monitoring system defined in `HEARTBEAT.md`:

### Daily Checks (2:00 AM)
```markdown
### Literature Monitoring
- Run arxiv-watcher for relevant categories (cs.AI, cs.LG, stat.ML)
- Check for new papers from key authors/conferences
- **Action:** If highly relevant papers found → add to RESEARCH_LOG.md, notify human
```

## Examples

### Find ML Papers
```bash
node arxiv-watcher.js cs.LG
```

### Find NLP Papers
```bash
node arxiv-watcher.js cs.CL
```

### Find Computer Vision Papers
```bash
node arxiv-watcher.js cs.CV
```

## Troubleshooting

### No Papers Found
- Check internet connection
- Verify ArXiv API is accessible
- Try increasing `maxResults`

### Duplicate Papers
- State file may be corrupted
- Delete `.arxiv-state.json` and run again

### Low Relevance Scores
- Edit `keywords` array in config
- Add domain-specific terms
- Lower relevance threshold

## Future Enhancements

- [ ] Add support for keyword-specific queries
- [ ] Integrate with Semantic Scholar API
- [ ] Filter by citation count
- [ ] Generate automatic summaries
- [ ] Send Slack notifications for high-relevance papers

---

**Version:** 1.0.0
**Created:** 2026-02-24
