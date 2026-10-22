# Security Guardrails (MANDATORY)

These rules apply to every stack. If a requirement seems to need an exception, stop and explain the risk to the user, propose the safe alternative, and only continue with an explicit confirmation.

## 1. Never create public S3 buckets

```python
from aws_cdk import RemovalPolicy, aws_s3

self.bucket = aws_s3.Bucket(
    self,
    "UploadsBucket",
    bucket_name=f"{self.main_resources_name}-uploads-{self.deployment_environment}-{self.account}",
    block_public_access=aws_s3.BlockPublicAccess.BLOCK_ALL,
    encryption=aws_s3.BucketEncryption.S3_MANAGED,
    enforce_ssl=True,
    versioned=True,
    removal_policy=RemovalPolicy.RETAIN if self.deployment_environment == "prod" else RemovalPolicy.DESTROY,
    auto_delete_objects=self.deployment_environment != "prod",
)
```

Never set `public_read_access=True`, never grant `s3:GetObject` to `*` principals. Share objects with presigned URLs or through CloudFront.

## 2. Never use S3 static website hosting

No `website_index_document`, no `website_error_document`. Serve static sites with **CloudFront + private S3 + Origin Access Control** (see `references/frontend-cloudfront.md`).

## 3. Never create Lambda Function URLs

No `function.add_function_url(...)` and no `AWS::Lambda::Url`. Every HTTP API is **Amazon API Gateway + AWS Lambda** (REST or HTTP API), which gives throttling, authorizers, usage plans, WAF and access logs. Add a test:

```python
template.resource_count_is("AWS::Lambda::Url", 0)
```

## 4. Never open security groups to the world for APIs or databases

No `Peer.any_ipv4()` / `0.0.0.0/0` (or `::/0`) ingress on API, database, cache or admin ports.

```python
# Start private: allow only a known CIDR from app_config (for example the user's own IP /32) or another security group
for cidr in self.app_config.get("allowed_cidrs", []):
    self.db_security_group.add_ingress_rule(aws_ec2.Peer.ipv4(cidr), aws_ec2.Port.tcp(5432), "Known CIDR")
self.db_security_group.add_ingress_rule(self.app_security_group, aws_ec2.Port.tcp(5432), "App tier only")
```

If the user truly needs public ingress (for example a public load balancer on 443), first apply it with the user's own CIDR, then show a clear warning with the exact rule, port and exposure, and wait for an explicit human confirmation before widening it.

## 5. Least privilege and secrets

- Prefer the `grant_*` helpers (`table.grant_read_write_data(fn)`) over hand written policies; never `"Action": "*"` with `"Resource": "*"`.
- Secrets live in AWS Secrets Manager or SSM Parameter Store (SecureString); `app_config` only holds their names.
- Never print or commit secrets, keys or account specific values.

## 6. Encryption, logging, resilience

| Resource | Minimum |
|---|---|
| S3 | `BLOCK_ALL`, encryption, `enforce_ssl=True`, versioning for data |
| DynamoDB | encryption at rest (default), point-in-time recovery, `RETAIN` in prod |
| Lambda | dedicated log group with retention, timeouts and memory set explicitly, X-Ray when useful |
| API Gateway | stage throttling, tracing, authorizer when the API is not public by design |
| SQS / SNS | encryption, dead letter queues for consumers |
| RDS / Aurora | private subnets, encryption, deletion protection in prod, credentials in Secrets Manager |

## 7. Review before deploy

1. `make test` (guardrail tests included).
2. Optional: `cdk-nag` (`AwsSolutionsChecks`) with zero unexplained suppressions.
3. `cdk diff` and read every IAM and security group change ("broadening" changes need a human).
4. Deploy only when the user asks.
