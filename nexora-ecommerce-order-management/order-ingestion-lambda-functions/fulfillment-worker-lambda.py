import json
import os
import boto3

dynamodb = boto3.resource("dynamodb")

table = dynamodb.Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):

    for record in event["Records"]:

        message = json.loads(record["body"])

        order_id = message["order_id"]

        table.update_item(
            Key={
                "PK": f"ORDER#{order_id}",
                "SK": "DETAILS"
            },
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={
                "#status": "status"
            },
            ExpressionAttributeValues={
                ":status": "PROCESSING"
            }
        )

        print(f"Order {order_id} moved to PROCESSING")

    return {"statusCode": 200}