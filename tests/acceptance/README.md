# Phase 5 Acceptance Tests (TEST A-H)

This directory contains acceptance tests for the NEURON Phase 5 Autonomous Execution Environment.

## Test Overview

| Test | Description | Tools Tested |
|------|-------------|--------------|
| **TEST A** | Minimal CI Pipeline - Greenfield Python Package | RepoSearch, ASTSymbols, BuildCheck, TestRunner |
| **TEST B** | Security Scan & RBAC - Existing Repository | SecurityScan, RBACVerification |
| **TEST C** | Game Dev Asset Pipeline - Unity/Godot Project | AssetOptimizer, SceneValidator |
| **TEST D** | Cloud/DevOps Deployment - Kubernetes | DockerBuilder, K8sDeploy, TerraformPlan |
| **TEST E** | AI/Data Pipeline - Embeddings & Vector Search | EmbeddingGenerator, VectorSearch |
| **TEST F** | Multi-Agent Collaboration - Team Orchestration | TeamOrchestrator (Engineering, QA, DevOps teams) |
| **TEST G** | Unified Project Builder - 10-Phase Pipeline | UnifiedProjectBuilder (discovery → monitoring) |
| **TEST H** | End-to-End Autonomous Objective - Full Lifecycle | CompanyOrchestrator (dispatch → completion) |

## Running Tests

### Prerequisites

```bash
# From NEURON root
cd /Users/tukaramgore/Projects/NEURON
source .venv/bin/activate
```

### Run All Tests

```bash
cd tests/acceptance
python run_all.py
```

### Run Individual Test

```bash
cd tests/acceptance
python test_a_minimal_ci.py
python test_b_security_rbac.py
# ... etc
```

## Test Environment

Tests require:
- NEURON backend database initialized (migrations applied)
- Backend dependencies installed (in `.venv`)
- Write access to temporary directories
- Network access for Docker/K8s tools (TEST D)

## Expected Results

- **TEST A**: Should pass - creates temp project, runs full CI
- **TEST B**: Should pass - scans NEURON repo, checks RBAC
- **TEST C**: Should pass - mock Godot project asset pipeline
- **TEST D**: May need Docker daemon - runs in dry-run mode
- **TEST E**: Should pass - local embedding model (all-MiniLM-L6-v2)
- **TEST F**: Requires database - creates teams, executes cross-team objective
- **TEST G**: Requires database - runs full project builder pipeline
- **TEST H**: Requires database - end-to-end autonomous execution

## Notes

- Tests are designed to run independently
- TEST F, G, H require the NEURON database to be running
- TEST D runs in dry-run mode to avoid actual deployments
- All tests use temporary directories that are cleaned up automatically
- Timeout per test: 5 minutes

## Troubleshooting

### Database Connection Errors
Ensure the database is accessible:
```bash
# Check database
sqlite3 /Users/tukaramgore/Library/Application\ Support/com.tukaramgore.neuron/neuron.db ".tables"
```

### Missing Dependencies
```bash
pip install -r backend/requirements.txt
```

### Docker Not Available (TEST D)
TEST D runs in dry-run mode. For full testing, ensure Docker daemon is running.

## Integration with CI/CD

These tests can be integrated into GitHub Actions or similar:

```yaml
- name: Run Acceptance Tests
  run: |
    cd tests/acceptance
    python run_all.py
```