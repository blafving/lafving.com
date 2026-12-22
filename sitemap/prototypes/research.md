---
name: Research Vault
kind: research-vault
status: running
description: "A unified research database: articles kept as markdown notes, processed with AI agents, and published as a graph you can explore in the browser."
stack:
  - "Markdown source-of-truth"
  - "Claude + agent processing"
  - "Sigma.js graph explorer"
  - "Firebase Hosting + Cloud Run"
live_link: https://lafving-graph.web.app
learnings: "Local markdown + agents proves the loop; the bottleneck is sync, search, and mobile access — solvable with cheap cloud primitives."
connected_to:
  - type: idea
    slug: bedrock-for-pms
  - type: product
    slug: lecture-recall
---

# Research Vault

A homegrown research system. Articles I find on the web get stored as markdown representations, then combined with AI-driven processing — summarization, tagging, cross-reference, semantic search.

It now runs as a web app: the notes are published as an interactive graph that anyone can open and explore at [lafving-graph.web.app](https://lafving-graph.web.app). Claude and other agents still do the processing. This site (lafving.com) is the same content model in miniature — products, projects, ideas, prototypes, stories — applied to my own work first.
