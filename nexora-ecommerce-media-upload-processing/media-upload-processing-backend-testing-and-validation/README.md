## Media Upload End-to-End Testing and Validation Using cURL

I conducted end-to-end testing and validation of the Nexora Commerce media upload and image inspection pipeline to verify that uploaded product images could be securely transferred to Amazon S3, automatically inspected, classified, and have their inspection results persisted in Amazon DynamoDB.

The testing validated the integration and communication between the following AWS services:

**API Gateway** → `GeneratePresignedURLLambda` → **Amazon S3** → `ProcessImageLambda` → **Amazon Rekognition** → **DynamoDB**

I performed the tests using cURL to submit API requests, upload test images through the generated presigned URLs, and validate the downstream image-processing workflow.

The testing covered the following scenarios:

- Presigned URL generation for supported image formats.

- Successful JPEG and PNG uploads to Amazon S3.

- Automatic invocation of ``ProcessImageLambda` through S3 event notifications.

- Image inspection and content moderation using Amazon Rekognition.

- Persistence of approved and flagged image inspection results in DynamoDB.

- Rejection of unsupported image formats.


**API Gateway Image Submission Testing**

I submitted upload requests to the `/upload-url` API endpoint using cURL. Each request included the required **file_name** and **content_type** parameters using the following command:

`curl -X POST "https://API_ID.execute-api.us-east-1.amazonaws.com/dev/upload-url" \
-H "Content-Type: application/json" \
-d '{
  "file_name": "image-test.jpeg",
  "content_type": "image/jpg"
}`

`curl -X POST "https://API_ID.execute-api.us-east-1.amazonaws.com/dev/upload-url" \
-H "Content-Type: application/json" \
-d '{
  "file_name": "image-test.png",
  "content_type": "image/png"
}`


I performed separate requests for JPEG and PNG images to verify that the Lambda function correctly handled both supported image formats

![ImageJPGTestUploadandPresignedURL](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/media-upload-jpg-test-image.png)

![ImagePNGTestUploadandPresignedURL](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/media-upload-png-test-image.png)


**Presigned URL Generation Testing**

After receiving each API request, API Gateway invoked `GeneratePresignedURLLambda`. The Lambda function processed the submitted image metadata, validated the supported content type, and generated a temporary presigned S3 PUT URL for the requested object.

*The generated URLs provided temporary authorization to upload the corresponding images directly to the configured S3 bucket without exposing AWS access credentials to the client. The URLs were configured with a five-minute expiration period*

*This confirmed that the API integration and presigned URL generation mechanism were functioning correctly. It also confirmed that the architecture could dynamically generate temporary upload authorization for supported image formats before allowing the client to upload images directly to Amazon S3.*

![GeneratePresignedURLJPGLambdaExecution](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/generatepresignedurl-lambda-execution.png)


![GeneratePresignedURLPNGLambdaExecution](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/generate-presignedurl-png-lambda-execution.png)


**Amazon S3 Image Upload Validation**

Using the generated presigned PUT URLs, I uploaded the JPEG and PNG test images directly to the `nexora-media-intake-mosun-o S3` bucket using the following command:

`curl -X PUT "PRESIGNED_URL" \
-H "Content-Type: image/jpeg" \
--upload-file ~/Downloads/image-test.jpg`

*PNG image upload*

`curl -X PUT "PRESIGNED_URL" \
-H "Content-Type: image/png" \
--upload-file ~/Downloads/image-test.png`

The uploads used HTTP PUT requests with the corresponding image content types

*Both image formats were successfully transferred to Amazon S3 using their respective presigned URLs. This validated the direct client-to-S3 upload mechanism and confirmed that the uploaded objects were available for downstream processing*

![S3JPGImageUpload](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/jpg-s3-image-successful-upload.png)


![S3PNGImageUpload](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/png-s3-image-successful-upload.png)


**Automatic Image Processing and Inspection**

After uploading the JPEG and PNG images, I inspected the CloudWatch log groups for `ProcessImageLambda` to verify that the S3 upload events triggered the function.

The Lambda function performed two image inspection operations using Amazon Rekognition:

- `DetectLabels`: Identifies objects, scenes, and visual elements present in the uploaded image.
- `DetectModerationLabels`: Identifies potentially inappropriate or restricted visual content.

*The function evaluated the moderation findings against the configured moderation threshold and determined the inspection outcome*

![ProcessImageLambdaJPGS3Trigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/processimage-lambda-jpeg-execution.png)

![ProcessImageLambdaPNGS3Trigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/processimage-lambda-png-execution.png)


Both uploaded images automatically triggered `ProcessImageLambda` function. Amazon Rekognition successfully inspected the images, and the processing logic classified both as APPROVED.

This validated the event-driven integration between Amazon S3, AWS Lambda, and Amazon Rekognition without requiring a separate manual invocation of the image-processing function.

**DynamoDB Image Inspection Record Validation**

After the image inspection executions, I inspected the corresponding DynamoDB records to confirm that the processing results had been written successfully.

I checked the records associated with the uploaded JPEG and PNG objects to verify their inspection status and stored image-processing information.

*The successful DynamoDB writes confirmed that the image-processing workflow persisted the inspection results after completing the Rekognition operations*

*This also provided a record of the uploaded images and their moderation outcomes for subsequent application-level processing and operational tracking*


![DynamodbJPGImageRecord](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/dynamodb-approved-jpg-image-record.png)


![DynamodbPNGImageRecord](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/dynamodb-approved-png-image-record.png)


**Image Content Moderation and Flagging Validation**

I conducted an additional moderation test to validate that the image-processing pipeline could identify potentially inappropriate image content and classify an image as `FLAGGED` rather than `APPROVED`.

*This test verified that the moderation functionality was not simply accepting every successfully uploaded image*


![ImageModerationTestUploadandPresignedURL](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/moderation-jpeg-test-image.png)


**Moderation test image and presigned URL generation**


After `GeneratePresignedURLLambda` generated the presigned PUT URL, I uploaded the test image to the configured S3 bucket.

![ModerationPresignedURLLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/generate-presignedurl-moderation-image-lambda-execution.png)

**Moderation image successfully uploaded to S3**

The successful S3 upload automatically triggered `ProcessImageLambda`, which invoked Amazon Rekognition to inspect the image and identify moderation labels.

![S3ModerationImageUpload](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/moderation-s3-image-successful-upload.png)


The Lambda function evaluated the moderation findings against the configured moderation threshold and assigned the appropriate processing status.

**`ProcessImageLambda` moderation inspection and FLAGGED outcome**

The moderation test successfully demonstrated that the architecture could identify potentially inappropriate image content and assign a FLAGGED status based on the configured moderation logic.

![ModerationProcessImageInspection](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/processimage-lambda-moderation-image-flagged.png)


**DynamoDB flagged image inspection record**

The inspection result was also successfully persisted in DynamoDB, providing a record of the flagged image for subsequent review or handling.

This validated the content moderation component of the media upload pipeline and demonstrated that successful file uploads did not automatically translate into image approval.

![DynamoDBImageFlaggedRecord](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/dynamodb-flagged-moderation-image-record.png)


**Unsupported Image Format Validation**

I submitted an upload request containing an unsupported PDF file type instead of the permitted JPEG or PNG content types.

I inspected the API response to verify that the request was rejected by the upload validation logic.

The test confirmed that the upload endpoint enforced the supported file type restrictions and prevented unsupported formats from proceeding through the presigned URL generation workflow.

This reduced the risk of accepting unintended file types into the media intake pipeline.

*The unsupported PDF format was rejected, and the API did not authorize the upload*

![UnsupportedImageUpload](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/unsupported-format-pdf-image-test.png)



### Operational Outcome

The media upload end-to-end testing successfully validated the integration of the major components within the Nexora Commerce image upload and inspection architecture.

*This demonstrated that the Nexora Commerce media upload pipeline could securely authorize image uploads, automatically inspect uploaded content, distinguish between approved and flagged images, and persist inspection results for subsequent application-level processing.*

The tests demonstrated that:

- API Gateway successfully invoked `GeneratePresignedURLLambda` to generate temporary S3 presigned PUT URLs.

- Supported JPEG and PNG images were successfully uploaded to Amazon S3.

- S3 event notifications automatically triggered `ProcessImageLambda` after successful uploads.

- Amazon Rekognition successfully performed image label detection and content moderation.

- Images without moderation findings exceeding the configured threshold received an APPROVED status.

- The moderation test image received a FLAGGED status based on the inspection results.

- Image inspection results were successfully persisted in DynamoDB.

- Unsupported image formats were rejected by the upload validation logic.


By implementing and validating this event-driven workflow, I demonstrated how AWS managed services can be integrated to provide an automated, scalable, and security-conscious media processing solution.