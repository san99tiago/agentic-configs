# Frontend with CloudFront + private S3

## Overview

Static frontends (React, Angular, Vue...) are served by **Amazon CloudFront** from a **private S3 bucket** through **Origin Access Control (OAC)**. Never use S3 static website hosting and never make the bucket public (see `references/security-guardrails.md`).

Typical resources of `cdk_frontend_stack.py`, created in this order:

```python
self.create_s3_bucket()
self.create_cloudfront_functions()     # optional (Basic Auth for dev/demo gating)
self.create_certificate()              # optional (custom domain), must be in us-east-1
self.create_cloudfront_distribution()
self.create_route53_records()          # optional (custom domain)
self.upload_objects_to_s3()
```

## Folder structure

```
<repo_root>/
├── cloudfront/
│   └── auth.js                        # optional CloudFront Function (viewer request)
├── frontend/                          # source code, build output in frontend/dist/
└── infrastructure/
    └── cdk/stacks/cdk_frontend_stack.py
```

## Private bucket

```python
from aws_cdk import RemovalPolicy, aws_s3

self.bucket = aws_s3.Bucket(
    self,
    "FrontendBucket",
    bucket_name=f"{self.main_resources_name}-frontend-{self.deployment_environment}-{self.account}",
    block_public_access=aws_s3.BlockPublicAccess.BLOCK_ALL,
    encryption=aws_s3.BucketEncryption.S3_MANAGED,
    enforce_ssl=True,
    versioned=True,
    removal_policy=RemovalPolicy.DESTROY,
    auto_delete_objects=True,
)
```

## Distribution with Origin Access Control

```python
from aws_cdk import aws_cloudfront, aws_cloudfront_origins

self.distribution = aws_cloudfront.Distribution(
    self,
    "Distribution",
    comment=f"{self.main_resources_name} frontend ({self.deployment_environment})",
    default_root_object="index.html",
    default_behavior=aws_cloudfront.BehaviorOptions(
        origin=aws_cloudfront_origins.S3BucketOrigin.with_origin_access_control(self.bucket),
        viewer_protocol_policy=aws_cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
        cache_policy=aws_cloudfront.CachePolicy.CACHING_OPTIMIZED,
        function_associations=self.function_associations,   # [] when no auth function
    ),
    minimum_protocol_version=aws_cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
    # SPA routing: unknown paths return index.html
    error_responses=[
        aws_cloudfront.ErrorResponse(http_status=403, response_http_status=200, response_page_path="/index.html"),
        aws_cloudfront.ErrorResponse(http_status=404, response_http_status=200, response_page_path="/index.html"),
    ],
    # custom domain (optional): domain_names=[self.domain_name], certificate=self.certificate,
)
```

`S3BucketOrigin.with_origin_access_control` creates the OAC and the bucket policy that only allows this distribution (the older `S3Origin` with Origin Access Identity is deprecated).

## Optional Basic Auth (dev and demo gating only)

A CloudFront Function can gate a non production site. The expected header is computed at synth time from environment variables, so no credential is ever committed. For real users, prefer Amazon Cognito (or another identity provider) instead.

`cloudfront/auth.js`:

```javascript
function handler(event) {
  // "__BASIC_AUTH_B64__" is replaced at synth time with base64("user:password")
  var expected = "Basic __BASIC_AUTH_B64__";
  var auth = event.request.headers.authorization;
  if (!auth || auth.value !== expected) {
    return {
      statusCode: 401,
      statusDescription: "Unauthorized",
      headers: { "www-authenticate": { value: "Basic" } },
    };
  }
  return event.request;
}
```

CDK:

```python
import base64
import os
from pathlib import Path
from aws_cdk import aws_cloudfront

REPO_ROOT = Path(__file__).resolve().parents[3]
PATH_TO_CLOUDFRONT_AUTH = REPO_ROOT / "cloudfront" / "auth.js"


def create_cloudfront_functions(self):
    """Method to create the optional Basic Auth CloudFront Function (only when credentials are provided)."""
    self.function_associations = []
    user, password = os.environ.get("FRONTEND_BASIC_AUTH_USER"), os.environ.get("FRONTEND_BASIC_AUTH_PASSWORD")
    if not (user and password):
        return
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    code = PATH_TO_CLOUDFRONT_AUTH.read_text().replace("__BASIC_AUTH_B64__", token)
    auth_function = aws_cloudfront.Function(
        self,
        "BasicAuthFunction",
        function_name=f"{self.main_resources_name}-basic-auth-{self.deployment_environment}",
        comment="Basic Auth gate for a non production frontend",
        code=aws_cloudfront.FunctionCode.from_inline(code),
        runtime=aws_cloudfront.FunctionRuntime.JS_2_0,
    )
    self.function_associations = [
        aws_cloudfront.FunctionAssociation(
            function=auth_function,
            event_type=aws_cloudfront.FunctionEventType.VIEWER_REQUEST,
        )
    ]
```

The encoded value is visible to anyone who can read the CloudFormation template or the CloudFront function in the account: acceptable for gating a demo, not for protecting data.

## Custom domain (Route 53 + ACM)

ACM certificates used by CloudFront **must be in `us-east-1`**. Either deploy the frontend stack in `us-east-1`, or create the certificate in a separate `us-east-1` stack and pass it with `cross_region_references=True`.

```python
from aws_cdk import aws_certificatemanager, aws_route53, aws_route53_targets

self.hosted_zone = aws_route53.HostedZone.from_lookup(self, "HostedZone", domain_name=self.app_config["hosted_zone_name"])
self.certificate = aws_certificatemanager.Certificate(
    self,
    "Certificate",
    domain_name=self.domain_name,
    validation=aws_certificatemanager.CertificateValidation.from_dns(self.hosted_zone),
)
aws_route53.ARecord(
    self,
    "AliasRecord",
    zone=self.hosted_zone,
    record_name=self.domain_name,
    target=aws_route53.RecordTarget.from_alias(aws_route53_targets.CloudFrontTarget(self.distribution)),
)
```

`HostedZone.from_lookup` needs an explicit `env` (account and region) on the stack.

## Upload the build

```python
from aws_cdk import aws_s3_deployment

PATH_TO_FRONTEND_BUILD = str(REPO_ROOT / "frontend" / "dist")

aws_s3_deployment.BucketDeployment(
    self,
    "FrontendDeployment",
    sources=[aws_s3_deployment.Source.asset(PATH_TO_FRONTEND_BUILD)],
    destination_bucket=self.bucket,
    distribution=self.distribution,
    distribution_paths=["/*"],
)
```

Build the frontend before `cdk synth` (for example a `frontend` target in the root Makefile that the `cdk.json` app command calls with `make -C .. frontend 1>&2 && ...`).
