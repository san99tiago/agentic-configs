# CDK Best Practices

## Tagging strategy

Every project applies consistent tags to all resources with one global helper (`infrastructure/cdk/helpers/add_tags.py` in the template):

```python
import aws_cdk as cdk


def add_tags_to_app(app: cdk.App, main_resources_name: str, deployment_environment: str) -> None:
    """Add the global tags from cdk.json plus the standard tags to all resources in the CDK app."""
    tags = app.node.try_get_context("tags")
    if tags:
        for key, value in tags.items():
            cdk.Tags.of(app).add(key, value)
    cdk.Tags.of(app).add("Environment", deployment_environment)
    cdk.Tags.of(app).add("MainResourcesName", main_resources_name)
    cdk.Tags.of(app).add("ManagedBy", "CDK")
```

| Tag | Source | Description |
|---|---|---|
| `Owner` | `cdk.json` tags | team or person responsible |
| `Source` | `cdk.json` tags | repository URL |
| `Usage` | `cdk.json` tags | project description |
| `Environment` | `add_tags_to_app` | deployment environment |
| `MainResourcesName` | `add_tags_to_app` | base resource name |
| `ManagedBy` | `add_tags_to_app` | always `CDK` |

## .gitignore

Every project ships the `.gitignore` from `assets/project-template/.gitignore` at the repository root. It ignores, among others: `cdk.out/`, `.cdk.staging/`, `cdk.context.json` (intentionally), `.venv/`, `__pycache__/`, Lambda layer `modules`, `.env` files and editor/OS files.

## app.py entry point

Use `assets/project-template/infrastructure/cdk/app.py` as the pattern:

1. Print `CDK_DEFAULT_ACCOUNT` and `CDK_DEFAULT_REGION` (safety first: you see where you deploy).
2. Select `app_config[DEPLOYMENT_ENVIRONMENT]` (default `dev`) and fail with a clear message if it does not exist.
3. Instantiate each stack with the ID `f"{MAIN_RESOURCES_NAME}-<purpose>-{DEPLOYMENT_ENVIRONMENT}"`, the shared `env` and a `description`.
4. Pass cross stack resources explicitly as constructor arguments.
5. Apply `add_tags_to_app(...)` and call `app.synth()`.

## Poetry setup

Poetry with the virtual environment inside the project:

```toml
# infrastructure/poetry.toml
[virtualenvs]
in-project = true
```

```toml
# infrastructure/pyproject.toml
[tool.poetry]
package-mode = false

[tool.poetry.dependencies]
python = ">=3.11,<4.0"
aws-cdk-lib = ">=2.200.0,<3.0.0"
constructs = ">=10.4.0,<11.0.0"

[tool.poetry.group.dev.dependencies]
pytest = "^8.3"

[tool.pytest.ini_options]
pythonpath = ["cdk"]
testpaths = ["tests"]
```

Add libraries with `poetry add <package>` from `infrastructure/`. Keep the CDK CLI recent (`npm install -g aws-cdk@latest`): a CLI older than `aws-cdk-lib` fails with "Cloud assembly schema version mismatch".

## Makefile

The root `Makefile` is the single entry point (see `assets/project-template/Makefile`):

```makefile
install:
	cd infrastructure && poetry install
test:
	cd infrastructure && poetry run pytest -v
synth:
	cd infrastructure && cdk synth
diff:
	cd infrastructure && cdk diff
deploy:
	cd infrastructure && cdk deploy --all
```

- Local deploys keep the default approval prompt for security sensitive changes. Use `--require-approval never` only in CI pipelines that already ran `cdk diff` and tests.
- With Lambda layers, add `install-layers` and `clean-layers` targets (see `references/lambda-layers.md`).

## Security best practices

Read `references/security-guardrails.md` (MANDATORY rules). In short: no public buckets, no S3 website hosting, no Lambda Function URLs, no open security groups for APIs or databases, least privilege IAM, encryption, secrets in Secrets Manager, log retention.

## CfnOutput for important values

```python
from aws_cdk import CfnOutput

CfnOutput(self, "ApiUrl", value=self.api.url)
CfnOutput(self, "TableName", value=self.table.table_name)
```

## CDK Nag (recommended)

```bash
cd infrastructure && poetry add cdk-nag
```

```python
# infrastructure/cdk/app.py, before app.synth()
from cdk_nag import AwsSolutionsChecks
cdk.Aspects.of(app).add(AwsSolutionsChecks(verbose=True))
```

Fix the findings or suppress them with a written reason (`NagSuppressions.add_stack_suppressions(stack, [{"id": "...", "reason": "..."}])`). Never suppress a finding that hides a guardrail violation.

## Testing

- Tests live in `infrastructure/tests/` and use `aws_cdk.assertions.Template`.
- Test the naming convention, the guardrails and the properties that matter (runtime, encryption, PITR, throttling).
- Run them with `make test` before every `synth` or `deploy`.

```python
import aws_cdk as cdk
from aws_cdk.assertions import Template
from stacks.cdk_backend_stack import BackendStack


def test_backend_stack_creates_a_named_function():
    app = cdk.App()
    stack = BackendStack(app, "myapp-backend-test", "myapp",
                         {"deployment_environment": "test", "log_level": "DEBUG", "dynamodb_table_name": "items"})
    template = Template.from_stack(stack)
    template.has_resource_properties("AWS::Lambda::Function", {"FunctionName": "myapp-api-test"})
    template.resource_count_is("AWS::Lambda::Url", 0)
```

## Resource naming (MANDATORY)

```
{main_resources_name}-{resource_purpose}-{deployment_environment}
```

See `references/cdk-config.md` for examples. Globally unique names (S3 buckets) append the account ID.
