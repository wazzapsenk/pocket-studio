# Usage and cost

Pocket Studio is free. It uses your Claude plan or API account, and agents use more than a normal chat.

## Measured

One run each, on 23 December 2026, with Claude Opus 5.6. Prices are the API-equivalent cost that Claude Code reports. On a Claude subscription you are not billed this
amount; the work counts toward your plan's limits.

| Step | Time | API-equivalent |
|:--|--:|--:|
| One-line idea to three researched directions | 2 min 40 s | 1.70 USD |
| Picked direction to a full design document | 4 min 10 s | 1.20 USD |
| New Unity 6 project: packages, settings, three scenes, first commit | 5 min | none, it is a script |
| First playable of [Light Shy](../examples/light-shy): one night, eight ships, tests, a separate tester | 31 min | 6.44 USD |
| Painted look: about 20 drawings, 2D light, animation, two critiques | 51 min | 9.69 USD |

Your numbers will differ. Light Shy is one level. We have not measured a finished game, so watch your usage during the first days.

## What it adds to every session

About 3,500 tokens: the names and descriptions of 28 roles and 5 skills. If you mostly work on other things, turn the plugin off there with `/plugin`.

## Spend less

- **Ask for one role** when you know who you need: "use pocket-studio:unity-developer to fix the jump". It skips the planning round.
- **Use a smaller model for routine work.** Every role follows the model you choose with `/model`.
- **Decide early.** Changing direction after a build costs more than one more question at the start.
- **Paid art and sound tools** are separate and always ask before they spend. In auto and bypass modes, that question comes from the assistant in chat, not from the hook.
