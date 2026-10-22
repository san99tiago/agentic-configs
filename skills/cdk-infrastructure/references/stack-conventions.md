# Stack Conventions

## Stack Class Pattern

Every CDK stack follows this exact pattern:

```python
# Built-in imports
import os

# External imports
from aws_cdk import (
    Stack,
    RemovalPolicy,
    # ... AWS service imports
)
from constructs import Construct


class MyPurposeStack(Stack):
    """Class to create the <Purpose> resources, which includes <brief list of resources>."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        main_resources_name: str,
        app_config: dict[str, str],
        **kwargs,
    ) -> None:
        """
        :param scope (Construct): Parent of this stack, usually an 'App' or a 'Stage'.
        :param construct_id (str): The construct ID of this stack.
        :param main_resources_name (str): The main unique identifier of this stack.
        :param app_config (dict[str, str]): Dictionary with relevant configuration values for the stack.
        """
        super().__init__(scope, construct_id, **kwargs)

        # Input parameters
        self.construct_id = construct_id
        self.main_resources_name = main_resources_name
        self.app_config = app_config
        self.deployment_environment = self.app_config["deployment_environment"]

        # Main methods for the deployment
        self.create_resource_a()
        self.create_resource_b()
        self.configure_permissions()

    def create_resource_a(self):
        """Method to create <Resource A> for <purpose>."""
        ...

    def create_resource_b(self):
        """Method to create <Resource B> for <purpose>."""
        ...

    def configure_permissions(self):
        """Method to configure IAM permissions between resources."""
        ...
```

## Naming Conventions

### File Naming

- Pattern: `cdk_{purpose}_stack.py`
- Examples:
  - `cdk_backend_stack.py`
  - `cdk_frontend_stack.py`
  - `cdk_database_stack.py`
  - `cdk_networking_stack.py`
  - `cdk_auth_stack.py`
  - `cdk_generative_ai_stack.py`
  - `cdk_chatbot_api_stack.py`

### Class Naming

- Pattern: `{Purpose}Stack(Stack)`
- Examples:
  - `BackendStack`
  - `FrontendStack`
  - `DatabaseStack`
  - `NetworkingStack`
  - `AuthStack`
  - `GenerativeAIStack`
  - `ChatbotAPIStack`

### Stack ID Naming (in app.py)

- Pattern: `{main_resources_name}-{purpose}-{deployment_environment}`
- Examples:
  - `myapp-backend-dev`
  - `myapp-frontend-prod`
  - `myapp-database-staging`

### AWS Resource Naming (inside stacks, MANDATORY)

ALL AWS resources MUST be named following this pattern:

```
{main_resources_name}-{resource_purpose}-{deployment_environment}
```

Where `resource_purpose` comes from `app_config` keys or descriptive names.

Examples (given `main_resources_name=myapp`, `deployment_environment=dev`, `dynamodb_table_name=clients`):

- DynamoDB table: `myapp-clients-dev`
- S3 bucket: `myapp-uploads-dev`
- Lambda function: `myapp-processor-dev`

In CDK Python code:

```python
# From app_config key
table_name=f"{self.main_resources_name}-{self.app_config['dynamodb_table_name']}-{self.deployment_environment}"

# From descriptive name
bucket_name=f"{self.main_resources_name}-uploads-{self.deployment_environment}"
```

## Constructor Signature

Every stack MUST accept these parameters:

| Parameter             | Type             | Description                                     |
| --------------------- | ---------------- | ----------------------------------------------- |
| `scope`               | `Construct`      | Parent (App or Stage)                           |
| `construct_id`        | `str`            | Unique stack identifier                         |
| `main_resources_name` | `str`            | Base name for all resources                     |
| `app_config`          | `dict[str, str]` | Full configuration dictionary from cdk.json     |
| `**kwargs`            | (any)            | Passed to `super().__init__()` (includes `env`) |

## Stack Instantiation in app.py

The `DEPLOYMENT_ENVIRONMENT` env var selects the config block (defaults to `dev`):

```python
# In app.py
DEPLOYMENT_ENVIRONMENT = os.environ.get("DEPLOYMENT_ENVIRONMENT", "dev")
MAIN_RESOURCES_NAME = app.node.try_get_context("app_config")[DEPLOYMENT_ENVIRONMENT]["main_resources_name"]
APP_CONFIG = app.node.try_get_context("app_config")[DEPLOYMENT_ENVIRONMENT]

MyPurposeStack(
    app,
    f"{MAIN_RESOURCES_NAME}-purpose-{DEPLOYMENT_ENVIRONMENT}",
    MAIN_RESOURCES_NAME,
    APP_CONFIG,
    env={
        "account": os.environ.get("CDK_DEFAULT_ACCOUNT"),
        "region": os.environ.get("CDK_DEFAULT_REGION"),
    },
    description=f"Stack for {MAIN_RESOURCES_NAME} purpose infrastructure in {DEPLOYMENT_ENVIRONMENT} environment",
)
```

Construct IDs (`"Table"`, `"ApiFunction"`...) become CloudFormation logical IDs: renaming one replaces the resource, so treat them as stable once deployed.

## Method Organization Rules

1. **`__init__`**: Load config, set instance variables, call methods in order
2. **`create_*` methods**: One per logical resource group (e.g., `create_s3_bucket`, `create_lambda_functions`)
3. **`configure_*` methods**: For IAM permissions, integrations, connections between resources
4. **Every method has a docstring** explaining what it creates and why
5. **Methods are called in dependency order** (e.g., create bucket before creating deployment to bucket)

## Import Organization

Always organize imports in this order:

```python
# Built-in imports
import os
import json

# External imports
from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_lambda,
    aws_dynamodb,
    aws_iam,
    # ... more AWS services
)
from constructs import Construct

# Own imports (if any), resolved from infrastructure/cdk/ on sys.path
from helpers.some_helper import some_function
```

## Cross-Stack References

When stacks need to share resources:

```python
# In the producing stack
self.my_table = aws_dynamodb.Table(...)
# Export via CfnOutput if needed
CfnOutput(self, "TableArn", value=self.my_table.table_arn)

# In app.py, pass the stack reference
database_stack = DatabaseStack(app, ...)
backend_stack = BackendStack(app, ..., database_table=database_stack.my_table)
```

## Repository paths inside stacks

Stacks live in `<repo>/infrastructure/cdk/stacks/`, so the repository root is `Path(__file__).resolve().parents[3]`:

```python
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PATH_TO_API_CODE = str(REPO_ROOT / "backend" / "api")
```

## RemovalPolicy Guidelines

- **Dev/Staging**: `RemovalPolicy.DESTROY` (clean up on delete)
- **Production**: `RemovalPolicy.RETAIN` or `RemovalPolicy.SNAPSHOT` (protect data)
- Read from `deployment_environment` to decide:

```python
removal_policy = (
    RemovalPolicy.RETAIN
    if self.deployment_environment == "prod"
    else RemovalPolicy.DESTROY
)
```
