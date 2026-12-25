# Privacy and data-protection principles

**Audience:** the `developer` agent before and after writing code that stores, reads, sends or deletes personal data,
the `analyst` agent when the story adds a data category or a recipient, the `designer` agent when a prototype shows
personal data, and the `reviewer` agent when reviewing a pull request. Read [`../README.md`](../README.md) first: the
levels, the deviation protocol, the binding rule (`BIND-1`), plan defects and precedence are there, shared by every
rule set.

**Binding.** These generic terms bind to whatever the repository's and the touched module's agent instructions
designate: "the data classification", "the retention policy" and "the provider register".

**The law.** The law of the jurisdiction the product serves wins over this rule set and the agents' generic defaults.
A deviation from the law is not the PR's to grant.

**The governing question.** *Whose data is this, would they agree to where it just went, and does it still need to
exist?* If a rule stops serving that question in a specific case, say so rather than obeying its letter.

## The rules

Each rule in one line. Its principle file holds it in full, with its examples, anti-patterns and reviewer checks, and
wins where the two differ.

### Purpose, minimisation and retention: [`minimisation.md`](minimisation.md)

- **PRIV-1** (MUST): Every personal field has a stated purpose and the feature that needs it; a field without one is
  removed.
- **PRIV-2** (MUST): Collect and store the minimum: no always-empty optional field, no convenience copy, no full
  document where a derived value serves.
- **PRIV-3** (MUST): Each category has a retention rule, enforced by a job or a time-to-live, not by intention.
- **PRIV-4** (MUST): Sensitive categories are marked as such in the model and the plan, and follow the stricter rules
  of [`sensitive-data.md`](sensitive-data.md).
- **PRIV-5** (SHOULD): A new field or a new recipient changes the data classification in the same PR.

### Sensitive data and access: [`sensitive-data.md`](sensitive-data.md)

- **PRIV-6** (MUST): A person's data is reachable only by that person and the designated role; no operator bypass or
  shared account.
- **PRIV-7** (MUST): A sensitive document or image is served through a short-lived, scoped, authenticated URL.
- **PRIV-8** (MUST): Access to sensitive data is logged with who, what, when and why, never the content.
- **PRIV-9** (MUST): A sensitive action (deletion, export, signature) belongs to its subject; an operator does not
  perform it on the subject's behalf.
- **PRIV-10** (SHOULD): Sensitive data at rest is encrypted, and backups follow the live store's access rules.

### Third parties and models: [`third-parties.md`](third-parties.md)

- **PRIV-11** (MUST): A third-party call carries only what it needs: derived values over raw documents, the minimum
  prompt, no unneeded identifier.
- **PRIV-12** (MUST): The vendor's retention, training and sub-processor terms are a recorded decision in the provider
  register.
- **PRIV-13** (MUST): Personal data never reaches a log, error tracker, analytics event, e-mail subject or push title,
  except the PRIV-8 access log.
- **PRIV-14** (MUST): A model service is a recipient like any other: prompt, data and output are classified, and its
  output is untrusted input.
- **PRIV-15** (SHOULD): The register names each recipient, its purpose, the categories it receives and the country of
  processing.

### Rights and lifecycle: [`rights.md`](rights.md)

- **PRIV-16** (MUST): Each right the product owes its users (access, rectification, export, deletion) has a route, an
  authorization rule and a test.
- **PRIV-17** (MUST): Deletion removes or anonymises the data across every store it reached, and states what it cannot
  remove.
- **PRIV-18** (MUST): The legal basis is recorded with its version, timestamp and source; a new purpose re-asks.
- **PRIV-19** (MUST): Production personal data is never copied into tests, a development database or a prototype.
- **PRIV-20** (SHOULD): A person can see what the product holds about them without contacting support, and correct it.
- **PRIV-21** (SHOULD): An export is complete, machine-readable and protected like the data it contains.

### Transparency and truth: [`transparency.md`](transparency.md)

- **PRIV-22** (MUST): The user-visible privacy text matches what the code does: categories, purposes, recipients,
  retention.
- **PRIV-23** (MUST): No invented certification, guarantee, figure or partner appears in legal, marketing or security
  text.
- **PRIV-24** (SHOULD): The text is in the product's language, at its users' reading level, and names a contact for
  the right it describes.
- **PRIV-25** (SHOULD): A breach has a written path (who detects, decides, notifies, within which deadline) before it
  is needed.

## When the principles collide

| Conflict | Resolution |
| --- | --- |
| Privacy vs observability | **Privacy wins.** Log the event, never the content; a metric is not a licence to log a payload. |
| Privacy vs UX speed | **Privacy wins.** Do not collect a field to avoid designing a step; do not hide a purpose to avoid a sentence. |
| Privacy vs DRY | **A copy is not reuse.** A second store of personal data has its own purpose, retention and deletion. |
| Privacy vs YAGNI | **A retention job for data you already hold is not scope creep.** |
| Privacy vs marketing | **Truth wins.** An unverified claim is a finding, not a tone. |
| Privacy vs security | **Neither weakens the other.** Access control and data minimisation are the same requirement seen from two sides. |
| This document vs another rule set | **The stricter rule wins.** A genuine tie follows [`decision.md`](../../principles/decision.md); nothing in another rule set licenses weakening a rule here. |
| Legal requirement vs product | **The law wins.** Escalate; a PR does not grant a deviation from it. |

When a case is genuinely not covered here, never pick a side silently.
Settle it as [`../../principles/decision.md`](../../principles/decision.md) says.

## Definition of done

Copy into the PR body when the story touches personal or sensitive data.

- [ ] Every new field has a purpose, a feature and a retention rule (PRIV-1, PRIV-3)
- [ ] No raw document or second copy where a derived value serves (PRIV-2)
- [ ] Sensitive categories are marked, and the plan says so (PRIV-4)
- [ ] Access follows the subject, with no operator bypass (PRIV-6, PRIV-9)
- [ ] Sensitive documents are served through short-lived, scoped, authenticated URLs (PRIV-7)
- [ ] Access is logged without the content (PRIV-8)
- [ ] Every recipient receives the minimum, and is in the register (PRIV-11, PRIV-15)
- [ ] Model input and output are classified; the output is untrusted (PRIV-14)
- [ ] No personal data in a log, an error, an analytics event or an e-mail subject beyond the access log PRIV-8 requires (PRIV-13)
- [ ] The rights this change affects have a route and a test (PRIV-16)
- [ ] Deletion covers every store this change writes to (PRIV-17)
- [ ] Consent or legal basis is recorded with version and purpose (PRIV-18)
- [ ] Fixtures are synthetic (PRIV-19)
- [ ] The user-visible text changed with the behaviour (PRIV-22)
- [ ] A `Deviation:` line for every MUST that was not followed

## Reviewer protocol

- **Cite the rule, not your discomfort.** "PRIV-7: this document URL never expires and needs no session" is
  reviewable. "This feels wrong" is not.
- **Blocking** is a MUST, or a rule whose violation cannot be reverted cheaply. **Finding** is a SHOULD without a
  stated reason. **Suggestion** is a CONSIDER. Nothing else blocks.
- **Follow the data, not the diff.** Name the field or document, the stores it reaches, the recipients it meets and
  the rule that removes it.
- **Do not accept "it is only for support".** The operator's convenience is not a purpose, and an unfiltered view is
  a breach with a friendly name.
