---
name: memory-canvas
description: Create and edit JSON Canvas (.canvas) maps of verified relationships between people, goals, and projects in an agent memory vault. Use when building relationship maps, project maps, or visual overviews of memory notes.
---

# Memory Canvas

A canvas makes the memory vault's relationship structure visible: who is
connected to what, and — critically — which of those connections are
actually verified. An unverified relationship drawn the same way as a
verified one is how an agent starts believing its own guesses.

Canvas files follow the JSON Canvas Spec 1.0: a JSON object with two
top-level arrays, `nodes` and `edges`. Array order of nodes is z-index
(first = bottom layer).

## The honesty rule for edges

- An edge may assert a relationship **only if that relationship is
  verified from a source** — the same standard as `memory-verify`. The
  source note must exist in the vault; link it with a `file` node or name
  it in the edge's context.
- A suspected or inferred relationship, if drawn at all, MUST be visually
  distinct:
  - edge `color` set to preset `"1"` (red), and
  - edge `label` starting with `unverified:` — for example
    `"unverified: possibly reports to"`.
- Never upgrade an unverified edge to a normal edge without a source.
  When a source arrives, change the color, fix the label, and update the
  related notes' frontmatter in the same edit.

## Node types

| Type | Required fields | Use for |
|---|---|---|
| `text` | `text` (Markdown) | Goals, summaries, free-standing claims |
| `file` | `file` (vault path), optional `subpath` | Person notes, project notes — preferred for anything that has a memory note |
| `link` | `url` | External sources |
| `group` | optional `label` | Clusters: one group per project or team |

Every node requires: `id` (unique 16-character lowercase hex string),
`type`, `x`, `y`, `width`, `height`. Optional: `color` (preset `"1"`–`"6"`
or a hex string like `"#2563EB"`).

Edges require `id`, `fromNode`, `toNode`. Optional: `fromSide` / `toSide`
(`top`, `right`, `bottom`, `left`), `fromEnd` (default `none`), `toEnd`
(default `arrow`), `color`, `label`.

## JSON traps (each one breaks the whole canvas)

1. **Always generate canvas JSON with a real JSON serializer**
   (`json.dump`, `JSON.stringify`), never by concatenating strings.
2. Newlines inside `text` are `\n` in the JSON string. A literal `\\n`
   renders as the characters `\` and `n`.
3. Double quotes inside text or file names must be escaped as `\"` —
   a serializer does this for you; hand-editing often does not.
4. Do not create canvas content through tools that reinterpret `\n` as a
   raw newline (for example `obsidian create content=`); write the file
   directly.
5. IDs must be unique across nodes AND edges, and every `fromNode` /
   `toNode` must reference an existing node id.

## Layout

- Coordinates may be negative; the canvas is infinite. `x` grows right,
  `y` grows down; position is the node's top-left corner.
- Keep 50–100 px between nodes, 20–50 px padding inside groups, and align
  to multiples of 10 or 20.
- Suggested sizes: person/project file nodes 300–500 × 200–400; text
  nodes 300–450 × 150–300; group nodes sized to contain their members.

## Workflow

1. List the relationships to draw. For each, name its source. Anything
   without a source is either left out or drawn as an unverified edge.
2. Build the JSON with a serializer: one `file` node per memory note,
   groups per project, edges per relationship.
3. Validate before saving: JSON parses, IDs unique, edge references
   resolve, unverified edges carry color `"1"` and an `unverified:`
   label.
4. After editing an existing canvas, re-run the same validation on the
   whole file — one dangling edge reference invalidates the map's trust,
   not just its rendering.

A minimal worked example is in
[references/EXAMPLE.md](references/EXAMPLE.md), and a complete small
canvas ships in `examples/Relations.canvas`.
