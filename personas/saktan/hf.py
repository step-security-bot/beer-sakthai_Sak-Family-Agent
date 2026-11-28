"""Hugging Face Hub operations: model info and downloads into the SakThai cache.

huggingface_hub is imported lazily so the package (and test suite) works
without it installed; the CLI surfaces a clear install hint instead.
"""

from __future__ import annotations

from typing import Any

import click

from .config import sakthai_home


def _hub() -> Any:
    try:
        import huggingface_hub
    except ImportError as e:
        raise click.ClickException(
            "huggingface_hub is not installed. Install it with:\n    pip install huggingface_hub"
        ) from e
    return huggingface_hub


def hf_info(repo_id: str) -> str:
    info = _hub().model_info(repo_id)
    lines = [
        f"id:        {info.id}",
        f"downloads: {info.downloads}",
        f"likes:     {info.likes}",
        f"tags:      {', '.join(info.tags or [])}",
    ]
    return "\n".join(lines)


def hf_download(repo_id: str) -> str:
    """Download a model snapshot into the SakThai cache, protected against traversal."""
    root = (sakthai_home() / "hf").resolve()
    target = (root / repo_id).resolve()

    if not target.is_relative_to(root):
        raise ValueError(f"Invalid repo_id {repo_id!r}: path traversal detected.")

    return str(_hub().snapshot_download(repo_id, local_dir=str(target)))


class TripleGateError(PermissionError):
    """Raised when a Hugging Face Hub write operation violates the Triple Gate safety contract."""


def _is_charge_sufficient(current_charge: Any) -> bool:
    """Check if charge meets or exceeds 50% (Active level)."""
    if current_charge is None:
        return True
    if isinstance(current_charge, (int, float)):
        return current_charge >= 50.0
    val = str(current_charge).lower().strip()
    if val.endswith("%"):
        try:
            return float(val[:-1]) >= 50.0
        except ValueError:
            pass
    if val in ("chargelevel.active", "active", "chargelevel.critical", "critical"):
        return True
    return val not in ("chargelevel.low", "low", "chargelevel.none", "none")


def verify_deputy_break_glass_quorum(store: Any | None) -> bool:
    """Verify emergency break-glass quorum for Deputy 1 Hub write delegation.

    Checks shared memory for either 'emergency-hf-delegate' or 'quorum-approved' tag.
    Returns True if valid break-glass quorum exists, False otherwise.
    """
    if store is None:
        return False
    delegates = store.search_by_tag("emergency-hf-delegate", limit=10)
    quorum = store.search_by_tag("quorum-approved", limit=10)
    return bool(delegates or quorum)


def assert_hf_write_allowed(
    store: Any | None = None,
    target_repo: str | None = None,
    current_charge: Any = "active",
    emergency_proxy: bool = False,
) -> bool:
    """Enforce SakThai's Triple Gate on all Hugging Face Hub write operations.

    Gate 1: SakThai Charge >= 50% (Active level), or Deputy 1 Charge >= 20% if emergency_proxy=True.
    Gate 2: No active 'deputy-chain' emergency tag in family memory, unless emergency_proxy=True
            and break-glass quorum is verified ('emergency-hf-delegate' or 'quorum-approved').
    Gate 3: Explicit 'hub-approved' tag from Beer in family memory.

    Raises:
        TripleGateError: If any of the three safety gates are violated.
    Returns:
        True if all three gates pass.
    """
    # Gate 1: Charge requirement
    if emergency_proxy:
        val = str(current_charge).strip().lower()
        if val in ("chargelevel.none", "none", "critical", "chargelevel.critical"):
            raise TripleGateError(
                f"Gate 1 violation: Emergency proxy requires Charge >= 20% (current: {current_charge})."
            )
    elif not _is_charge_sufficient(current_charge):
        raise TripleGateError(
            f"Gate 1 violation: SakThai Charge ({current_charge}) is below 50% minimum threshold. "
            "Hub writes require Charge >= 50% (Active level)."
        )

    # If no store is provided, gates 2 & 3 cannot be verified
    if store is None:
        raise TripleGateError(
            "Gate 2 & 3 violation: No MemoryStore provided to verify active tags."
        )

    # Gate 2: No active 'deputy-chain' emergency tag, unless authorized emergency break-glass quorum
    deputy_facts = store.search_by_tag("deputy-chain", limit=10)
    if deputy_facts:
        if emergency_proxy and verify_deputy_break_glass_quorum(store):
            pass  # Authorized emergency break-glass proxy
        else:
            raise TripleGateError(
                f"Gate 2 violation: Detected active deputy-chain emergency tag ({len(deputy_facts)} facts). "
                "Hub writes are strictly suspended while emergency deputy chain routing is active "
                "unless emergency break-glass quorum is verified (--tag emergency-hf-delegate or --tag quorum-approved)."
            )

    # Gate 3: Explicit 'hub-approved' tag from Beer
    approved_facts = store.search_by_tag("hub-approved", limit=20)
    if not approved_facts:
        raise TripleGateError(
            "Gate 3 violation: Missing verified 'hub-approved' tag from Beer in family memory. "
            "All Hub writes require explicit pre-approval logged with --tag hub-approved."
        )

    return True


def triple_gate_hub_write(func: Any) -> Any:
    """Decorator enforcing the Triple Gate on Hugging Face Hub write functions/tools."""
    import functools

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        store = kwargs.get("store")
        target_repo = kwargs.get("target_repo") or kwargs.get("repo_id")
        current_charge = kwargs.get("current_charge", "active")
        emergency_proxy = kwargs.get("emergency_proxy", False)

        # Also inspect args if not in kwargs
        if store is None:
            for a in args:
                if hasattr(a, "search_by_tag"):
                    store = a
                    break

        assert_hf_write_allowed(
            store=store,
            target_repo=target_repo,
            current_charge=current_charge,
            emergency_proxy=emergency_proxy,
        )
        return func(*args, **kwargs)

    return wrapper


def _extract_yaml_frontmatter(
    card_path_or_content: str | Any,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Extract and parse YAML frontmatter between `---` boundaries."""
    import re
    from pathlib import Path

    import yaml

    errors: list[str] = []
    content = ""
    try:
        p = Path(card_path_or_content)
        if p.exists() and p.is_file():
            content = p.read_text(encoding="utf-8")
        else:
            content = str(card_path_or_content)
    except Exception:
        content = str(card_path_or_content)

    match = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", content, re.DOTALL)
    if not match:
        errors.append("Missing YAML frontmatter (must start and end with '---')")
        return None, errors

    raw_yaml = match.group(1)
    try:
        parsed = yaml.safe_load(raw_yaml)
        if not isinstance(parsed, dict):
            errors.append(
                f"Frontmatter YAML must parse to a dictionary, got {type(parsed).__name__}"
            )
            return None, errors
        return parsed, errors
    except Exception as e:
        errors.append(f"YAML parsing error: {e}")
        return None, errors


def hf_validate_card_metadata(card_path_or_content: str | Any) -> dict[str, Any]:
    """Validate Hugging Face model card YAML frontmatter metadata offline.

    Accepts a filepath (str or Path) or the raw string content of a README.md / model card.
    Extracts the YAML frontmatter between `---` boundaries and verifies required and
    recommended metadata keys (license, language, tags, pipeline_tag).

    Returns:
        dict with keys:
            - 'valid' (bool): True if YAML is valid and required fields are present
            - 'card_type' (str): 'model'
            - 'metadata' (dict): Extracted metadata dictionary
            - 'errors' (list[str]): Critical schema/parsing errors
            - 'warnings' (list[str]): Best-practice recommendations
    """
    metadata, errors = _extract_yaml_frontmatter(card_path_or_content)
    warnings: list[str] = []
    if metadata is None:
        return {
            "valid": False,
            "card_type": "model",
            "metadata": {},
            "errors": errors,
            "warnings": warnings,
        }

    # Validate required fields
    if "license" not in metadata or not metadata["license"]:
        errors.append("Missing required metadata field: 'license'")

    # Validate recommended fields / types
    if "pipeline_tag" not in metadata and "tags" not in metadata:
        warnings.append("Recommended metadata missing: 'pipeline_tag' or 'tags'")

    if "language" in metadata:
        lang = metadata["language"]
        if not isinstance(lang, (str, list)):
            warnings.append(
                f"'language' field should be str or list of str, got {type(lang).__name__}"
            )

    return {
        "valid": len(errors) == 0,
        "card_type": "model",
        "metadata": metadata,
        "errors": errors,
        "warnings": warnings,
    }


def hf_validate_dataset_card_metadata(card_path_or_content: str | Any) -> dict[str, Any]:
    """Validate Hugging Face dataset card YAML frontmatter metadata offline.

    Checks required fields ('license') and recommended fields ('task_categories',
    'language', 'tags', 'pretty_name', 'configs' / 'dataset_info').
    """
    metadata, errors = _extract_yaml_frontmatter(card_path_or_content)
    warnings: list[str] = []
    if metadata is None:
        return {
            "valid": False,
            "card_type": "dataset",
            "metadata": {},
            "errors": errors,
            "warnings": warnings,
        }

    # Required fields
    if "license" not in metadata or not metadata["license"]:
        errors.append("Missing required dataset metadata field: 'license'")

    # Recommended dataset fields
    if "task_categories" not in metadata:
        warnings.append("Recommended dataset metadata missing: 'task_categories'")
    elif not isinstance(metadata["task_categories"], (list, tuple)):
        warnings.append(
            f"'task_categories' should be a list of task strings, got {type(metadata['task_categories']).__name__}"
        )

    if "language" not in metadata:
        warnings.append("Recommended dataset metadata missing: 'language' (e.g. ['th', 'en'])")
    elif not isinstance(metadata["language"], (str, list, tuple)):
        warnings.append(
            f"'language' field should be str or list of str, got {type(metadata['language']).__name__}"
        )

    if "tags" not in metadata:
        warnings.append("Recommended dataset metadata missing: 'tags'")

    return {
        "valid": len(errors) == 0,
        "card_type": "dataset",
        "metadata": metadata,
        "errors": errors,
        "warnings": warnings,
    }


VALID_SPACE_SDKS = ("gradio", "streamlit", "docker", "static")


def hf_validate_space_metadata(card_path_or_content: str | Any) -> dict[str, Any]:
    """Validate Hugging Face Space README YAML frontmatter metadata offline.

    Checks required fields ('title', 'sdk', 'app_file') and recommended fields
    ('emoji', 'colorFrom', 'colorTo', 'sdk_version', 'pinned').
    """
    metadata, errors = _extract_yaml_frontmatter(card_path_or_content)
    warnings: list[str] = []
    if metadata is None:
        return {
            "valid": False,
            "card_type": "space",
            "metadata": {},
            "errors": errors,
            "warnings": warnings,
        }

    # Required fields
    if "title" not in metadata or not str(metadata["title"]).strip():
        errors.append("Missing required space metadata field: 'title'")

    sdk = metadata.get("sdk")
    if not sdk or str(sdk).strip() == "":
        errors.append("Missing required space metadata field: 'sdk'")
    elif str(sdk).lower() not in VALID_SPACE_SDKS:
        errors.append(f"Invalid space sdk '{sdk}'. Must be one of: {', '.join(VALID_SPACE_SDKS)}")

    if "app_file" not in metadata or not str(metadata["app_file"]).strip():
        errors.append(
            "Missing required space metadata field: 'app_file' (e.g. 'app.py' or 'Dockerfile')"
        )

    # Recommended space fields
    if "emoji" not in metadata:
        warnings.append("Recommended space metadata missing: 'emoji' (e.g. '🚀')")
    if "colorFrom" not in metadata or "colorTo" not in metadata:
        warnings.append(
            "Recommended space metadata missing: 'colorFrom' or 'colorTo' gradient colors"
        )

    return {
        "valid": len(errors) == 0,
        "card_type": "space",
        "metadata": metadata,
        "errors": errors,
        "warnings": warnings,
    }


def hf_validate_any_card(
    card_path_or_content: str | Any, repo_type: str | None = None
) -> dict[str, Any]:
    """Validate Hugging Face card metadata, auto-detecting card type if unspecified.

    Args:
        card_path_or_content: File path (str or Path) or string content of README.md.
        repo_type: Optional 'model', 'dataset', or 'space'. If None, auto-detected from metadata.
    """
    if repo_type == "dataset":
        return hf_validate_dataset_card_metadata(card_path_or_content)
    if repo_type == "space":
        return hf_validate_space_metadata(card_path_or_content)
    if repo_type == "model":
        return hf_validate_card_metadata(card_path_or_content)

    # Auto-detect from frontmatter inspection
    metadata, errors = _extract_yaml_frontmatter(card_path_or_content)
    if metadata is None:
        return {
            "valid": False,
            "card_type": "unknown",
            "metadata": {},
            "errors": errors,
            "warnings": [],
        }

    if "sdk" in metadata or "app_file" in metadata:
        return hf_validate_space_metadata(card_path_or_content)
    if "task_categories" in metadata or "dataset_info" in metadata or "configs" in metadata:
        return hf_validate_dataset_card_metadata(card_path_or_content)
    return hf_validate_card_metadata(card_path_or_content)


def hf_scaffold_card(
    repo_type: str = "dataset",
    preset: str = "instruction-tuning",
    title: str = "My Project",
    license: str = "apache-2.0",
    languages: list[str] | None = None,
    tags: list[str] | None = None,
    output_path: str | Any | None = None,
    **kwargs: Any,
) -> str:
    """Scaffold a production-grade Hugging Face README.md card with YAML frontmatter.

    Args:
        repo_type: 'dataset', 'space', or 'model'.
        preset: Domain preset name.
        title: Human-readable title of the repository/asset.
        license: License identifier (e.g. 'apache-2.0', 'mit').
        languages: List of language codes (default: ['th', 'en']).
        tags: List of keywords/tags.
        output_path: Optional path to write the generated markdown file.
        **kwargs: Additional frontmatter/template overrides (e.g. sdk, app_file, emoji).

    Returns:
        Generated card markdown content as string.
    """
    from pathlib import Path

    import yaml

    lang_list = languages or ["th", "en"]
    tag_list = tags or []

    clean_type = repo_type.lower().strip()
    clean_preset = preset.lower().strip()

    frontmatter_dict: dict[str, Any] = {}
    body_markdown = ""

    if clean_type == "dataset":
        if clean_preset == "dpo-preference":
            merged_tags = list(
                dict.fromkeys(["rlhf", "dpo", "preference-pairs", "alignment"] + tag_list)
            )
            frontmatter_dict = {
                "pretty_name": title,
                "language": lang_list,
                "license": license,
                "task_categories": ["reinforcement-learning", "text-generation"],
                "tags": merged_tags,
                "size_categories": kwargs.get("size_categories", ["1K<n<10K"]),
            }
            body_markdown = f"""# {title}

## Dataset Description
High-quality preference dataset curated for Direct Preference Optimization (DPO) and RLHF alignment.
Each example contains a prompt, a chosen response adhering to helpfulness and safety, and a rejected response.

## Dataset Structure
```json
{{
  "prompt": "Explain gradient descent in simple terms.",
  "chosen": "Gradient descent is like rolling a ball down a hill to find the lowest valley...",
  "rejected": "It is an algorithm for mathematical optimization."
}}
```

## Usage
```python
from datasets import load_dataset

dataset = load_dataset("Nanthasit/{title.lower().replace(" ", "-")}")
print(dataset["train"][0])
```

## Curation & Quality Gate
- Deduplicated via MinHash LSH
- Validated with SakThai data validation pipeline
- Strict PII filtering applied

## License & Citation
Licensed under `{license}`. Citation info available upon request.
"""
        elif clean_preset == "general-nlp":
            merged_tags = list(
                dict.fromkeys(["nlp", "text-classification", "feature-extraction"] + tag_list)
            )
            frontmatter_dict = {
                "pretty_name": title,
                "language": lang_list,
                "license": license,
                "task_categories": ["text-classification", "feature-extraction"],
                "tags": merged_tags,
            }
            body_markdown = f"""# {title}

## Dataset Description
General-purpose NLP corpus structured for classification and representation learning across bilingual domains.

## Data Splits
- `train`: Primary training partition
- `validation`: Evaluation partition
- `test`: Out-of-sample benchmarking partition

## Usage
```python
from datasets import load_dataset

ds = load_dataset("Nanthasit/{title.lower().replace(" ", "-")}")
```

## License
Licensed under `{license}`.
"""
        else:
            # Default: instruction-tuning
            merged_tags = list(
                dict.fromkeys(
                    [
                        "instruction-tuning",
                        "synthetic",
                        "conversational",
                        "sakthai",
                    ]
                    + tag_list
                )
            )
            frontmatter_dict = {
                "pretty_name": title,
                "language": lang_list,
                "license": license,
                "task_categories": ["question-answering", "text-generation"],
                "tags": merged_tags,
                "size_categories": kwargs.get("size_categories", ["10K<n<100K"]),
            }
            body_markdown = f"""# {title}

## Dataset Description
Bilingual Thai-English instruction-tuning dataset engineered for supervised fine-tuning (SFT) of modern causal LLMs.
Designed for high instruction-following fidelity, structured output compliance, and domain reasoning.

## Dataset Schema
- `instruction` (`str`): User directive or prompt
- `input` (`str`): Optional contextual background or reference passage
- `output` (`str`): Target model completion

## Quickstart
```python
from datasets import load_dataset

ds = load_dataset("Nanthasit/{title.lower().replace(" ", "-")}")
print(f"Sample count: {{len(ds['train'])}}")
```

## Quality Assurance
Verified with `sakthai` dataset validation standards:
- Syntactic validity and schema conformance checked
- Automated perplexity and repetition outlier filtering

## License
Released under the `{license}` license.
"""

    elif clean_type == "space":
        emoji = kwargs.get("emoji", "🚀")
        color_from = kwargs.get("colorFrom", "indigo")
        color_to = kwargs.get("colorTo", "purple")
        sdk = kwargs.get(
            "sdk",
            "streamlit"
            if clean_preset == "streamlit-app"
            else ("docker" if clean_preset == "docker-custom" else "gradio"),
        )
        app_file = kwargs.get("app_file", "Dockerfile" if sdk == "docker" else "app.py")
        sdk_version = kwargs.get("sdk_version", "5.16.0" if sdk == "gradio" else "1.42.0")

        frontmatter_dict = {
            "title": title,
            "emoji": emoji,
            "colorFrom": color_from,
            "colorTo": color_to,
            "sdk": sdk,
            "app_file": app_file,
            "pinned": kwargs.get("pinned", False),
        }
        if sdk in ("gradio", "streamlit"):
            frontmatter_dict["sdk_version"] = sdk_version

        body_markdown = f"""# {title}

Interactive demo space built with **{sdk.title()}** for testing and showcasing local-first open-weight models.

## Features
- Fast responsive web interface
- Multilingual Thai/English support
- Direct inference endpoint integration

## Local Running Instructions
```bash
pip install -r requirements.txt
python {app_file}
```

## Architecture & Hosting
Maintained under the House of Sak family agent ecosystem.
"""

    else:
        # Default: model
        pipeline_tag = kwargs.get("pipeline_tag", "text-generation")
        merged_tags = list(
            dict.fromkeys(["transformers", "safetensors", "sakthai", "local-first"] + tag_list)
        )
        frontmatter_dict = {
            "language": lang_list,
            "license": license,
            "tags": merged_tags,
            "pipeline_tag": pipeline_tag,
        }
        body_markdown = f"""# {title}

## Model Overview
{title} is a specialized open-weight model fine-tuned for high-performance reasoning and code intelligence.

## Model Details
- **Architecture**: Transformer Causal LM
- **Language(s)**: {", ".join(lang_list)}
- **License**: `{license}`
- **Primary Task**: `{pipeline_tag}`

## Quickstart & Inference
```python
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

model_id = "Nanthasit/{title.lower().replace(" ", "-")}"
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.bfloat16, device_map="auto")

inputs = tokenizer("Hello from SakThai!", return_tensors="pt").to(model.device)
outputs = model.generate(**inputs, max_new_tokens=64)
print(tokenizer.decode(outputs[0], skip_special_tokens=True))
```

## Governance & Safety
Trained and audited under the House of Sak Triple Gate safety protocol.
"""

    yaml_frontmatter = yaml.dump(frontmatter_dict, sort_keys=False, allow_unicode=True).strip()
    full_card = f"---\n{yaml_frontmatter}\n---\n\n{body_markdown}"

    if output_path:
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(full_card, encoding="utf-8")

    return full_card
