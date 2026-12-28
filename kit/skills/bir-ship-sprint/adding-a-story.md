# Ship sprint: adding a story to a running sprint

Read only when the user asks this session to add a story to the run.
Section names are `SKILL.md`'s.
The snapshot call and the plan components are in `snapshot.md`.

Take an added story through all of the queue's own steps:

1. **Check whether it is already in the run** (queued, in a lane, staged,
   shipped or dropped). If it is, say where it stands, and change nothing. A
   story dropped in this run joins again only on a re-run.
2. **Check it.** Re-read its status from the snapshot
   (`gh-board.sh status <id>`). When it is missing, run one
   `snapshot --refresh`. Enrich it with the *Snapshot* GraphQL call. Then run
   the queue's steps 1 to 4. The story is not added when it is:
   - not in `tracker.statuses.ready`;
   - already shipped;
   - an epic;
   - behind a blocker neither closed nor in the run;
   - dependent on a story with a failed verification in this run.

   Then tell the user why, and the command that fixes it (`bir-groom <id>`,
   `bir-ship <blocker>`).
   Log `story.skipped`.
3. **Read its plan components** (*Plan components*). If you cannot read the
   plan, stop and ask, for this story alone.
4. **Place it** among the stories still waiting, never ahead of one in a lane or
   staged.
   - It goes after every blocker it has in the run.
   - Then it is ordered by Priority and issue number among the waiting stories
     (steps 5 and 6).
   - If it makes a cycle with a queued story, do not add it. Say which story.
5. **Record it.**
   1. Log `story.queued` with `reason=added`, its `position` and `components`.
   2. Add its row to the run file, the `Reason in the queue` column starting
      `added mid-run`.
   3. Publish the run file.

   Always write both the event and the row.
   Why: no lane takes a story whose row has no `story.queued`.
6. **Fill a free lane at once** (*Lanes and resource locks*). Otherwise it waits
   its turn, like any queued story.

A story the user adds after `run.end` is a new run.
