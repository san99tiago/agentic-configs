---
name: cdk-infrastructure
description: >-
  Creates, scaffolds and reviews Infrastructure as Code with AWS CDK in Python following one consistent
  convention: an infrastructure/ folder, cdk.json with an app_config block per deployment environment
  (selected with DEPLOYMENT_ENVIRONMENT), {main_resources_name}-{purpose}-{env} resource naming, one stack
  per logical group, global tagging, Poetry with an in-project .venv, CDK assertion tests and mandatory
  security guardrails (no public buckets, no S3 website hosting, no Lambda Function URLs, no open security
  groups). Ships a tested project template (API Gateway + Lambda + DynamoDB). Use when the user wants to
  create, scaffold, extend, refactor or review a CDK Python project, add a stack, Lambda layers or a
  CloudFront frontend, even if they only say "infra", "IaC" or "deploy this to AWS". Do not use for
  TypeScript CDK, Terraform or raw CloudFormation templates.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# CDK Infrastructure (AWS CDK in Python)

One convention for every CDK Python project, so any repository looks familiar: same folders, same configuration pattern, same naming, same guardrails. A working project template ships in `assets/project-template/` (tested with `pytest` and `cdk synth`).

## Quick reference

| Task | Read |
|---|---|
| Scaffold a new project | `assets/project-template/` + `references/project-structure.md` |
| Configure `cdk.json` and environments | `references/cdk-config.md` |
| Create or review a stack | `references/stack-conventions.md` |
| Tagging, Poetry, Makefile, tests, cdk-nag | `references/best-practices.md` |
| Security guardrails (MANDATORY) | `references/security-guardrails.md` |
| Lambda layers with shared dependencies | `references/lambda-layers.md` |
| Frontend (CloudFront + private S3 + optional auth) | `references/frontend-cloudfront.md` |

## Core workflow

1. **Understand the ask**: which AWS resources, how many environments (`dev` by default), the base name (`main_resources_name`), and whether Lambda layers or a frontend are needed. Ask only when the answer changes the architecture.
2. **Scaffold**: copy `assets/project-template/` into the repository root (never overwrite existing files without looking at them), then rename `myapp`, the tags and the README. Remove the sample stack if it does not apply.
3. **Configure `infrastructure/cdk.json`**: one `app_config` block per environment, every value the stacks need lives there (see `references/cdk-config.md`).
4. **Create stacks**: one file per logical group in `infrastructure/cdk/stacks/cdk_<purpose>_stack.py`, class `<Purpose>Stack`, organized `create_*` and `configure_*` methods (see `references/stack-conventions.md`).
5. **Apply the guardrails** in `references/security-guardrails.md` before writing any public facing resource. If a requirement conflicts with a guardrail, stop and ask the user (show the risk clearly) instead of silently opening access.
6. **Add Lambda layers or a frontend** only when needed (`references/lambda-layers.md`, `references/frontend-cloudfront.md`).
7. **Validate**: `make install && make test && make synth`, then `cdk diff` before any deploy. Never deploy without the user asking for it.
8. **Document**: update the project README (Mermaid architecture diagram, usage, `# LICENSE` section) and the `.gitignore`.

## Project structure

```
<repo_root>/
├── Makefile                      # root orchestrator: install, test, synth, diff, deploy
├── .gitignore
├── README.md
├── backend/                      # Lambda source code (one folder per function)
│   └── api/index.py
├── lambda-layers/                # only with shared dependencies (see references/lambda-layers.md)
├── cloudfront/ + frontend/       # only with a frontend (see references/frontend-cloudfront.md)
└── infrastructure/
    ├── cdk.json                  # app command + context (tags, app_config per environment)
    ├── pyproject.toml            # Poetry (package-mode = false)
    ├── poetry.toml               # in-project .venv
    ├── cdk/
    │   ├── app.py                # entry point: selects app_config[DEPLOYMENT_ENVIRONMENT]
    │   ├── helpers/add_tags.py   # global tags
    │   └── stacks/cdk_<purpose>_stack.py
    └── tests/test_<purpose>_stack.py
```

All `cdk` commands run from `infrastructure/` (the Makefile does it). Stacks find repository folders with `Path(__file__).resolve().parents[3]` (the repository root).

## Key principles

- **Language**: Python. **Package manager**: Poetry with an in-project `.venv` (`poetry.toml`).
- **Configuration**: everything comes from `cdk.json` → `context.app_config.<environment>`; `DEPLOYMENT_ENVIRONMENT` selects the block (default `dev`) and `app.py` fails with a clear message if the block does not exist.
- **One stack = one logical group** of related resources; stacks receive `main_resources_name` and `app_config`.
- **Tagging**: applied globally with `add_tags_to_app` (Owner, Source, Usage, Environment, MainResourcesName, ManagedBy).
- **Removal policy**: `RETAIN` in `prod`, `DESTROY` elsewhere.
- **CDK context file**: `cdk.context.json` is intentionally ignored by git.

## Resource naming convention (MANDATORY)

```
{main_resources_name}-{resource_purpose}-{deployment_environment}
```

Given `main_resources_name=myapp` and `deployment_environment=dev`: DynamoDB `myapp-items-dev`, Lambda `myapp-api-dev`, API Gateway `myapp-api-dev`, SQS `myapp-notifications-dev`. Stack IDs follow the same pattern (`myapp-backend-dev`).

```python
table_name=f"{self.main_resources_name}-{self.app_config['dynamodb_table_name']}-{self.deployment_environment}"
```

Globally unique names (S3 buckets) add the account: `f"{self.main_resources_name}-uploads-{self.deployment_environment}-{self.account}"`.

## Stack class convention

```python
class BackendStack(Stack):
    """Class to create the backend resources, which includes <resources>."""

    def __init__(self, scope, construct_id, main_resources_name, app_config, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        self.main_resources_name = main_resources_name
        self.app_config = app_config
        self.deployment_environment = self.app_config["deployment_environment"]

        self.create_dynamodb_table()
        self.create_lambda_function()
        self.configure_permissions()

    def create_dynamodb_table(self):
        """Method to create the DynamoDB table for <purpose>."""
```

## Security guardrails (summary, details in `references/security-guardrails.md`)

1. Never create public S3 buckets (`BlockPublicAccess.BLOCK_ALL`, encryption, SSL enforced).
2. Never use S3 static website hosting: serve frontends with CloudFront + private S3 (Origin Access Control).
3. Never create Lambda Function URLs: every API is Amazon API Gateway + AWS Lambda.
4. Never open security groups to `0.0.0.0/0` for APIs or databases: start with a known CIDR or security group reference. If public access is truly required, show a clear warning and get explicit human confirmation first.
5. Least privilege IAM (`grant_*` helpers), encryption at rest and in transit, secrets in AWS Secrets Manager, log retention set.

## Gotchas

| Symptom | Fix |
|---|---|
| `Cloud assembly schema version mismatch ... You need at least CLI version X` | the CDK CLI is older than `aws-cdk-lib`: `npm install -g aws-cdk@latest` (or `npx aws-cdk@latest synth`) |
| jsii prints a big "untested node version" banner | use an LTS Node.js release, or set `JSII_SILENCE_WARNING_UNTESTED_NODE_VERSION=1` |
| `KeyError` on `app_config` | the environment block is missing in `cdk.json`; the template's `app.py` reports the available ones |
| Asset path not found during synth | build paths from `Path(__file__).resolve().parents[3]` (repository root), not from the current directory |
| CloudFront certificate errors | ACM certificates for CloudFront must live in `us-east-1` |

## Output

The CDK code lives in `infrastructure/` at the repository root; application code lives next to it (`backend/`, `frontend/`, `lambda-layers/`). Report what was created, the `cdk synth` result and the commands to deploy.
