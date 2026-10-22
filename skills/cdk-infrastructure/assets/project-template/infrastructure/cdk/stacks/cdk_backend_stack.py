# Built-in imports
from pathlib import Path

# External imports
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway,
    aws_dynamodb,
    aws_lambda,
    aws_logs,
)
from constructs import Construct

# This file lives in <repo>/infrastructure/cdk/stacks/, so the repository root is three levels up
REPO_ROOT = Path(__file__).resolve().parents[3]
PATH_TO_API_CODE = str(REPO_ROOT / "backend" / "api")


class BackendStack(Stack):
    """Class to create the backend resources, which includes a DynamoDB table, a Lambda function and an API Gateway REST API."""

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
        self.is_prod = self.deployment_environment == "prod"

        # Main methods for the deployment
        self.create_dynamodb_table()
        self.create_lambda_function()
        self.create_api_gateway()
        self.configure_permissions()
        self.create_outputs()

    def create_dynamodb_table(self):
        """Method to create the DynamoDB table (on-demand, encrypted at rest, point-in-time recovery)."""
        self.table = aws_dynamodb.TableV2(
            self,
            "Table",
            table_name=f"{self.main_resources_name}-{self.app_config['dynamodb_table_name']}-{self.deployment_environment}",
            partition_key=aws_dynamodb.Attribute(name="PK", type=aws_dynamodb.AttributeType.STRING),
            sort_key=aws_dynamodb.Attribute(name="SK", type=aws_dynamodb.AttributeType.STRING),
            billing=aws_dynamodb.Billing.on_demand(),
            point_in_time_recovery_specification=aws_dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True,
            ),
            removal_policy=RemovalPolicy.RETAIN if self.is_prod else RemovalPolicy.DESTROY,
        )

    def create_lambda_function(self):
        """Method to create the Lambda function that serves the API (Python 3.13 on ARM64)."""
        self.api_log_group = aws_logs.LogGroup(
            self,
            "ApiFunctionLogGroup",
            log_group_name=f"/aws/lambda/{self.main_resources_name}-api-{self.deployment_environment}",
            retention=aws_logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.RETAIN if self.is_prod else RemovalPolicy.DESTROY,
        )
        self.api_function = aws_lambda.Function(
            self,
            "ApiFunction",
            function_name=f"{self.main_resources_name}-api-{self.deployment_environment}",
            runtime=aws_lambda.Runtime.PYTHON_3_13,
            architecture=aws_lambda.Architecture.ARM_64,
            handler="index.handler",
            code=aws_lambda.Code.from_asset(PATH_TO_API_CODE),
            timeout=Duration.seconds(15),
            memory_size=256,
            log_group=self.api_log_group,
            environment={
                "TABLE_NAME": self.table.table_name,
                "LOG_LEVEL": self.app_config["log_level"],
            },
        )

    def create_api_gateway(self):
        """Method to create the REST API (API Gateway + Lambda proxy integration with stage throttling)."""
        self.api = aws_apigateway.LambdaRestApi(
            self,
            "RestApi",
            rest_api_name=f"{self.main_resources_name}-api-{self.deployment_environment}",
            description=f"REST API for {self.main_resources_name} in {self.deployment_environment}",
            handler=self.api_function,
            proxy=True,
            cloud_watch_role=False,
            deploy_options=aws_apigateway.StageOptions(
                stage_name=self.deployment_environment,
                throttling_rate_limit=50,
                throttling_burst_limit=100,
                tracing_enabled=True,
            ),
        )

    def configure_permissions(self):
        """Method to configure least privilege IAM permissions between resources."""
        self.table.grant_read_write_data(self.api_function)

    def create_outputs(self):
        """Method to export the key identifiers of the stack."""
        CfnOutput(self, "ApiUrl", value=self.api.url)
        CfnOutput(self, "TableName", value=self.table.table_name)
