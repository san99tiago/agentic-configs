#!/usr/bin/env python3
"""CDK app entry point: selects app_config[DEPLOYMENT_ENVIRONMENT] from cdk.json and creates the stacks."""

# Built-in imports
import os

# External imports
import aws_cdk as cdk

# Own imports
from helpers.add_tags import add_tags_to_app
from stacks.cdk_backend_stack import BackendStack

print("--> Deployment AWS configuration (safety first):")
print("CDK_DEFAULT_ACCOUNT", os.environ.get("CDK_DEFAULT_ACCOUNT"))
print("CDK_DEFAULT_REGION", os.environ.get("CDK_DEFAULT_REGION"))

app: cdk.App = cdk.App()

# Configurations for the deployment (obtained from env vars and CDK context)
DEPLOYMENT_ENVIRONMENT = os.environ.get("DEPLOYMENT_ENVIRONMENT", "dev")
APP_CONFIGS = app.node.try_get_context("app_config") or {}
if DEPLOYMENT_ENVIRONMENT not in APP_CONFIGS:
    raise SystemExit(
        f"DEPLOYMENT_ENVIRONMENT={DEPLOYMENT_ENVIRONMENT!r} is not defined in cdk.json app_config "
        f"(available: {', '.join(APP_CONFIGS) or 'none'})"
    )
APP_CONFIG = APP_CONFIGS[DEPLOYMENT_ENVIRONMENT]
MAIN_RESOURCES_NAME = APP_CONFIG["main_resources_name"]

# STACK 1: Backend (DynamoDB + Lambda + API Gateway)
BackendStack(
    app,
    f"{MAIN_RESOURCES_NAME}-backend-{DEPLOYMENT_ENVIRONMENT}",
    MAIN_RESOURCES_NAME,
    APP_CONFIG,
    env={
        "account": os.environ.get("CDK_DEFAULT_ACCOUNT"),
        "region": os.environ.get("CDK_DEFAULT_REGION"),
    },
    description=f"Stack for {MAIN_RESOURCES_NAME} backend in {DEPLOYMENT_ENVIRONMENT} environment",
)

# Apply global tags to every resource of every stack
add_tags_to_app(app, MAIN_RESOURCES_NAME, DEPLOYMENT_ENVIRONMENT)

app.synth()
