# 📚 Karpathy LLM Knowledge Base Schema

> **Pattern Authority:** Based on the Karpathy LLM Wiki Architecture and `personas/sakthai/skills/SakThai-llm-wiki/`.

---

## 1. Architectural Layers

The Knowledge Base is organized into three distinct, deterministic layers:

```mermaid
graph TD
    subgraph Layer 1: Intake & Provenance
        Raw[📥 raw/ - Immutable Sources]
        Log[📜 log.md - Chronological Operations]
    end

    subgraph Layer 2: Synthesized Graph
        Entities[👤 entities/ - Concrete Nodes]
        Concepts[💡 concepts/ - Abstract Syntheses]
    end

    subgraph Layer 3: Catalog & Discovery
        Index[🗂️ index.md - Master Catalog]
        Queries[🔍 queries/ - Cached Multi-Agent Queries]
    end

    Raw -->|Ingest & Distill| Entities
    Raw -->|Synthesize & Abstract| Concepts
    Entities <-->|Cross-Reference| Concepts
    Entities & Concepts --- Index
    Raw --- Log
```

### Layer 1: Raw Sources (`raw/`)
- **Immutability:** Source documents (transcripts, arXiv summaries, whitepapers, developer notes) are ingested verbatim.
- **Organization:** Subdirectories by media type: `raw/articles/`, `raw/papers/`, `raw/transcripts/`, `raw/notes/`.
- **Frontmatter Standard:**
  ```yaml
  ---
  title: "Document Title"
  category: "papers"
  tags: ["machine-learning", "agentic-ai", "rag"]
  date: "2026-11-28"
  source: "https://arxiv.org/abs/..."
  author: "Author Name"
  ---
  ```

### Layer 2: Compiled Graph (`entities/` & `concepts/`)
- **Entities (`entities/`):** Discrete real-world or system entities (personas, maintainers, core tools, database models, infrastructure endpoints).
- **Concepts (`concepts/`):** High-level architectural paradigms, design patterns, operational cycles (e.g. `soul-cycle`, `three-tier-escalation`, `sqlite-compaction`).
- **Interconnection:** Nodes are strictly linked using canonical Gollum-compatible wikilinks `[[Display Text|Target-Page]]`.

### Layer 3: Catalog & Discovery (`index.md`, `queries/`, `log.md`)
- **Master Catalog (`index.md`):** Complete register of all active entities, concepts, and indexed raw sources.
- **Cached Queries (`queries/`):** Markdown query logs caching multi-agent synthesis findings for instant retrieval.
- **Write Log (`log.md`):** Append-only audit trail logging timestamps, agents, sources ingested, and entities created.

---

## 2. CLI Tooling Integration

The Knowledge Base is natively manipulated via the `sak thai wiki` / `sak wiki` command group:

```bash
# Ingest an external paper or note
uv run sakthai wiki ingest paper.md --title "Attention Is All You Need" --category papers --tag transformer

# Search knowledge base and documentation
uv run sakthai wiki query "transformer"

# Check knowledge base link and syntax integrity
uv run sakthai wiki lint

# View knowledge base entity counts and stats
uv run sakthai wiki status
```

---

## 3. Link & Formatting Invariants

1. **Canonical Wikilinks:** All internal graph connections use `[[Display Text|Target-Page]]`.
2. **Deterministic Slugs:** Target page names must be lowercase kebab-case (e.g. `soul-cycle`, `beer-maintainer`).
3. **Parity Enforcement:** All schema definitions and CLI interfaces must maintain 100% parity across all 6 family personas.
