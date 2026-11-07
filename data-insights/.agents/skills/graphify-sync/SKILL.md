---
name: graphify-sync
description: Use to extract code AST, compute community clusters, and rebuild the D3 interactive knowledge graph tree for the data-insights project.
---

# Graphify Knowledge Graph Sync Skill

Use this workflow to keep the project's dependency graph synchronized.

## Execution Steps

1. **Extract AST Knowledge Graph**:
   Run from the `data-insights/` project root:
   ```powershell
   uvx --from graphifyy graphify extract . --code-only
   ```
   This generates `graphify-out/graph.json` containing all file nodes, function symbols, classes, and edge linkages.

2. **Rebuild Collapsible D3 Tree Visualization**:
   ```powershell
   uvx --from graphifyy graphify tree --graph graphify-out/graph.json --output graphify-out/GRAPH_TREE.html
   ```
   This generates the interactive D3 visualization at `graphify-out/GRAPH_TREE.html`.

3. **Check Graph Integrity**:
   Verify the graph node and edge counts and confirm that `graphify-out/GRAPH_TREE.html` exists and is non-empty.
