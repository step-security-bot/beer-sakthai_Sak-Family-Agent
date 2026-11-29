---
title: "LLM Knowledge Base Architecture"
category: "concepts"
tags: ["knowledge-base", "architecture", "karpathy", "rag"]
date: "2026-11-28"
---

# 📚 LLM Knowledge Base Architecture

An autonomous, agentic knowledge repository implementing the 3-layer Karpathy LLM Wiki pattern:

- **Layer 1 (Raw Sources):** Immutable ingestion of articles, papers, transcripts, and logs under `docs/knowledge-base/raw/`.
- **Layer 2 (Compiled Graph):** Discrete entity and concept pages under `docs/knowledge-base/entities/` and `docs/knowledge-base/concepts/` interconnected via canonical `[[Display Text|Target-Page]]` wikilinks.
- **Layer 3 (Catalog & Operations):** Centralized schema (`SCHEMA.md`), master catalog (`index.md`), and write log (`log.md`).

## Related Resources
- [[Knowledge Base Schema|SCHEMA]]
- [[Master Knowledge Index|index]]
- [[Knowledge Base Log|log]]
- [[House of Sak Personas|house-of-sak-personas]]
