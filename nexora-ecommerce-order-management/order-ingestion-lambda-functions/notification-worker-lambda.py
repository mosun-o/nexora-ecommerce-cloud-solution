import json



def lambda_handler(event, context):

    for record in event["Records"]:

        message = json.loads(record["body"])

        order_id = message["order_id"]
        customer_id = message["customer_id"]

        print({
            "notification": "Order received",
            "order_id": order_id,
            "customer_id": customer_id
        })
        
    return {"statusCode": 200}