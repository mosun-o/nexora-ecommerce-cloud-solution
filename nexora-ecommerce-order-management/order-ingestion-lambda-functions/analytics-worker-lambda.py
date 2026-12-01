import json
import os
import boto3
from datetime import datetime, timezone
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")

table = dynamodb.Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):

    for record in event["Records"]:

        message = json.loads(record["body"])

        order_id = message["order_id"]

        today = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d")

        table.put_item(
            Item={
                "PK": f"ANALYTICS#{today}",
                "SK": f"ORDER#{order_id}",
                "total_amount": Decimal(
                    str(message["total_amount"])
                ),
                "customer_id": message["customer_id"]
            }
        )

        print(f"Analytics recorded for {order_id}")

    return {"statusCode": 200}