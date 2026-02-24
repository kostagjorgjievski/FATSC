# #research-chat Channel - Summary

**Added:** 2026-02-24

---

## Purpose

A place for casual discussion about ongoing research work. Less formal than #research-updates.

---

## What It's For

✅ **DO:**
• Ask questions like "How's the training going?"
• Discuss ongoing work
• Get explanations of technical details
• Explore ideas and options
• Casual check-ins
• Progress updates without formal templates

❌ **DON'T:**
• Start new projects (use #research-updates)
• Propose GPU jobs (use #research-updates)
• Request approvals (use #research-updates)

---

## How the Agent Behaves

### In #research-updates (Formal)
```
*[SIGN-OFF REQUIRED] GPU Job Proposed*

*Job:* job-20260224-103000
*Command:* `python train.py --epochs 100`
*Duration:* ~24 hours

Awaiting: SIGN or REJECT
```

### In #research-chat (Casual)
```
User: "How's the transformer training going?"

Training is at 45% (epoch 45/100). The loss curve looks good - it's converged to 0.0198. We're on track to finish by tomorrow morning.

The model is using GPU 0 and performing well. No issues so far.

Want me to send you the latest loss curve?
```

---

## Channel Comparison

| Use case | Channel | Style |
|----------|---------|-------|
| Start new project | #research-updates | Formal |
| Propose GPU job | #research-updates | Formal |
| Approve something | #research-updates | Formal |
| "How's it going?" | #research-chat | Casual |
| "Why this approach?" | #research-chat | Conversational |
| "Explain this" | #research-chat | Informative |
| Project work | #project-[name] | Phase-specific |

---

## Example Interactions

### Progress Question
**You:** "What's the status of the transformer project?"

**Agent:**
```
Right now we have 2 active projects:

• transformer-training - Phase 4, training at 45% complete
• diffusion-model - Phase 3, awaiting your APPROVE

The transformer is training on GPU 0. Loss is down to 0.0198 and looking good.

The diffusion model has been waiting for approval for 2 days. Ready to move forward when you are.
```

### Technical Question
**You:** "Why did you choose that learning rate?"

**Agent:**
```
Good question! I chose 0.001 because:

1. The paper on similar architectures used 0.001 as baseline
2. Lower rates were too slow during testing
3. Higher rates caused instability

The current rate seems stable - loss is decreasing smoothly. We can always adjust if needed.

Want me to try a learning rate sweep?
```

### Casual Check-in
**You:** "Anything I should know about?"

**Agent:**
```
A couple things:

• GPU job job-002 is waiting for your SIGN - it's a 48-hour training run
• The diffusion-model project has been in Phase 3 for 2 days - ready when you are
• ArXiv watcher found 3 new relevant papers this morning

Anything specific you want to dive into?
```

---

## Files Updated

• `.system-prompt.txt` - Added #research-chat behavior section
• `SOUL.md` - Updated channel reference table
• `SYSTEM-INSTRUCTIONS.md` - Added channel-specific behavior
• `CHANNEL-GUIDE.md` - Complete guide created

---

## Gateway Restarted ✅

New channel behavior is now active.

Next time you message @ResearchAgentAPP in #research-chat, it will respond conversationally rather than with formal templates.
