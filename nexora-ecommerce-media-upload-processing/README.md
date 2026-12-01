## Nexora's Media Upload and Intelligent Image Processing Pipeline

*This section documents the architectural design, AWS service selection, provisioning, and implementation of Nexora Commerce's media upload and image inspection infrastructure.*

I designed the media upload infrastructure around a **serverless, event-driven processing pattern** to separate image ingestion from downstream inspection. This ensures that uploading an image does not depend on the time required to inspect, classify, and moderate its content.

The architecture separates the workflow into two stages: **image ingestion**, which handles securely receiving and storing uploaded images, and **downstream inspection**, which analyzes stored images asynchronously after successful uploads.

I adopted this architecture to avoid routing image files through the application backend for processing, reduce backend processing overhead, and enable automated image inspection without blocking the upload request.

### Image Ingestion: Receiving and Storing Uploaded Images

Image ingestion is the first stage of the workflow. Its responsibility is to securely receive images from the frontend and store them in the Amazon S3 intake bucket.

I implemented a presigned URL upload mechanism using Amazon API Gateway and `GeneratePresignedURLLambda`. When the frontend requests an upload URL, API Gateway invokes the Lambda function, which generates a time-limited Amazon S3 presigned URL for the requested image type.

The frontend then uses this URL to upload the image directly to the S3 intake bucket, under the `uploads/` prefix, without routing the actual file data through API Gateway or Lambda.

I selected presigned URLs to provide controlled, temporary upload access without exposing AWS credentials to the frontend. This also reduces backend processing overhead and avoids using API Gateway and Lambda to handle image file transfers.

Following a successful upload, Amazon S3 event notifications initiate the downstream inspection workflow asynchronously. This allows image ingestion to complete independently of the time required for image analysis.

### Downstream Inspection: Analyzing and Moderating Uploaded Images

I implemented a separate, event-driven image inspection workflow using Amazon S3 event notifications to trigger `ProcessImageLambda` following successful object creation in the intake bucket.

The function processes the uploaded image using Amazon Rekognition's `DetectModerationLabels` and `DetectLabels` operations.

I selected these operations to implement two inspection capabilities:

- **Content moderation:** `DetectModerationLabels` identifies potentially inappropriate or unsafe image content and returns moderation labels with confidence scores.
- **Image classification:** `DetectLabels` identifies objects, scenes, and other visual elements present in the uploaded image.

The function evaluates the moderation findings against a configurable moderation threshold of 75 to determine the image's inspection outcome. Based on the results, the image is assigned an `APPROVED` or `FLAGGED` status.

I persist the inspection results, detected labels, moderation findings, and processing status in Amazon DynamoDB to maintain an inspection record for each uploaded image.

I also use Amazon CloudWatch Logs to capture Lambda execution information, processing outcomes, and errors, providing visibility into the image inspection workflow.

By separating image ingestion from downstream inspection, I enabled asynchronous processing, independent workload execution, and automated image moderation without delaying the frontend upload experience.


## AWS Services and Architectural Decisions

I selected and integrated the following AWS services to implement the media upload and intelligent image inspection infrastructure.

I used **Amazon CloudFront** to distribute the Nexora frontend application and **Amazon API Gateway** to expose the `POST /upload-url` endpoint for upload authorization requests.

I configured the API endpoint to invoke `GeneratePresignedURLLambda`, which validates upload metadata, restricts supported image formats to JPEG and PNG, and generates time-limited Amazon S3 presigned URLs. 

This integration allows the frontend to obtain temporary upload authorization and transfer image files directly to S3 without exposing AWS credentials or routing image binaries through API Gateway and Lambda.

I selected **Amazon S3** as the media storage layer because its managed object storage architecture provides durable and scalable storage without requiring infrastructure provisioning or maintenance.

I provisioned a dedicated intake bucket, `nexora-media-intake-mosun-o`, with an `uploads/` prefix for storing incoming image objects. I also configured S3 `ObjectCreated` event notifications to initiate downstream image inspection automatically following successful uploads.

I adopted **AWS Lambda** as the serverless compute layer for executing upload authorization and image inspection logic.

I separated these responsibilities into two functions:

- `GeneratePresignedURLLambda`: Validates upload metadata and generates time-limited S3 presigned URLs.
- `ProcessImageLambda`: Retrieves uploaded images, initiates Rekognition analysis, evaluates moderation findings, and persists inspection results.

I selected Lambda because its event-driven execution model integrates directly with API Gateway and S3 event notifications, allowing each function to execute independently in response to application requests and object uploads without maintaining continuously running compute infrastructure.

I integrated **Amazon Rekognition** into `ProcessImageLambda` to automate image classification and content moderation.

I used the `DetectLabels` operation to identify objects, scenes, and other visual elements within uploaded images, and `DetectModerationLabels` to identify potentially inappropriate content.

I implemented a configurable moderation threshold of using the Lambda environment variable `MODERATION_THRESHOLD`. This allows the processing function to evaluate moderation confidence scores and determine whether an uploaded image should be assigned an `APPROVED` or `FLAGGED` status.

I selected **Amazon DynamoDB** as the persistence layer for storing image inspection records, including image metadata, detected labels, moderation findings, and processing outcomes. Its managed, serverless architecture and key-based data access model make it suitable for storing and retrieving individual image inspection records without provisioning or maintaining database servers.

I configured **AWS IAM execution roles and permissions** to control access between the Lambda functions and their respective AWS services, and also assigned function-specific permissions following the principle of least privilege, ensuring that each Lambda function receives only the permissions required to perform its designated responsibilities.

I integrated **Amazon CloudWatch** to capture Lambda execution logs and provide visibility into the upload authorization and image inspection workflows. CloudWatch Logs supports execution monitoring, processing verification, error investigation, and troubleshooting across the media upload infrastructure.


## Service Implementation, Integration Configurations, and IAM Permissions


### Deploying and Configuring API Gateway for Media Upload and Image Processing

I provisioned an Amazon API Gateway REST API `NexoraCommerceAPI` to expose the media upload authorization endpoint and provide an integration layer between the frontend application and `GeneratePresignedURLLambda`, and also configured a `/upload-url` resource with separate **POST** and **OPTIONS** methods to handle upload authorization requests and Cross-Origin Resource Sharing (CORS) preflight requests.

#### Configurations and Integration Settings

*API Configuration*

| **Configuration** | **Value** | 
| ------- | -------- | 
| API type | REST API | 
| API name | `NexoraCommerceAPI` | 
| Endpoint type | Regional | 
| Deployment stage | `dev` | 

![Nexora-Ecommerce-API-GAteway](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/api-gateway/api-gateway-post-option-methods.png)


*POST Method Configuration: this handles upload authorization requests and integrates with `GeneratePresignedURLLambda`* 

| **Configuration** | **Value** | 
| ------- | -------- | 
| Resource path | `/upload-url` |
| HTTP method | POST | 
| Integration type | Lambda proxy integration | 
| Integrated Lambda | `GeneratePresignedURLLambda` | 
| Authorization | NONE | 
| Request content type | application/json | 
| Supported image formats | JPEG and PNG | 
| Presigned URL expiry | 5 minutes

![API-GATEWAY-POST-METHOD](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/api-gateway/api-gateway-post-method.png)

*OPTIONS Method Configuration (CORS): this handles CORS preflight requests, allowing the CloudFront frontend to communicate with the API endpoint.*

| **Configuration** | **Value** |
| ------- | ------ | 
| Resource path | `/upload-url` | 
| HTTP method | OPTIONS | 
| Integration type | Mock integration | 
| Authorization | NONE | 
| Access-Control-Allow-Origin | 'https://d1oedsop0wdy6a.cloudfront.net' | 
| Access-Control-Allow-Methods | `OPTIONS,POST` | 
| Access-Control-Allow-Headers | Content-Type | 

![API-GATEWAY-OPTIONS-METHOD](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/api-gateway/api-gateway-options-method.png)


**API Deployment and Stage:** Deploy API -> Deployment stage: `dev`

![API-GATEWAY-STAGES](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/api-gateway/api-gateway-stages.png)


**How the Integration Works**

*The API integration enables the frontend to obtain temporary upload authorization without exposing AWS credentials or transmitting image binaries through API Gateway.*

- The frontend sends a `POST /upload-url` request to the API endpoint, containing the image filename and content type.

- API Gateway receives the HTTP request and uses its configured Lambda integration to invoke `GeneratePresignedURLLambda`.

- `GeneratePresignedURLLambda` processes the request, generates a presigned Amazon S3 PUT URL with a five-minute expiration, and returns the presigned URL and corresponding S3 object key to the frontend.

- The frontend uses the returned presigned URL to upload the image directly to the S3 intake bucket, `nexora-media-intake-mosun-o`, under the `uploads/` prefix. This direct upload approach keeps image binaries outside the API Gateway and Lambda request-processing path.

- Once S3 successfully receives the image, an S3 `ObjectCreated` event notification triggers `ProcessImageLambda`, initiating the image inspection and moderation workflow using Amazon Rekognition.


**Lambda Resource-Based Policy**: authorizes API Gateway to invoke `GeneratePresignedURLLambda`

[GeneratePresignedURL-Lambda-Resource-Based-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/generate-presigned-url-lambda-resource-based-policy.json)



### Deploying and Configuring the GeneratePresignedURLLambda Function

I provisioned `GeneratePresignedURLLambda` to generate temporary Amazon S3 presigned URLs, enabling secure image uploads from the Nexora frontend application.

The function receives image metadata through the `POST /upload-url` endpoint exposed by `NexoraCommerceAPI`. It validates the requested filename and content type, generates a presigned S3 PUT URL, and returns the upload URL and corresponding S3 object key to the frontend.

[Generate-PresignedURL-Lambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/generate-presigned-url-lambda.py)

**Lambda Function Provisioning and Configuration**

| **Configuration** | **Value** | 
| ----- | ------ | 
| Function name | `GeneratePresignedURLLambda` | 
| Runtime | Python 3.14 | 
| Architecture | x86_64 | 
| Handler | lambda_function.lambda_handler | 
| Execution role | `NexoraPresignedURLRole` | 

![Generate-PresignedURL-Lambda-Function-Overview](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/generate-presigned-url-lambda-function-overview.png)


**Environment Variables**: 

*This specifies the destination S3 bucket for image uploads*

| **Variable** | **Value** | 
| ------- | ------- | 
| UPLOAD_BUCKET | `nexora-media-intake-mosun-o` | 
| UPLOAD_PREFIX | uploads/

![Generate-Presigned-URLLambda-Environment-Variable](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/presigned-url-lambda-environment-variable.png)

**Lambda Integration Settings** : 

*The integration allows API Gateway to invoke the Lambda function synchronously whenever the frontend requests an upload URL*

| **Configuration** | **Value** |
| ------- | ------- | 
| API | `NexoraCommerceAPI` | 
| API type | REST API | 
| Resource path | `/upload-url` |
| HTTP method | `POST` | 
| Integration type | AWS Lambda | 
| Integration method | `POST` | 
| Lambda proxy integration | Enabled |
| AWS Region | us-east-1 | 
| Lambda function | `GeneratePresignedURLLambda` | 
| Invocation permission | Lambda resource-based permission |
| Authorization | NONE | 


![Generate-PresignedURL-Lambda-APIGateway-Trigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/generate-presigned-url-lambda-api-gateway-trigger.png)


**IAM Execution Role and Permissions**

`NexoraPresignedURLRole` is the  IAM execution role assumed by `GeneratePresignedURLLambda` to provide the AWS permissions required by the function to generate presigned S3 upload URLs and write execution logs to Amazon CloudWatch.

![Nexora-Presigned-URL-Role](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-roles/nexora-presigned-url-role.png)

![Generate-Presigned-URL-Lambda-Permissions](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/generate-presigned-url-lambda-permissions.png)


*The role has the following policies:*

`AWSLambdaBasicExecutionRole` (AWS managed): Allows the Lambda function to create and write execution logs to Amazon CloudWatch Logs.

`NexoraS3PresignedUploadPolicy` (Customer managed): this grants the Lambda execution role permission to perform the S3 `PutObject` operation on the designated media upload location.The policy restricts access to the `uploads/` prefix within the Nexora media intake bucket:

[Nexora-S3-Presigned-Upload-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/media-presigned-url-inline-policy.json)



## Deploying and Configuring the Media Intake S3 Bucket

I provisioned an Amazon S3 bucket, `nexora-media-intake-mosun-o` to serve as the media intake storage location for Nexora Commerce's image upload and processing workflow. I selected Amazon S3 because it provides durable, scalable object storage and integrates directly with AWS Lambda and Amazon Rekognition. The bucket receives image files uploaded from the frontend using presigned PUT URLs generated by `GeneratePresignedURLLambda`.

I designated the `uploads/` prefix as the storage location for incoming images. This prefix also serves as the filtering criteria for S3 event notifications, ensuring that image uploads to the designated location trigger the downstream image processing workflow.


**S3 Bucket Provisioning and Configuration Settings**


| **Configuration** | **Value** | 
| ------- | ------ | 
| Bucket name | `nexora-media-intake-mosun-o` | 
| AWS Region | us-east-1 |
| Bucket purpose | Product image intake and processing |
| Object storage prefix | `uploads/` | 
| Upload method | Presigned S3 PUT URL | 
| Upload URL generator | `GeneratePresignedURLLambda` |
| Image formats	| JPEG and PNG |
| Processing trigger | S3 `ObjectCreated` event |
| Event destination | `ProcessImageLambda` | 
| Block Public Access | Enabled |  
| Object Ownership | Bucket owner enforced |
| Static website hosting | Disabled | 


![Nexora-MediaIntake-S3-Bucket](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-S3-bucket/nexora-media-intake-S3-bucket.png)



**S3 CORS Configuration**

| **Configuration** | **Value** | 
| ------ | ----- | 
| Allowed methods | PUT | 
| Allowed headers | Content-Type | 
| Allowed origins | CloudFront frontend origin | 
| Expose headers | ETag | 

```[
    {
        "AllowedHeaders": [
            "Content-Type"
        ],
        "AllowedMethods": [
            "PUT"
        ],
        "AllowedOrigins": [
            "https://<CloudFront URL>",
            "http://<localhost url>"
        ],
        "ExposeHeaders": [
            "ETag"
        ],
        "MaxAgeSeconds": 3000
    }
]
```



**S3 Bucket Event Notifications**

*I configured Amazon S3 event notifications to invoke `ProcessImageLambda` whenever a supported image is uploaded and I implemented two separate event notifications to handle JPEG and PNG files*

*Event notification 1: JPEG uploads*

| **Configuration** | **Value** |
| ---------- | ------- | 
| Event notification name | `NexoraImageUploadEvent` | 
| Event type | All object create events `s3:ObjectCreated:*` | 
| Prefix | `uploads/` | 
| Suffix | .jpg | 
| Destination type | Lambda function | 
| Destination | `ProcessImageLambda` | 

*Event notification 2: PNG uploads*

| **Configuration** | **Value** |
| ---------- | ------- | 
| Event notification name | `NexoraImageUploadEvent-PNG` | 
| Event type | All object create events `s3:ObjectCreated:*` | 
| Prefix | `uploads/` | 
| Suffix | .png | 
| Destination type | Lambda function | 
| Destination | `ProcessImageLambda` | 

![S3-Bucket-JPG-PNG-Event-Notifications](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-S3-bucket/nexora-image-upload-s3-event-notifications.png)


**Lambda Resource-Based Permission for S3 Invocation**

*I configured a resource-based permission on `ProcessImageLambda` to authorize S3 to invoke the function when a qualifying object creation event occurs in the Nexora media intake bucket*

[S3-ProcessImage-Lambda-Resource-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/s3-process-image-lambda-resource-based-policy.json)


**S3 Bucket Integration with the Media Upload Workflow**

I integrated the S3 intake bucket with both the presigned URL generation and image processing components to establish an event-driven image upload workflow.

The integration operates as follows:

- The frontend sends a `POST /upload-url` request to `NexoraCommerceAPI`, which invokes `GeneratePresignedURLLambda` through its configured Lambda integration.
- `GeneratePresignedURLLambda` generates a temporary presigned S3 PUT URL and returns it, together with the corresponding S3 object key, to the frontend.
- The frontend uses the presigned URL to upload the image directly to `nexora-media-intake-mosun-o` under the `uploads/` prefix.
- S3 receives and stores the uploaded image.
- S3 evaluates the object creation event against the configured notification filters for JPEG and PNG files.
- The matching event notification invokes `ProcessImageLambda`.
- `ProcessImageLambda` retrieves the uploaded image from S3 and uses Amazon Rekognition to perform image label detection and content moderation.
- The processing function records the inspection results and processing status in `NexoraCommerceDB`.

*This integration separates image storage from image processing, allowing S3 to initiate downstream processing automatically whenever a qualifying image is uploaded*

![ProcessImage-Lambda-Function-S3-Trigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/process-image-lambda-function-s3-triggers.png)



## Deploying and Configuring the ProcessImageLambda Function

I provisioned the `ProcessImageLambda` to handle the automated inspection and moderation of images uploaded to the Nexora S3 media intake bucket.

The function is triggered by S3 object creation events and uses Amazon Rekognition to inspect uploaded images, identify visual labels, and detect potentially inappropriate content.

Based on the moderation results and the configured confidence threshold, the function determines whether an image should be approved or flagged. It then stores the inspection results and processing status in Amazon DynamoDB.

[ProcessImageLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/process-image-lambda.py)


**Function Creation and Runtime Configuration**

| **Settings** | **Value** |
|---|---|
| Function name | `ProcessImageLambda` |
| Runtime | Python 3.14 | 
| Architecture | x86_64 | 
| Handler | lambda_function.lambda_handler | 
| Execution role | `NexoraImageProcessingRole` | 

![ProcessImageLambdaFunctionOverview](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/process-image-lambda-function-overview.png)


**Environment Variables**

*The function reads these values during execution and uses them when processing uploaded images*

| **Variable** | **Value** | 
|---|---| 
| `TABLE_NAME` | `NexoraCommerceDB` | 
| `MODERATION_THRESHOLD` | `75` |

![ProcessImageLambdaFunctionEnvironmentVariable](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/process-image-lambda-function-environment-variable.png)


**IAM Execution Role and Permissions**

I assigned the `NexoraImageProcessingRole` execution role to `ProcessImageLambda` to control its access to the AWS resources required for image inspection and processing. The role's trust relationship allows the AWS Lambda service (lambda.amazonaws.com) to assume the role and obtain temporary credentials during function execution.

![ProcessImage-Lambda-Role](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-roles/process-image-lambda-role.png)


![ProcessImage-Lambda-Role-Permission](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-lambda-functions/process-image-lambda-permissions.png)


*The role uses the following permissions policies:*

`AWSLambdaBasicExecutionRole` (AWS managed policy):** Provides the permissions required to create CloudWatch log groups and log streams and publish function execution logs to Amazon CloudWatch Logs.


`NexoraImageProcessingPolicy` (Customer Inline policy): Grants the function permissions to retrieve uploaded images from the S3 media intake bucket and invoke the required Amazon Rekognition image-analysis operations.

[ImageProcessing-Permissions-Inline-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/image-processing-permissions-inline-policy.json)


`ProcessImageLambdaAccessPolicy` (Customer Inline policy): Grants the function the required Amazon DynamoDB permissions to store or update image inspection records in the `NexoraCommerceDB` table.

[ProcessImage-Lambda-Dynamodb-Inline-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/process-image-lambda-dynamodb-inline-policy.json)


**Lambda Resource-Based Invocation Permission**

*In addition to the execution role, I configured a resource-based permission on `ProcessImageLambda` to allow S3 to invoke the function. The permission authorizes the S3 service principal `(s3.amazonaws.com)` to perform the `lambda:InvokeFunction` action.

[ProcessImage-Lambda-Resource-Based-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-iam-policies/process-image-lambda-resource-based-policy.json)


**Lambda Implementation and Image Processing Logic**

*I implemented the image inspection logic using Python and Boto3 to integrate `ProcessImageLambda` with Amazon S3, Amazon Rekognition and Amazon DynamoDB. The processing workflow performs the following operations:*

- Receives the S3 object creation event containing the uploaded object's bucket name and object key.

- Extracts the S3 bucket and object key from the event payload.

- Retrieves the uploaded image from S3 using the object's key.

- Calls Amazon Rekognition `DetectLabels` to identify objects and visual elements within the image.

- Calls Amazon Rekognition `DetectModerationLabels` to identify potentially inappropriate content and retrieve moderation confidence scores.

- Evaluates the moderation findings against the configured `MODERATION_THRESHOLD` of `75`.

- Determines the image processing status based on the moderation results.

- Stores the inspection results and processing status in the configured DynamoDB table.

*The function uses the moderation results to distinguish between approved and flagged images, allowing the application to maintain inspection records for subsequent review*



### Service Integration Testing and Validation (using cURL)

I tested the function by uploading different image files to the Nexora media intake bucket and verifying the inspection results stored in DynamoDB.

The tests included:

- **Normal image:** The function successfully identified image labels and returned an `APPROVED` status with no moderation findings.
- **Moderation test image:** The function identified moderation findings and returned a `FLAGGED` status.

The tests confirmed that the S3 event integration, Rekognition image inspection and DynamoDB result storage were working as expected.

[media-upload-processing-backend-testing-and-validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation)
