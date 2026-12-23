# AI-skills

Skills for Claude Code and other agents that read `SKILL.md` files. Each folder is one skill.

| Skill | What it does |
|---|---|
| [app-update](app-update/SKILL.md) | Lets an Android app update itself from GitHub releases, with small downloads and a card that follows the app's own theme |
| [TimaUI](TimaUI/SKILL.md) | Makes a silent, smooth 24-second video of a grid of UI cards, where every card animates on its own clock, in two grey ramps plus one contrast color you pick |

## Install

Copy the skill's folder into `~/.claude/skills/` (all projects) or `.claude/skills/` (one project):

```bash
git clone https://github.com/ttttima/AI-skills.git
mkdir -p ~/.claude/skills
cp -r AI-skills/app-update AI-skills/TimaUI ~/.claude/skills/
```

Then, in the app's project, ask for it (“add in-app updates”) or type `/app-update`.
For TimaUI, ask for “a TimaUI video for my app” or type `/timaui`.

## Credit

TimaUI is the free [bento-ui-motion-grid](https://bento-ui-motion-skill.vercel.app/) skill, renamed, with its own palette rule.
