# AI-skills

Skills for Claude Code and other agents that read `SKILL.md` files. Each folder is one skill.

| Skill | What it does |
|---|---|
| [app-update](app-update/SKILL.md) | Lets an Android app update itself from GitHub releases, with small downloads and a card that follows the app's own theme |
| [timaui](timaui/SKILL.md) | TimaUi: a smooth looping video of a monochrome bento grid of UI cards, with only one accent colour |

## Install

Copy the skill's folder into `~/.claude/skills/` (all projects) or `.claude/skills/` (one project):

```bash
git clone https://github.com/ttttima/AI-skills.git
mkdir -p ~/.claude/skills
cp -r AI-skills/app-update AI-skills/timaui ~/.claude/skills/
```

Then, in the app's project, ask for it (“add in-app updates”) or type `/app-update`.
For TimaUi, ask for “a TimaUi animation for my barber shop” or type `/timaui`.
