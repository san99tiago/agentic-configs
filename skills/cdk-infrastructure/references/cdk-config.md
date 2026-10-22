# CDK Configuration (cdk.json)

## Overview

`infrastructure/cdk.json` is the central configuration of every CDK project. It defines the command that runs the app and all context values used by the stacks. Stacks never hardcode values that belong to an environment.

## Structure

`app_config` uses environment names (`dev`, `staging`, `prod`...) as keys. Every block has the same keys with environment specific values. Start with at least `dev`.

```json
{
  "app": "poetry run python cdk/app.py",
  "context": {
    "tags": {
      "Owner": "<owner>",
      "Source": "<repository-url>",
      "Usage": "<short-project-description>"
    },
    "app_config": {
      "dev": {
        "main_resources_name": "<app-name>",
        "deployment_environment": "dev",
        "log_level": "DEBUG",
        "<custom_key>": "<value>"
      },
      "prod": {
        "main_resources_name": "<app-name>",
        "deployment_environment": "prod",
        "log_level": "INFO",
        "<custom_key>": "<value>"
      }
    }
  }
}
```

With Lambda layers, build them before the app runs (the root Makefile owns the build):

```json
{
  "app": "make -C .. install-layers 1>&2 && poetry run python cdk/app.py"
}
```

Redirecting the build output to stderr (`1>&2`) keeps the CDK app output clean.

## Key sections

### `app`

- The command the CDK CLI runs from `infrastructure/`.
- `poetry run` uses the in-project `.venv`, so nobody has to activate it first.

### `context.tags`

Global tags applied to all resources of all stacks:

| Tag | Meaning |
|---|---|
| `Owner` | team or person responsible |
| `Source` | repository URL (traceability) |
| `Usage` | short description of the project |

Tag values accept letters, numbers, spaces and `_ . : / = + - @` only, so replace the `<...>` placeholders before deploying.

### `context.app_config.<environment>`

Required keys:

- `main_resources_name`: base name, used as the PREFIX of every resource name.
- `deployment_environment`: environment identifier (`dev`, `staging`, `prod`), used as the SUFFIX of every resource name.

Common optional keys:

- `log_level`: `DEBUG`, `INFO`, `WARNING`, `ERROR`.
- `<resource>_name`: base names combined as `{main_resources_name}-{name}-{env}` (for example `dynamodb_table_name`).
- `secret_name`: Secrets Manager secret names or paths (never secret values).
- `hosted_zone_name`, `domain_name`: Route 53 and ACM settings.
- `enable_*`: feature flags (booleans).
- `allowed_cidrs`: list of CIDRs for private ingress rules (see `references/security-guardrails.md`).

## How `app.py` consumes the configuration

```python
import os
import aws_cdk as cdk

app = cdk.App()

DEPLOYMENT_ENVIRONMENT = os.environ.get("DEPLOYMENT_ENVIRONMENT", "dev")
APP_CONFIGS = app.node.try_get_context("app_config") or {}
if DEPLOYMENT_ENVIRONMENT not in APP_CONFIGS:
    raise SystemExit(f"DEPLOYMENT_ENVIRONMENT={DEPLOYMENT_ENVIRONMENT!r} is not defined in cdk.json app_config")
APP_CONFIG = APP_CONFIGS[DEPLOYMENT_ENVIRONMENT]
MAIN_RESOURCES_NAME = APP_CONFIG["main_resources_name"]
```

## Multi environment pattern

```bash
cd infrastructure
cdk deploy --all                                  # dev (default)
DEPLOYMENT_ENVIRONMENT=prod cdk diff              # always review prod first
DEPLOYMENT_ENVIRONMENT=prod cdk deploy --all
```

Same code, different configuration: log levels, feature flags, domains, capacity and secrets change per environment.

## Resource naming convention (MANDATORY)

```
{main_resources_name}-{resource_purpose}-{deployment_environment}
```

Given `main_resources_name=myapp`, `deployment_environment=dev`, `dynamodb_table_name=items`:

- DynamoDB table: `myapp-items-dev`
- Lambda function: `myapp-processor-dev`
- API Gateway: `myapp-api-dev`
- S3 bucket (global namespace): `myapp-uploads-dev-<account>`

```python
table_name = f"{self.main_resources_name}-{self.app_config['dynamodb_table_name']}-{self.deployment_environment}"
```

## Rules

1. Never hardcode values that should come from `app_config`.
2. `main_resources_name` is always the prefix and `deployment_environment` always the suffix of resource names.
3. Every `app_config` block includes `deployment_environment`.
4. Start with at least a `dev` block.
5. Use descriptive keys (`dynamodb_table_name`, not `table2`).
6. Keep sensitive values in AWS Secrets Manager and reference them by name (`secret_name`).
7. `cdk.context.json` (lookup cache) stays out of git.
