# my-app

Serverless REST API on AWS, built with AWS CDK (Python): Amazon API Gateway, AWS Lambda and Amazon DynamoDB.

## Architecture

```mermaid
flowchart LR
    U[Client] -->|HTTPS| APIGW[Amazon API Gateway<br/>REST API, throttled stage]
    APIGW -->|proxy integration| L[AWS Lambda<br/>Python 3.13, ARM64]
    L -->|read / write| DDB[(Amazon DynamoDB<br/>on-demand, PITR)]
    L --> CW[Amazon CloudWatch Logs]
```

## Usage

```bash
make install                              # Poetry .venv inside infrastructure/
make test                                 # CDK assertions (naming convention + guardrails)
make synth                                # cdk synth (DEPLOYMENT_ENVIRONMENT=dev by default)
DEPLOYMENT_ENVIRONMENT=prod make diff     # review changes before deploying
make deploy
```

## Layout

```
backend/api/index.py                 Lambda handler
infrastructure/cdk.json              CDK app + context (tags, app_config per environment)
infrastructure/cdk/app.py            CDK app entry point
infrastructure/cdk/helpers/          global tagging helper
infrastructure/cdk/stacks/           one file per stack
infrastructure/tests/                CDK assertions tests
```

# LICENSE

Copyright YYYY Your Name
