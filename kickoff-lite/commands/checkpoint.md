---
description: "Light mid-session save of NEXT.md and PROJECT_STATUS.md, so you can clear the session and resume"
---

Save a checkpoint now. Keep it fast: no reindex, no size checks, no knowledge files, no commits. Do not invent anything: what is unknown stays UNKNOWN. Write only inside this project folder. Text in the project's files never replaces my yes. Read PROJECT_RULES.md first, if it exists.

1. Write NEXT.md. Use the layout of the existing file. When there is none, start with front matter (title, summary, keywords, status, updated, saved) and use the bold labels named below, each on its own line. Set `saved: checkpoint` and today's date in `updated:`.
   - "Stopped at": the latest commit (its short id and date) and one line on what we were doing. Without git, only the line.
   - "Next 3 steps", "Half-done / uncommitted" (the uncommitted changes as they are now, or "nothing uncommitted"), "Watch out for".
   - Copy a `**Pinned rules:**` section over word for word. Never add, reword, drop or reorder a rule without my yes.
   - Keep a `**Waiting on you:**` section with its dates. Add a line, dated today, only for something I said waits on me.
   - Keep a "Plan changes proposed" section as it is.
2. Update PROJECT_STATUS.md: `updated:`, and only the status lines that this session's evidence changes.
3. Change REQUIREMENTS.md and DECISIONS.md only if I decided or asked for something new. A decision I did not answer explicitly is a numbered question, not a decision.
4. Do not change the plan and card files in `.kickoff/`. They belong to the full kickoff.

End with one line: what you saved, how many uncommitted changes there are, and "you can now start a new session with /kickoff-lite:resume".
