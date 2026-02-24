# Slack Formatting Fix - Summary

**Date:** 2026-02-24

---

## Problem

Slack doesn't support standard Markdown formatting:
- ❌ `**text**` (double asterisks) - doesn't render as bold
- ❌ Tables `| col | col |` - don't render at all
- ❌ Complex formatting - looks messy

---

## Solution

Updated all system prompts and templates to use **Slack-compatible Markdown**.

### What Changed

#### 1. Bold Text
- Was: `**STATUS:**` (doesn't work)
- Now: `*STATUS:*` (renders as bold)

#### 2. Tables
- Was: `| Project | Phase |` (doesn't render)
- Now: Lists with bullets
  ```
  Projects:
  • transformer-training (Phase 4)
  • diffusion-model (Phase 3)
  ```

#### 3. Lists
- Still work fine with `•` or numbers
- Better readability in Slack

---

## Files Updated

### Core Files
- `.system-prompt.txt` - Added Slack formatting section with examples
- `SOUL.md` - Updated Communication Style with Slack-compatible examples
- `SLACK-FORMATTING.md` - Complete guide created

### Examples

#### Before (Bad for Slack):
```
**STATUS:** Main Communicator Ready

| Project | Phase |
|---------|-------|
| transformer-training | 4 |
| diffusion-model | 3 |
```

#### After (Good for Slack):
```
*STATUS:* Main Communicator Ready

Projects:
• transformer-training (Phase 4)
• diffusion-model (Phase 3)
```

---

## Quick Reference

| Format | Wrong ❌ | Right ✅ |
|--------|----------|----------|
| Bold | `**text**` | `*text*` |
| Italic | `**text**` | `_text_` |
| Code | N/A | `` `code` `` |
| Lists | N/A | `• item` |
| Tables | `| a \| b \|` | Use lists |

---

## Templates

### Status Update
```
*STATUS:* Main Communicator Ready

Active Projects:
• [from ACTIVE_PROJECTS.md]

Pending:
• [sign-offs, GPU jobs]

How can I help?
```

### Sign-Off Request
```
*[SIGN-OFF REQUIRED]*

*Phase:* Implementation Complete

*Summary:*
• Training complete
• Achieved 92% accuracy

*Files:*
• `src/models/transformer.py`
• `src/train.py`

*Awaiting:* APPROVE or REDO
```

### GPU Job Proposal
```
*[SIGN-OFF REQUIRED] GPU Job Proposed*

*Job:* job-20260224-103000
*Command:* `python train.py --epochs 100`
*GPUs:* 1
*Duration:* ~24 hours

*Risks:*
• May exceed GPU memory

*Awaiting:* SIGN or REJECT
```

---

## Rules for Agents

1. ✅ Use `*text*` for bold (single asterisks)
2. ✅ Use lists instead of tables
3. ✅ Use `code` for commands and files
4. ✅ Keep messages concise
5. ❌ Don't use `**text**` (doesn't render)
6. ❌ Don't use tables (don't work)
7. ❌ Don't use complex formatting

---

## Testing

**Gateway restarted** - New formatting is now active.

Next time the agent posts in Slack, messages should render properly with:
- Bold text using `*asterisks*`
- Clean lists instead of broken tables
- Readable, professional format

---

**Result:** Slack messages will now render correctly and look professional.
