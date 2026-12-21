# Presenter: publishing a run

Read only when a run is published: a default `demo <id>`, or `--publish` (*5. Publish* of `presenter.md`). A
`--dry-run` stops before it.

A run is a record (`~/.bir/kit/references/records.md`): it is published at its own path,
`.bir/demos/<story>/local/<run>/`, on the repository's `bir` branch, an orphan branch never merged and never
rewritten. Only `record.py` writes it; run these from the repository root, `<run-path>` that relative path
(`.bir/demos/<story>/local/<run-id>`):

```bash
python3 ~/.bir/kit/scripts/demo.py render --run <run-path> --repo <owner>/<repo>   # links the images to the bir branch
python3 ~/.bir/kit/scripts/record.py publish --path <run-path> --repo <owner>/<repo> \
  --message "demo: #<id> <run-id> @ <head>" --trailer "<trailer>"
gh issue comment <id> --body-file <run-path>/comment.md
touch <run-path>/published
```

Everything in the run folder but `.private/` is published. A run replaces the story's older run on the branch's tip;
the branch's history keeps it, and demos are never pruned. `record.py` refuses a `bir` branch bir did not write: a
stop and ask, never a push elsewhere. The comment's marker, `<!-- bir-demo story=<id> target=local run=<run-id>
head=<head> -->`, is how `ship` and `ship-sprint` know the head already has its demo. Then the presenter's earlier
demo comment on the story — its body holds `<!-- bir-demo story=<id> target=local` and the `ai-agent: presenter`
marker — has lost its images: replace its body with one line, `Superseded by <link to the new comment>.`, and your
footer:

```bash
gh api repos/<owner>/<repo>/issues/<id>/comments --paginate \
  --jq '.[] | select(.body | contains("ai-agent: presenter")) | select(.body | contains("bir-demo story=<id> target=local ")) | .id' \
  | sed '$d'   # --paginate runs --jq once per page: select item by item, then drop the newest, the one just posted
gh api -X PATCH repos/<owner>/<repo>/issues/comments/<comment-id> -f body="<one line and footer>"
```

A comment posted before demos moved links to the retired `demo` branch: it keeps its images, since that branch is
left as it is.
