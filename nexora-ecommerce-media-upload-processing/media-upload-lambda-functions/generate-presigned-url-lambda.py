
import boto3
import json
import os
import uuid
import logging

s3 = boto3.client("s3")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

BUCKET = os.environ["UPLOAD_BUCKET"]

ALLOWED_TYPES = {
    "image/jpeg",
    "image/png"
}

ALLOWED_ORIGINS = {
    "<CLOUDFRONT_URL>",
    "<localhost_URL>"
}


def get_cors_headers(event):
    request_headers = event.get("headers") or {}

    origin = (
        request_headers.get("origin")
        or request_headers.get("Origin")
    )

    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Methods": "OPTIONS,POST",
        "Access-Control-Allow-Headers": "Content-Type"
    }

    if origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin

    return headers


def response(event, status_code, body):
    return {
        "statusCode": status_code,
        "headers": get_cors_headers(event),
        "body": json.dumps(body)
    }


def lambda_handler(event, context):

    try:
        # Parse incoming request
        body = json.loads(event.get("body") or "{}")

        content_type = body.get("content_type")

        # Validate image type
        if content_type not in ALLOWED_TYPES:
            return response(
                event,
                400,
                {"error": "Unsupported file type"}
            )

        # Generate unique image ID
        image_id = str(uuid.uuid4())

        extension = (
            "png" if content_type == "image/png"
            else "jpg"
        )

        key = f"uploads/{image_id}.{extension}"

        # Generate presigned S3 upload URL
        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET,
                "Key": key,
                "ContentType": content_type
            },
            ExpiresIn=300
        )

        logger.info(
            "Generated presigned URL for image: %s",
            image_id
        )

        return response(
            event,
            200,
            {
                "upload_url": upload_url,
                "object_key": key,
                "image_id": image_id
            }
        )

    except json.JSONDecodeError:
        return response(
            event,
            400,
            {"error": "Invalid JSON request body"}
        )

    except Exception:
        logger.exception("Error generating presigned upload URL")

        return response(
            event,
            500,
            {"error": "Unable to generate upload URL"}
        )