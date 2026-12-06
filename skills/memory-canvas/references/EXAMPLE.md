# Minimal memory canvas

Two verified edges and one unverified edge (red, labeled). In real work,
generate this with a JSON serializer — it is shown formatted for reading.

```json
{
  "nodes": [
    {
      "id": "a1b2c3d4e5f60718",
      "type": "file",
      "x": 0,
      "y": 0,
      "width": 320,
      "height": 200,
      "file": "Person Amina Rahman.md"
    },
    {
      "id": "b2c3d4e5f6071829",
      "type": "file",
      "x": 460,
      "y": 0,
      "width": 320,
      "height": 200,
      "file": "Project Northstar Status.md"
    },
    {
      "id": "c3d4e5f60718293a",
      "type": "text",
      "x": 230,
      "y": 300,
      "width": 320,
      "height": 140,
      "text": "## Goal\nShip Northstar v1"
    }
  ],
  "edges": [
    {
      "id": "d4e5f60718293a4b",
      "fromNode": "a1b2c3d4e5f60718",
      "fromSide": "right",
      "toNode": "b2c3d4e5f6071829",
      "toSide": "left",
      "label": "leads"
    },
    {
      "id": "e5f60718293a4b5c",
      "fromNode": "b2c3d4e5f6071829",
      "fromSide": "bottom",
      "toNode": "c3d4e5f60718293a",
      "toSide": "top",
      "label": "serves"
    },
    {
      "id": "f60718293a4b5c6d",
      "fromNode": "a1b2c3d4e5f60718",
      "fromSide": "bottom",
      "toNode": "c3d4e5f60718293a",
      "toSide": "left",
      "color": "1",
      "label": "unverified: possibly owns the goal"
    }
  ]
}
```

Validation reminders: IDs are unique 16-char hex; every edge endpoint
exists; the unverified edge is preset color `"1"` with a label starting
`unverified:`.
