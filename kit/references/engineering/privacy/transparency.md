# Transparency and truth

A principle of the privacy rule set. Its index, [`README.md`](README.md), lists every rule in one line
and holds what spans the principles: their collisions, the definition of done and the reviewer protocol. The
levels and the deviation protocol are [`../README.md`](../README.md)'s.

> The policy describes the code; the code does not get to outrun the policy.

## Rules

- **PRIV-22 (MUST).** The user-visible privacy text matches what the code does: categories, purposes, recipients,
  retention. A new recipient or purpose ships its text change in the same PR.
- **PRIV-23 (MUST).** No invented certification, guarantee, figure or partner appears in legal, marketing or security
  text. A claim is either implemented or removed.
- **PRIV-24 (SHOULD).** The text is in the product's language, at the reading level of its users, and names a contact
  for the right it describes.
- **PRIV-25 (SHOULD).** A breach has a written path: who detects, who decides, who notifies, within which deadline.
  The path exists before it is needed.

## Reviewer checks

- Does the policy text still describe this code after the change?
- Is every claim on this page backed by the code or an approval?
- Is there a named contact for the right this page describes?
