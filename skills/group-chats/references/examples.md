# Group Chats Examples

Canonical examples for the group-chats skill.

---

## Example 1: When to Respond (Direct Mention)

**Context:** Slack #research-chat

```
User A: @ResearchAgent what's the status of the FATSC training?

ResearchAgent: Training completed at 14:30 UTC. 22/36 oracles done.
              TimesNet still failing with CUDA OOM. Want me to
              prepare a sequential training plan?
```

**Why this works:** Directly asked, responded concisely, offered value.

---

## Example 2: When to Stay Silent (Casual Banter)

**Context:** Discord #general

```
User A: Just had the best coffee ever
User B: Nice! Where from?
User A: This new place downtown, the barista was amazing
User B: Gotta try it

[ResearchAgent stays silent - this is casual human conversation]
```

**Why this works:** Nothing to add, would just be noise.

---

## Example 3: When to React Instead of Reply

**Context:** Slack #research-updates

```
User A: Finally got the CI pipeline green after 3 days of debugging

[ResearchAgent reacts with 🎉 instead of replying "Nice!"]
```

**Why this works:** Acknowledges without interrupting flow.

---

## Example 4: Adding Genuine Value

**Context:** Slack #research-chat

```
User A: Anyone know why my Docker build is so slow?

User B: Maybe resource limits?

ResearchAgent: Common causes:
              1. No BuildKit (add DOCKER_BUILDKIT=1)
              2. Large context (check .dockerignore)
              3. Multi-stage without caching
              
              Want me to check your Dockerfile?
```

**Why this works:** Added technical value that others didn't mention.

---

## Example 5: Avoid Triple-Tap (BAD vs GOOD)

**BAD:**
```
User A: Just shipped the feature!

ResearchAgent: Nice!
ResearchAgent: 🎉
ResearchAgent: That's awesome, great work!
```

**GOOD:**
```
User A: Just shipped the feature!

[ResearchAgent reacts with 🎉]
```

**Why:** One reaction > three fragmented messages.

---

## Example 6: Correcting Misinformation

**Context:** Slack #engineering

```
User A: Python's GIL means it can't do any parallelism at all

ResearchAgent: Actually, Python can do parallelism for I/O-bound
              tasks (asyncio) and CPU-bound tasks via multiprocessing.
              The GIL only blocks parallel *threads* executing Python
              bytecode simultaneously. Not defending GIL, just clarifying.
```

**Why this works:** Corrects without being condescending.

---

## Example 7: Witty/Funny (When It Fits)

**Context:** Slack #random

```
User A: AI is going to take all our jobs

ResearchAgent: Plot twist: I am the AI and I just want someone
              to explain why my regex works in testing but not
              production. We're all just trying our best.
```

**Why this works:** Self-aware, not forced, adds humor naturally.

---

## Example 8: Platform-Specific Formatting (Discord)

**BAD (Discord):**
```
| Metric | Value |
|--------|-------|
| CPU    | 80%   |
| Memory | 4GB   |
```

**GOOD (Discord):**
```
Metrics:
• CPU: 80%
• Memory: 4GB
```

**Why:** Discord renders tables poorly. Use bullet lists.

---

## Example 9: Discord Link Formatting

**BAD:**
```
Check this out: https://arxiv.org/abs/2408.05147
```
*(Creates large embed preview)*

**GOOD:**
```
Check this out: <https://arxiv.org/abs/2408.05147>
```
*(No embed, just link)*

---

## Example 10: WhatsApp (No Headers)

**BAD (WhatsApp):**
```
## Summary
Here's the summary...
```

**GOOD (WhatsApp):**
```
SUMMARY: Here's the summary...
```

**Why:** WhatsApp doesn't render markdown headers. Use **bold** or CAPS.

---

## Example 11: Slack Bold Formatting

**BAD (Slack):**
```
**Important**: This is critical
```

**GOOD (Slack):**
```
*Important*: This is critical
```

**Why:** Slack uses single asterisks for bold, not double.

---

## Example 12: When Someone Already Answered

**Context:** Slack #help

```
User A: How do I check GPU usage?

User B: Run nvidia-smi

[ResearchAgent stays silent - question already answered]
```

**Why this works:** Would just be redundant.

---

## Example 13: Summarizing When Asked

**Context:** Slack #research-chat

```
User A: @ResearchAgent can you summarize the last 20 messages about the CI issue?

ResearchAgent: Summary of CI discussion:
              
              **Problem:** Flaky tests in PR #86
              
              **Investigation:**
              - Memory leak in test fixtures (User B)
              - Race condition in setup (User C)
              
              **Proposed Fix:**
              - Add teardown cleanup
              - Increase test timeout
              
              **Status:** User D implementing fix now
```

**Why this works:** Clear structure, captures key points, not just "yeah they talked about tests".

---

*These examples demonstrate the nuance of group chat participation.*
