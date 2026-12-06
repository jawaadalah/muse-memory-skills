# Memory Views — complete .base file

Save as `Memory Views.base` in the vault root. Adjust the freshness window
(the `30` in the Needs Re-verification filter) to the vault's needs.

```yaml
filters:
  and:
    - 'file.ext == "md"'

formulas:
  days_since_verified: 'if(verified_at, (today() - date(verified_at)).days, "")'

properties:
  note.status:
    displayName: "Status"
  note.confidence:
    displayName: "Confidence"
  note.verified_at:
    displayName: "Verified"
  note.source:
    displayName: "Source"
  note.superseded_by:
    displayName: "Superseded By"
  formula.days_since_verified:
    displayName: "Days Since Verified"

views:
  - type: table
    name: "Active Claims"
    filters:
      and:
        - 'status == "active"'
    order:
      - file.name
      - confidence
      - verified_at
      - source
    sort:
      - property: verified_at
        direction: ASC

  - type: table
    name: "Needs Re-verification"
    filters:
      and:
        - 'status == "active"'
        - 'formula.days_since_verified > 30'
    order:
      - file.name
      - verified_at
      - formula.days_since_verified
      - source
    sort:
      - property: formula.days_since_verified
        direction: DESC

  - type: table
    name: "Disputed"
    filters:
      and:
        - 'status == "disputed"'
    order:
      - file.name
      - confidence
      - verified_at
      - source

  - type: table
    name: "Superseded"
    filters:
      and:
        - 'status == "superseded"'
    order:
      - file.name
      - superseded_by
      - verified_at

  - type: table
    name: "Orphan Notes"
    filters:
      and:
        - 'file.backlinks.length == 0'
    order:
      - file.name
      - status
      - verified_at
```

Notes:

- The Orphan view relies on `file.backlinks`, which is slow in large
  vaults and does not refresh when the vault changes. Confirm candidates
  with a link search before acting on them.
- Sort directions are exactly `ASC` / `DESC`. Anything else is ignored.
- `days_since_verified` takes `.days` off the Duration before any numeric
  comparison — see the traps in the SKILL.md.
