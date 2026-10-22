---
name: drawio-diagrams
description: >-
  Generates professional AWS and cloud architecture diagrams as editable Draw.io (.drawio) files in one
  consistent house style (current aws4 icons at 78x78 with a white stroke, solid colored container groups,
  sharp black orthogonal arrows, separate text labels, red flow annotations), lints them for overlaps with a
  bundled checker, reviews the rendered PNG until there are no collisions, and exports a DPI-400 PNG (plus
  optional SVG or PDF). Use whenever the user asks to create, draw, update or export an architecture,
  infrastructure, deployment or data flow diagram, turn a repository, CDK/CloudFormation stack or written
  design into a diagram, or wants a .drawio plus PNG, even if they only say "diagram this". Do not use for
  sequence diagrams or quick inline docs where Mermaid is enough.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# Draw.io Diagrams

Produce polished, standardized architecture diagrams as editable `.drawio` files and high resolution PNG exports. One house style keeps every diagram consistent. Two reference diagrams ship in `examples/` and are the ground truth for the style: open them before generating.

## Golden rules

1. **Current AWS icons only**: the `mxgraph.aws4.resourceIcon` set. Never old 2017 gray icons, never emoji, never brand logos for third parties (use a generic icon plus a text label). For services without a dedicated shape, use the closest official icon (for example `bedrock` for agents and knowledge bases, `s3` for S3 Vectors) and disambiguate with the label. Pick names from `references/aws4-icons.md`.
2. **Identical house style**: match `examples/` (icon size, white stroke, solid groups, sharp black orthogonal arrows, separate labels, red annotations). See "Exact style spec".
3. **Lint, render, look, iterate**: run `scripts/check_drawio.py`, render a preview, LOOK at it, fix, repeat until there are no icon or label overlaps and no avoidable arrow crossings. Never stop at the first draft.
4. **Final export**: PNG at DPI-400 (scale `4.17`) with border width `15`.
5. **Save location**: an `assets/` folder next to the working files (repository root or the folder the user referenced). An explicit path from the user wins. Never leave `_preview.png` behind.

## Exact style spec (copy-paste ready)

### Groups (containers)

Solid rounded rectangles (not dashed), pale fill plus darker stroke, and a **separate bold 14pt text cell** as the title (top-left inside the box).

| Group | fillColor | strokeColor |
|---|---|---|
| Outer "AWS Cloud" | `#ffe6cc` | `#d79b00` (arcSize=3) |
| Green (frontend, knowledge, external) | `#d5e8d4` | `#82b366` |
| Purple (agents, compute) | `#e1d5e7` | `#9673a6` |
| Blue (tools, integration) | `#dae8fc` | `#6c8ebf` |
| Red / pink (auth, security zone) | `#f8cecc` | `#b85450` |

```
rounded=1;whiteSpace=wrap;html=1;arcSize=6;fillColor=#d5e8d4;strokeColor=#82b366;
```

Title text cell:

```
text;html=1;align=center;verticalAlign=middle;resizable=0;points=[];autosize=1;strokeColor=none;fillColor=none;fontSize=14;fontStyle=1;
```

### Service icons: always 78x78 (sub icons 46x46)

White stroke, the full `points` array, and an empty `value` (the label is a separate text cell directly below):

```
sketch=0;points=[[0,0,0],[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0,0],[0,1,0],[0.25,1,0],[0.5,1,0],[0.75,1,0],[1,1,0],[0,0.25,0],[0,0.5,0],[0,0.75,0],[1,0.25,0],[1,0.5,0],[1,0.75,0]];outlineConnect=0;fontColor=#232F3E;fillColor=COLOR;strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=12;fontStyle=0;aspect=fixed;shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.NAME;
```

Label text cell (at `iconX-6, iconY+78`, width about 90, multiline with `&#10;`, for example `CloudFront&#10;(OAC)`):

```
text;html=1;align=center;verticalAlign=middle;resizable=0;points=[];autosize=1;strokeColor=none;fillColor=none;fontSize=12;
```

### Icon fill colors by domain

| Domain | Color | Examples (`resIcon`) |
|---|---|---|
| Networking and content delivery, analytics | `#8C4FFF` | `route_53`, `cloudfront`, `cloudfront_functions`, `vpc`, `elasticsearch_service` |
| Compute and containers | `#ED7100` | `lambda`, `ecs`, `eks`, `ec2`, `fargate` |
| Application integration, management | `#E7157B` | `api_gateway`, `step_functions`, `sqs`, `sns`, `eventbridge`, `cloudwatch_2`, `cloudformation` |
| Database, developer tools | `#C925D1` | `dynamodb`, `aurora`, `rds`, `cloud_development_kit` |
| Storage | `#7AA116` | `s3`, `elastic_file_system`, `backup` |
| AI / ML / agents | `#01A88D` | `bedrock`, `sagemaker`, `rekognition_2`, `textract` |
| Security, identity, front-end web | `#DD344C` | `identity_and_access_management`, `waf`, `key_management_service`, `secrets_manager`, `certificate_manager`, `cognito`, `amplify` |

### Arrows

Black, sharp (not rounded), orthogonal, explicit `exit*` / `entry*` anchors, no edge color, no edge labels:

```
edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;
```

Flow annotations (`RAG`, `MCP`, `Sync*`) are **separate red text cells** near the arrow:

```
text;html=1;align=center;verticalAlign=middle;resizable=0;points=[];autosize=1;strokeColor=none;fillColor=none;fontColor=#FF0000;fontSize=12;
```

Force clean routes with `<Array as="points"><mxPoint x=".." y=".."/></Array>` (for example a shared corridor down the gap between two groups).

### Actors and non AWS elements

- User: `shape=actor;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;` (40x60).
- Browser: `image;aspect=fixed;html=1;image=img/lib/azure2/general/Browser.svg;` (77.5x62).
- Mobile device: `shape=mxgraph.aws4.mobile_client;` ; on premises or third party server: `shape=mxgraph.aws4.traditional_server;`.

## Layout and anti overlap heuristics

- **Left to right spine**: user, browser, frontend group, API, agent or compute, then branches. Tools branch up-right, data and RAG down-right.
- Grid: icons 78x78, about 110 px column step, about 150 px row step, 30 to 70 px gaps between groups. Route shared edges down the empty gap columns.
- Fan out several edges from one node with different `exitY` values (0.2 / 0.5 / 0.8) so they separate immediately.
- A horizontal edge never crosses a group at the height of its icons: route above the title band or below the icons.
- Datastores live next to their consumer (short arrows), not inside a tools group.
- Security and observability icons form an unconnected legend row along the bottom.
- Long labels: keep each line under about 18 characters (two lines max) so neighbors at a 110 px step never collide.

## Workflow

1. **Gather context**: read the repository, CDK or CloudFormation code, or the user's description. List components, flows and special services. Open `examples/*.drawio` to lock the style.
2. **Plan the layout** on the grid before writing XML: groups, positions, edge routes.
3. **Write the `.drawio`** by hand with the exact style strings. Z-order: group rectangles, icons, labels, edges, red annotations. Keep every cell `parent="1"` with absolute geometry (simplest, avoids nesting bugs). Use readable ids (`apigw`, `apigwLbl`, `e_api_agent`).
4. **Lint**: `python3 scripts/check_drawio.py <file>.drawio`. Fix every ERROR (icon overlaps, label overlaps, broken edges) and review the warnings.
5. **Preview**: `scripts/export.sh preview <file>.drawio` (writes `_preview.png` next to the file).
6. **Look at the PNG and critique it**: icon overlaps, arrow crossings, colliding or cropped labels, blank icons (wrong `resIcon` name), unbalanced spacing, proportions versus the examples.
7. **Iterate** steps 4 to 6 until clean. This is mandatory.
8. **Final export**: delete `_preview.png`, then `scripts/export.sh final <file>.drawio assets/<name>.png` (`EMBED=1` keeps the diagram editable inside the PNG). Add `svg` or `pdf` when asked.
9. **Report**: paths of the `.drawio` and the PNG, a short recap of the architecture and the checks that passed.

## Scripts

| Script | What it does |
|---|---|
| `scripts/check_drawio.py <files>` | parses the XML (also compressed pages), finds icon overlaps, label overlaps (estimated from the text, so hand edited labels count), labels running into icons, broken or unanchored edges, non house style icons and edges, explicit routes crossing icons. Exit 1 on errors |
| `scripts/export.sh preview\|final\|svg\|pdf <file> [out]` | finds the draw.io desktop CLI (macOS, Linux with `xvfb-run`, Windows Git Bash or WSL, or `DRAWIO=`), exports, fails loudly if nothing was written |

## Reference examples (`examples/`)

- `messaging-multi-agent.drawio`: canonical style reference. External zone, AWS zone, Auth Portal and Orchestration groups, 78x78 icons, black sharp arrows, red `Sync*` and `RAG` annotations, multi agent branch, bottom legend.
- `serverless-genai-agent.drawio`: compact AgentCore + RAG reference (user, frontend with CloudFront OAC, API Gateway, AgentCore Runtime, tools through AgentCore Gateway, RAG with S3, S3 Vectors and a Bedrock Knowledge Base, DynamoDB sessions, security legend).

## Troubleshooting

| Symptom | Fix |
|---|---|
| An icon renders as an empty colored square | wrong `resIcon` name: pick one from `references/aws4-icons.md` |
| `draw.io desktop not found` | install draw.io desktop or set `DRAWIO=/path/to/draw.io` |
| Export hangs or fails on a Linux server | install `xvfb` (the script uses `xvfb-run -a`); in containers running as root the script adds `--no-sandbox` |
| Labels overlap only after editing text | the checker estimates the real text width: shorten the label or move it, then lint again |
