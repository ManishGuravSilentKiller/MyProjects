---
description: Automatically Synchronize Codebase AST and Dependency Graph with Graphify
always_on: true
---

# Graphify Knowledge Graph Sync Rule

Whenever any code file (`.py`, `.ts`, `.tsx`, `.sql`) or specification is created or modified in `data-insights`:
1. **Extract AST Knowledge Graph**:
   Run from project root:
   ```powershell
   uvx --from graphifyy graphify extract . --code-only
   ```
2. **Rebuild D3 Visual Tree**:
   ```powershell
   uvx --from graphifyy graphify tree --graph graphify-out/graph.json --output graphify-out/GRAPH_TREE.html
   ```
3. Verify that `graphify-out/graph.json` contains nodes and edges representing the new modules and relationships.
4. Provide a clickable link to `graphify-out/GRAPH_TREE.html` in the completion report.
