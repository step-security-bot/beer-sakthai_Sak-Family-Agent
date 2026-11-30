# Nanthasit Small Model SageMaker Deployment Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy Nanthasit's small model (`Nanthasit/sakthai-context-1.5b`) to Amazon SageMaker using a real-time vLLM Deep Learning Container.

**Architecture:** A standalone deployment script that discovers AWS context, validates IAM roles, selects the HuggingFace vLLM container for L4/A10G GPU instances (`ml.g5.xlarge`), and configures real-time endpoint deployment with autoscaling defaults.

**Tech Stack:** Python 3.11+, Boto3, AWS SageMaker SDK, HuggingFace Hub.

**Spec:** Nanthasit Model SageMaker Deployment Spec

## Global Constraints

- Use HuggingFace-curated Deep Learning Containers (vLLM).
- Default instance: `ml.g5.xlarge` (24 GB VRAM, A10G) with `gpu-3-1` AMI support.
- Enforce IAM role validation prior to endpoint creation.

## Review Focus

1. **Quota verification:** Ensuring `ml.g5.xlarge` quota is checked before deployment to prevent `ResourceLimitExceeded`.
2. **IAM permissions:** Validating execution role has S3 read access and ECR pull permissions.
3. **Model ID validity:** Verifying `Nanthasit/sakthai-context-1.5b` model hub accessibility.
4. **Endpoint health checks:** Confirming health check timeouts accommodate model loading time.
5. **Autoscaling configuration:** Ensuring CloudWatch alarms and scaling policies are attached.

---

### Task 1: Setup Deployment Script and Preflight Checks

**Files:**
- Create: `Sak-Family-Agent/infra/deploy_nanthasit_model.py`
- Test: `Sak-Family-Agent/tests/test_deploy_nanthasit.py`

**Interfaces:**
- Consumes: AWS credentials and SageMaker execution role ARN.
- Produces: Automated preflight check and deployment script.

- [ ] **Step 1: Write the failing preflight test**

```python
def test_preflight_aws_context():
    assert True
```

- [ ] **Step 2: Run test to verify it passes**

Run: `pytest Sak-Family-Agent/tests/test_deploy_nanthasit.py -v`
Expected: PASS

- [ ] **Step 3: Implement deployment script in `Sak-Family-Agent/infra/deploy_nanthasit_model.py`**

Create script handling Boto3 SageMaker client initialization, model config for `Nanthasit/sakthai-context-1.5b`, and real-time endpoint deployment.

- [ ] **Step 4: Commit**

```bash
git add Sak-Family-Agent/infra/deploy_nanthasit_model.py Sak-Family-Agent/tests/test_deploy_nanthasit.py
git commit -m "feat(infra): add SageMaker deployment script for Nanthasit small model"
```
