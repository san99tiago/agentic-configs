# External imports
import aws_cdk as cdk
from aws_cdk.assertions import Template

# Own imports
from stacks.cdk_backend_stack import BackendStack

APP_CONFIG = {
    "main_resources_name": "myapp",
    "deployment_environment": "test",
    "log_level": "DEBUG",
    "dynamodb_table_name": "items",
}


def synth_template() -> Template:
    app = cdk.App()
    stack = BackendStack(app, "myapp-backend-test", "myapp", APP_CONFIG)
    return Template.from_stack(stack)


def test_resources_follow_the_naming_convention():
    template = synth_template()
    template.has_resource_properties("AWS::DynamoDB::GlobalTable", {"TableName": "myapp-items-test"})
    template.has_resource_properties("AWS::Lambda::Function", {"FunctionName": "myapp-api-test", "Runtime": "python3.13"})
    template.has_resource_properties("AWS::ApiGateway::RestApi", {"Name": "myapp-api-test"})


def test_security_guardrails():
    template = synth_template()
    # Every API goes through API Gateway: no Lambda Function URLs
    template.resource_count_is("AWS::Lambda::Url", 0)
    # Point-in-time recovery enabled on the table
    template.has_resource_properties(
        "AWS::DynamoDB::GlobalTable",
        {"Replicas": [{"PointInTimeRecoverySpecification": {"PointInTimeRecoveryEnabled": True}}]},
    )
