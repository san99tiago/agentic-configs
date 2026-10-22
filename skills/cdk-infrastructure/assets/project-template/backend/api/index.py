# Built-in imports
import json
import os


def handler(event, context):
    """Minimal API Gateway (proxy integration) handler. Replace the body with your business logic."""
    body = {
        "message": "Hello from AWS Lambda",
        "path": event.get("path"),
        "table": os.environ.get("TABLE_NAME"),
    }
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }
