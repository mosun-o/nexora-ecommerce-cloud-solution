import json
import os
import uuid
import boto3
from datetime import datetime, timezone
from decimal import Decimal

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

table = dynamodb.Table(os.environ["TABLE_NAME"])
topic_arn = os.environ["SNS_TOPIC_ARN"]

ALLOWED_ORIGINS = [
    "CLOUDFRONT_URL",
    "http://localhost:3000"
]


def get_cors_headers(event):
    origin = event.get("headers", {}).get("origin", "")

    # API Gateway may use different header casing
    if not origin:
        origin = event.get("headers", {}).get("Origin", "")

    allowed_origin = (
        origin if origin in ALLOWED_ORIGINS
        else ALLOWED_ORIGINS[0]
    )

    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": allowed_origin,
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "OPTIONS,POST"
    }


def response(status_code, body, headers):
    return {
        "statusCode": status_code,
        "headers": headers,
        "body": json.dumps(body)
    }


def lambda_handler(event, context):

    headers = get_cors_headers(event)

    try:
        body = json.loads(event.get("body") or "{}")

        required = ["customer_id", "total_amount"]

        if not all(field in body for field in required):
            return response(
                400,
                {"error": "Missing required fields"},
                headers
            )

        amount = Decimal(str(body["total_amount"]))

        if amount <= 0:
            return response(
                400,
                {"error": "Invalid order amount"},
                headers
            )

        order_id = f"ORD-{uuid.uuid4().hex[:12].upper()}"

        timestamp = datetime.now(timezone.utc).isoformat()

        order = {
            "PK": f"ORDER#{order_id}",
            "SK": "DETAILS",
            "customer_id": body["customer_id"],
            "total_amount": amount,
            "status": "PENDING",
            "created_at": timestamp
        }

        # Save order to DynamoDB
        table.put_item(
            Item=order,
            ConditionExpression="attribute_not_exists(PK)"
        )

        print(f"Order saved to DynamoDB: {order_id}")

        # Publish order event to SNS
        sns_response = sns.publish(
            TopicArn=topic_arn,
            Message=json.dumps({
                "event_type": "OrderPlaced",
                "order_id": order_id,
                "customer_id": body["customer_id"],
                "total_amount": str(amount),
                "created_at": timestamp
            })
        )

        # Log SNS publishing confirmation
        print("SNS EVENT PUBLISHED SUCCESSFULLY")
        print(f"Order ID: {order_id}")
        print(f"SNS Message ID: {sns_response['MessageId']}")
        print(
            f"SNS HTTP Status: "
            f"{sns_response['ResponseMetadata']['HTTPStatusCode']}"
        )

        return response(
            201,
            {
                "message": "Order successfully received",
                "order_id": order_id,
                "status": "PENDING"
            },
            headers
        )

    except Exception as error:
        print(f"Order ingestion failed: {str(error)}")

        return response(
            500,
            {"error": "Unable to process order"},
            headers
        )
