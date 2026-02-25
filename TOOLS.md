# TOOLS.md - Local Notes

Skills define *how* tools work. This file is for *your* specifics — the stuff that's unique to your setup.

## Slack Channels

| Channel | ID | Purpose |
|---------|-----|---------|
| `#research-planning` | C0AG9PZQ9D5 | Project planning, spec creation before workers |
| `#research-updates` | C0AGFPTDU3F | Progress updates, completions, worker summaries |
| `#research-chat` | C0AH49E5TAM | Q&A, discussions (current channel) |
| `#research-handoffs` | C0AGMQZDW13 | Sign-off requests, handoffs, approvals |

## Remote Servers

### sp-1 (GPU Server)
- **Host:** 192.168.125.151 (or `sp-1`)
- **User:** kosta
- **SSH Key:** `~/.ssh/openclaw_sp1`
- **Resources:** 10x NVIDIA 3080 TI GPUs

---

## What Goes Here

Things like:
- Camera names and locations
- SSH hosts and aliases  
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras
- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH
- home-server → 192.168.1.100, user: admin

### TTS
- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.
