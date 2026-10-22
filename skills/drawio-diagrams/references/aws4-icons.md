# AWS4 icon names for `resIcon=mxgraph.aws4.<name>`

Use these names inside the house icon style (`shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.<name>;`) with the fill color of their domain. A wrong name renders as an empty colored square, so always confirm in the preview.

## Verified in the bundled examples (render correctly)

| Name | Fill | Service |
|---|---|---|
| `amplify` | `#DD344C` | AWS Amplify |
| `api_gateway` | `#E7157B` | Amazon API Gateway |
| `bedrock` | `#01A88D` | Amazon Bedrock (also AgentCore, Knowledge Bases, agents) |
| `certificate_manager` | `#DD344C` | AWS Certificate Manager |
| `cloud_development_kit` | `#C925D1` | AWS CDK |
| `cloudformation` | `#E7157B` | AWS CloudFormation |
| `cloudfront` | `#8C4FFF` | Amazon CloudFront |
| `cloudfront_functions` | `#8C4FFF` | CloudFront Functions |
| `cloudwatch_2` | `#E7157B` | Amazon CloudWatch |
| `cognito` | `#DD344C` | Amazon Cognito |
| `dynamodb` | `#C925D1` | Amazon DynamoDB |
| `ecs` | `#ED7100` | Amazon ECS |
| `eks` | `#ED7100` | Amazon EKS |
| `elasticsearch_service` | `#8C4FFF` | Amazon OpenSearch Service |
| `identity_and_access_management` | `#DD344C` | AWS IAM |
| `key_management_service` | `#DD344C` | AWS KMS |
| `lambda` | `#ED7100` | AWS Lambda |
| `rekognition_2` | `#01A88D` | Amazon Rekognition |
| `route_53` | `#8C4FFF` | Amazon Route 53 |
| `s3` | `#7AA116` | Amazon S3 (also S3 Vectors) |
| `secrets_manager` | `#DD344C` | AWS Secrets Manager |
| `step_functions` | `#E7157B` | AWS Step Functions |
| `waf` | `#DD344C` | AWS WAF |

Standalone shapes used without the resourceIcon wrapper: `mxgraph.aws4.dynamodb_stream`, `mxgraph.aws4.mobile_client`, `mxgraph.aws4.traditional_server`.

## By domain (names present in the draw.io AWS library)

| Domain | Fill | Names |
|---|---|---|
| Compute | `#ED7100` | `ec2`, `lambda`, `batch`, `elastic_beanstalk`, `lightsail`, `outposts`, `serverless_application_repository` |
| Containers | `#ED7100` | `ecs`, `eks`, `ecr`, `fargate`, `bottlerocket` |
| Storage | `#7AA116` | `s3`, `glacier`, `elastic_block_store`, `elastic_file_system`, `fsx`, `fsx_for_lustre`, `fsx_for_windows_file_server`, `backup`, `storage_gateway`, `snowball`, `snowball_edge` |
| Database | `#C925D1` | `dynamodb`, `rds`, `aurora`, `elasticache`, `neptune`, `documentdb_with_mongodb_compatibility`, `timestream`, `quantum_ledger_database`, `database_migration_service` |
| Networking | `#8C4FFF` | `vpc`, `cloudfront`, `route_53`, `elastic_load_balancing`, `application_load_balancer`, `direct_connect`, `transit_gateway`, `global_accelerator`, `client_vpn`, `site_to_site_vpn`, `vpc_privatelink`, `cloud_map`, `app_mesh` |
| Analytics | `#8C4FFF` | `athena`, `emr`, `glue`, `lake_formation`, `quicksight`, `redshift`, `kinesis`, `kinesis_data_streams`, `kinesis_data_firehose`, `kinesis_data_analytics`, `managed_streaming_for_kafka`, `elasticsearch_service`, `data_pipeline` |
| Application integration | `#E7157B` | `api_gateway`, `appsync`, `step_functions`, `sqs`, `sns`, `eventbridge`, `mq` |
| Management and governance | `#E7157B` | `cloudwatch`, `cloudwatch_2`, `cloudformation`, `cloudtrail`, `config`, `systems_manager`, `organizations`, `control_tower`, `trusted_advisor`, `well_architected_tool`, `service_catalog`, `license_manager` |
| Security and identity | `#DD344C` | `identity_and_access_management`, `cognito`, `key_management_service`, `secrets_manager`, `waf`, `shield`, `guardduty`, `inspector`, `macie`, `security_hub`, `certificate_manager_3`, `firewall_manager`, `single_sign_on`, `cloudhsm`, `directory_service`, `artifact` |
| AI / ML | `#01A88D` | `bedrock`, `sagemaker`, `sagemaker_ground_truth`, `rekognition`, `rekognition_2`, `textract`, `comprehend`, `transcribe`, `translate`, `polly`, `lex`, `personalize`, `forecast` |
| Developer tools | `#C925D1` | `cloud_development_kit`, `codebuild`, `codecommit`, `codedeploy`, `codepipeline`, `cloud9`, `xray`, `command_line_interface` |
| Front-end web and mobile | `#DD344C` | `amplify`, `device_farm`, `appsync` |
| Migration | `#01A88D` | `migration_hub`, `datasync`, `transfer_family`, `application_discovery_service`, `server_migration_service` |
| IoT | `#7AA116` | `iot_core`, `greengrass`, `iot_analytics`, `iot_events`, `iot_sitewise` |

If a service is missing, choose the closest official icon and say what it represents in the label (for example `bedrock` plus "AgentCore Gateway").
