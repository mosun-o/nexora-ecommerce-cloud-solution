import boto3
import os
import json
import urllib.parse

from datetime import datetime, timezone
from decimal import Decimal
from botocore.exceptions import ClientError

# AWS clients
rekognition = boto3.client("rekognition")
dynamodb = boto3.resource("dynamodb")

# Environment variables
TABLE_NAME = os.environ["TABLE_NAME"]

THRESHOLD = float(
    os.environ.get("MODERATION_THRESHOLD", "75")
)

table = dynamodb.Table(TABLE_NAME)


def lambda_handler(event, context):

    results = []

    for record in event.get("Records", []):

        try:
            # Extract S3 event information
            bucket = record["s3"]["bucket"]["name"]

            key = urllib.parse.unquote_plus(
                record["s3"]["object"]["key"]
            )

            print(json.dumps({
                "event": "image_processing_started",
                "bucket": bucket,
                "object_key": key
            }))

            # Run moderation analysis
            moderation = rekognition.detect_moderation_labels(
                Image={
                    "S3Object": {
                        "Bucket": bucket,
                        "Name": key
                    }
                },
                MinConfidence=THRESHOLD
            )

            # Detect objects and scenes
            labels_response = rekognition.detect_labels(
                Image={
                    "S3Object": {
                        "Bucket": bucket,
                        "Name": key
                    }
                },
                MaxLabels=5,
                MinConfidence=80
            )

            # Extract moderation findings
            moderation_labels = moderation.get(
                "ModerationLabels", []
            )

            # Extract object labels
            labels = [
                {
                    "name": item["Name"],
                    "confidence": Decimal(
                        str(item["Confidence"])
                    )
                }
                for item in labels_response.get("Labels", [])
            ]

            # Extract moderation categories and confidence
            moderation_results = [
                {
                    "name": item["Name"],
                    "confidence": Decimal(
                        str(item["Confidence"])
                    ),
                    "parent_name": item.get("ParentName", ""),
                    "taxonomy_level": item.get("TaxonomyLevel", 0)
                }
                for item in moderation_labels
            ]

            # Determine image status
            status = (
                "FLAGGED"
                if any(
                    item["Confidence"] >= THRESHOLD
                    for item in moderation_labels
                )
                else "APPROVED"
            )

            timestamp = datetime.now(
                timezone.utc
            ).isoformat()

            # Save inspection result
            table.put_item(
                Item={
                    "PK": f"MEDIA#{key}",
                    "SK": "METADATA",
                    "bucket": bucket,
                    "object_key": key,
                    "status": status,
                    "labels": labels,
                    "moderation_labels": moderation_results,
                    "moderation_threshold": Decimal(
                        str(THRESHOLD)
                    ),
                    "inspected_at": timestamp
                }
            )

            # Structured CloudWatch log
            result = {
                "event": "image_processing_completed",
                "object_key": key,
                "status": status,
                "labels_detected": len(labels),
                "moderation_findings": len(moderation_labels)
            }

            print(json.dumps(result))

            results.append({
                "object_key": key,
                "status": status
            })

        except ClientError as error:

            print(json.dumps({
                "event": "image_processing_failed",
                "error": error.response["Error"]["Code"],
                "message": error.response["Error"]["Message"]
            }))

            raise

        except Exception as error:

            print(json.dumps({
                "event": "unexpected_processing_error",
                "error": str(error)
            }))

            raise

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Image inspection completed",
            "results": results
        })
    }