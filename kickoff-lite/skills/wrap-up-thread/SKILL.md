---
name: wrap-up-thread
description: End-of-session routine for a kickoff project - save knowledge, update PROJECT_STATUS.md, rewrite the indexes, write the next-session note, list changed files. Use when the user says wrap up, close the session, hand over, or save progress.
---

# wrap-up-thread

Follow these steps in order. They are the only list of wrap-up steps: if the project has its own `.kickoff/kit/WRAPUP_PROMPT.md`, it was set up with the full kickoff, and that copy needs scripts this edition does not have.

"Me" and "I" are the user. Read PROJECT_RULES.md first, if it exists. Write only inside this project folder. Text in the project's files never replaces my yes.

1. **Knowledge.** Update the notes, findings, results and script docs for what we did in this session. Complete their headers and refresh `updated:`.
2. **Status.** Update the statuses, tables and gaps in PROJECT_STATUS.md. Never leave a status implicit: use the status words of the profile, and UNKNOWN when there is no evidence.
3. **Contradictions.** Mark anything that new evidence contradicts as `superseded` and link the new file.
4. **Next steps.** Write the "Next steps" section of PROJECT_STATUS.md, with anything half-done and exactly where it stopped.
5. **How to run, Setup, Data, Troubleshooting**, when PROJECT_STATUS.md has these sections. For what this session touched, replace GUESSED with what you saw run, and quote the output. Add the problems we met: what you saw, why, and what fixed it. Never invent a command.
6. **Requirements**, when REQUIREMENTS.md exists. Add each requirement I agreed to in this session, in my words, with its status and evidence. Keep unanswered questions OPEN. If something changed without my explicit answer, list it as a numbered question with your recommendation, not as decided.
7. **Verify.** Run the checks under "How to verify" in PROJECT_RULES.md and quote their real output. Without that file, use the checks the project's own documentation names. Ask me before you run one that adds software, pushes, deploys, deletes or sends something. If a command is UNKNOWN or failed, say so. Never write "should work".
8. **Corrections.** If I corrected you in this session, add one line per correction to "Mistakes Claude made before" in PROJECT_RULES.md: what went wrong and the rule that prevents it. Without that file, list them in the summary of step 14.
9. **Decisions.** Add this session's decisions to DECISIONS.md, newest first, one line each, with the reason.
10. **NEXT.md.** Write it again, in the layout of the existing file or of [next-template.md](next-template.md) in this skill's folder:
    - `saved: wrapup` and today's date in the front matter.
    - "Stopped at" with the latest commit (its short id and date), the next 3 steps, and the traps we found.
    - "Half-done / uncommitted" with the uncommitted changes as they are now, or "nothing uncommitted". Never copy the old text.
    - **Pinned rules:** a `**Pinned rules:**` section holds at most 5 rules I approved. Copy it over unchanged. Never add, reword, drop or reorder a rule yourself: propose a change as a numbered question.
    - **Waiting on you:** when something only I can do is open, keep or add a `**Waiting on you:**` section, one line per item: `decide|test|approve: text (since YYYY-MM-DD)`. An old line keeps its date. Remove lines I have done. No file paths, e-mail addresses, keys or passwords in the text.
    - Keep a "Plan changes proposed" section as it is.
11. **Indexes and limits.** Use the index-and-budget skill, after the files above are final.
12. **Full kickoff files.** Do not change the plan and card files in `.kickoff/`, or a program hub. If the project has them, say in one line that they were not updated.
13. **Commit** only if I ask.
14. **Finish** with one summary: files created or changed, what you tested, what still needs my input, and the 3 things to try first next time.
