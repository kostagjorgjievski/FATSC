# Slack Formatting Guide for OpenClaw Agents

*Important: Use Slack-compatible Markdown in all messages*

---

## Slack Markdown vs Standard Markdown

### Bold Text

*Standard Markdown:* `**text**`
*Slack:* ❌ Doesn't work

*Slack:* `*text*`
*Result:* *text* (bold)

✅ Use: `*STATUS:* Main Communicator Ready`
❌ Don't use: `**STATUS:** Main Communicator Ready`

---

### Italic Text

*Standard Markdown:* `__text__` or `*text*`
*Slack:* `_text_` (underscores)

✅ Use: `_Important_ note`
❌ Don't use: `__Important__ note`

---

### Code

*Inline code:* `` `code` ``
*Code blocks:* ```triple backticks``

✅ Works correctly in both

---

### Lists

*Bullet lists:*
```
• Item 1
• Item 2
• Item 3
```

*Numbered lists:*
```
1. First item
2. Second item
3. Third item
```

✅ Both work well in Slack

---

### Tables

*Standard Markdown:*
```
| Column 1 | Column 2 |
|----------|----------|
| Data 1   | Data 2   |
```

*Slack:* ❌ NOT SUPPORTED

*Instead, use lists:*
```
*Projects:*
• transformer-training - Phase 4
• diffusion-model - Phase 3

*GPU Jobs:*
• job-001: Awaiting signature
• job-002: Running on GPU 0
```

---

## Message Templates

### Status Update

✅ Good:
```
*STATUS:* Main Communicator Ready

*Active Projects:*
• transformer-training (Phase 4)
• diffusion-model (Phase 3)

*Pending GPU Jobs:*
• job-20260224-103000 (awaiting SIGN)

How can I help?
```

❌ Bad:
```
**STATUS:** Main Communicator Ready

| Project | Phase |
|---------|-------|
| transformer-training | 4 |
| diffusion-model | 3 |
```

---

### Project Status

✅ Good:
```
*Project:* transformer-training

*Phase:* 4 (Implementation)

*Progress:*
• Training: 45% complete (epoch 45/100)
• Loss: 0.0198
• GPU: Using GPU 0 (NVIDIA 3080 TI)

*Blocks:*
None

*Next:*
Complete training by tomorrow
```

❌ Bad:
```
**Project:** transformer-training

| Metric | Value |
|--------|-------|
| Phase | 4 |
| Progress | 45% |
```

---

### GPU Job Proposal

✅ Good:
```
*[SIGN-OFF REQUIRED] GPU Job Proposed*

*Job:* job-20260224-103000
*Project:* transformer-training
*Command:* `python train.py --epochs 100`
*GPUs:* 1
*Duration:* ~24 hours
*Cost:* 24 GPU-hours

*Purpose:*
Train baseline transformer model on custom dataset

*Dependencies:*
• Data: `/data/dataset` ✓
• Config: `configs/base.yaml` ✓

*Risks:*
• May exceed GPU memory with large batch size

*Awaiting:* `SIGN job-20260224-103000`
```

❌ Bad:
```
**[SIGN-OFF REQUIRED] GPU Job Proposed**

| Field | Value |
|-------|-------|
| Job | job-20260224-103000 |
| GPUs | 1 |
```

---

### Sign-Off Request

✅ Good:
```
*[SIGN-OFF REQUIRED]*

*Phase:* Implementation Complete

*Summary:*
Training complete for transformer-training model. Achieved 92% accuracy on test set.

*Files Changed:*
• `src/models/transformer.py` - Added attention mechanism
• `src/train.py` - Fixed learning rate scheduler
• `outputs/results.json` - Final metrics

*Tests:* Pass
*Linter:* Pass

*Awaiting:* `APPROVE` to merge or `REDO` with changes
```

❌ Bad:
```
**[SIGN-OFF REQUIRED]**

| Category | Status |
|----------|--------|
| Tests | Pass |
| Linter | Pass |
```

---

### Error Messages

✅ Good:
```
*ERROR:* GPU job failed

*Job:* job-20260224-103000
*Error:* CUDA out of memory
*Details:* Tried to allocate 15GB but only 12GB available

*Fix:*
Reduce batch size from 64 to 32
```

❌ Bad:
```
**ERROR:** GPU job failed

| Field | Value |
|-------|-------|
| Job | job-20260224-103000 |
| Error | CUDA OOM |
```

---

## Quick Reference

| Format | Standard | Slack | Works? |
|--------|----------|-------|--------|
| Bold | `**text**` | `*text*` | Use Slack |
| Italic | `*text*` | `_text_` | Use Slack |
| Code | `` `code` `` | `` `code` `` | ✅ Both |
| Code block | ``` ``` ``` | ``` ``` ``` | ✅ Both |
| Lists | `- item` | `• item` | ✅ Both |
| Tables | `| a \| b \|` | ❌ None | Don't use |

---

## Examples

### Project Announcement

✅ Good:
```
*NEW PROJECT STARTED*

*Project:* quantum-transformers
*Lead:* @kosta
*Goal:* Implement quantum-inspired attention mechanism

*Phase:* 1 (Discussion & Planning)

*Team:* @kosta @researcher

Join the discussion in: #project-quantum-transformers
```

---

### Daily Summary

✅ Good:
```
*DAILY RESEARCH SUMMARY*

*Papers Reviewed:*
• "Attention Mechanisms in LLMs" (arXiv:2402.12345)
• "Sparse Transformers for Long Sequences" (arXiv:2402.12346)

*Active Projects:*
• transformer-training: 45% complete
• diffusion-model: Specification phase

*GPU Jobs:*
• Running: job-001 (GPU 0)
• Awaiting SIGN: job-002

*Issues:*
None

Tomorrow: Continue transformer training
```

---

## Rules

1. ✅ Use `*text*` for bold (single asterisks)
2. ✅ Use `_text_` for italic (underscores)
3. ✅ Use lists instead of tables
4. ✅ Keep messages concise and readable
5. ❌ Don't use `**text**` (doesn't work)
6. ❌ Don't use tables (don't render)
7. ❌ Don't use complex formatting (hard to read)

---

*Remember: Slack messages should be clean, readable, and use compatible formatting.*
