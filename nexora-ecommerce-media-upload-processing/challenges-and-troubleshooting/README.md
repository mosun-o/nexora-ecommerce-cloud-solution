## Challenges and Troubleshooting

During the implementation and integration of the media upload and inspection workflow, I encountered several issues involving IAM permissions, frontend-backend request compatibility, S3 object access, and Amazon Rekognition integration.

I investigated these issues by reviewing Lambda execution logs, inspecting incoming API requests, examining IAM execution-role policies, and validating the affected AWS service integrations.

### Lambda-to-AWS Service IAM Permission Issues

During backend service integration, some Lambda functions initially encountered permission-related issues when accessing their designated AWS resources.

The affected integrations involved S3 object uploads, S3 image retrieval, and Amazon Rekognition image analysis.

**Troubleshooting and Investigation**

I approached the permission issues by identifying the affected Lambda function and the AWS operation it was attempting to perform.

My investigation involved:

- Reviewing the affected Lambda function's Amazon CloudWatch log group to identify execution failures and permission-related error messages.
- Identifying the AWS API operation associated with the failure, including S3 object operations and Rekognition image analysis.
- Inspecting the Lambda execution role in IAM, including attached AWS-managed policies, customer-managed policies, and inline policies.
- Reviewing the permitted IAM actions and resource ARNs to identify missing permissions or incorrectly scoped resources.
- Comparing the required service operations against the permissions granted to the execution role.
- Updating the relevant IAM policies and retesting the affected operations.

**Affected Lambda Functions and Required Permissions**

| **Lambda function** | **Execution role** | **Required IAM action** | **Purpose** |
|---|---|---|---|
| `GeneratePresignedURLLambda` | `NexoraPresignedURLRole` | `s3:PutObject` | Authorizes presigned upload operations for the designated S3 prefix |
| `ProcessImageLambda` | Image-processing execution role | `s3:GetObject` | Allows access to uploaded image objects |
| `ProcessImageLambda` | Image-processing execution role | `rekognition:DetectModerationLabels` | Performs image moderation analysis |
| `ProcessImageLambda` | Image-processing execution role | `rekognition:DetectLabels` | Identifies objects and visual elements in uploaded images |

**Resolution**

I updated the relevant Lambda execution-role policies to grant the required permissions while restricting access to the designated S3 resources where supported.

For `GeneratePresignedURLLambda`, I created an inline IAM policy named `NexoraS3UploadPermission`.

| Configuration | Value |
|---|---|
| IAM role | `NexoraPresignedURLRole` |
| Policy name | `NexoraS3UploadPermission` |
| IAM action | `s3:PutObject` |
| Resource ARN | `arn:aws:s3:::nexora-media-intake-mosun-o/uploads/*` |

For `ProcessImageLambda`, I reviewed the S3 object-read permissions and Rekognition permissions required for image inspection.

**Validation and Outcome**

I retested the affected Lambda operations and reviewed their CloudWatch execution logs to confirm successful service access.

This resolved the identified IAM permission issues and established the required access between the Lambda functions, S3, and Amazon Rekognition.


### S3 Presigned URL Generation and Frontend Request Configuration

During frontend-to-backend integration, I encountered two separate issues affecting the media upload process: insufficient S3 upload permissions and incorrect frontend request parameter names.

#### Missing S3 PutObject Permission

The `GeneratePresignedURLLambda` function initially lacked the required `s3:PutObject` permission on its execution role, preventing the successful generation of an authorized presigned upload URL for the designated S3 location.

**Investigation and Resolution**

I inspected the `NexoraPresignedURLRole` execution role and reviewed its IAM policies to identify the missing S3 permission.

I created the `NexoraS3UploadPermission` inline policy with the following configuration:

- **Action:** `s3:PutObject`
- **Resource:** `arn:aws:s3:::nexora-media-intake-mosun-o/uploads/*`

This restricted the upload permission to objects within the designated `uploads/` prefix.

#### Incorrect Frontend Request Parameter Names

During frontend integration, the `/upload-url` API initially returned an unsupported file type validation error.

I investigated the request payload and identified a mismatch between the parameter names submitted by the frontend and those expected by the backend Lambda function.

The frontend initially submitted:

- `fileName`
- `fileType`

However, the Lambda function expected:

- `file_name`
- `content_type`

**Resolution**

I corrected the frontend request configuration to match the parameter names expected by the backend implementation.

The corrected API request was:

```bash
curl -X POST "https://8sewcl69m1.execute-api.us-east-1.amazonaws.com/dev/upload-url" \
-H "Content-Type: application/json" \
-d '{
  "file_name": "product-iphone.jpg",
  "content_type": "image/jpeg"
}'
```

I also ensured that the Lambda function validated the supported MIME types (`image/jpeg` and `image/png`) and generated presigned PUT URLs with the corresponding content type and a 300-second expiration period.

**Validation**

After correcting the IAM permission and frontend request payload, I repeated the API request and confirmed that:

- API Gateway successfully invoked `GeneratePresignedURLLambda`.
- The Lambda function generated and returned a valid presigned S3 PUT URL.
- The generated URL included the expected upload parameters.
- The image was successfully uploaded directly to the S3 bucket under the `uploads/` prefix.

**Operational Outcome**

Resolved the S3 upload authorization and frontend-backend request compatibility issues, enabling secure presigned URL generation and direct browser-to-S3 image uploads without exposing AWS credentials in the frontend.


### S3 Object Access and Amazon Rekognition Integration

During integration of Amazon Rekognition with `ProcessImageLambda`, I encountered an `InvalidS3ObjectException` when the function attempted to execute the `DetectModerationLabels` operation.

The image-processing workflow depended on Rekognition accessing the uploaded image stored in the S3 media intake bucket. The exception required investigation of the S3 object reference, object availability, Region configuration, and access permissions.

**Troubleshooting and Investigation**

I reviewed the `ProcessImageLambda` CloudWatch Logs to identify the failed Rekognition operation and examine the exception returned.

I investigated the following areas:

- Verified that the uploaded image existed in the expected S3 bucket.
- Checked that the bucket name and object key referenced the correct image under the `uploads/` prefix.
- Reviewed the AWS Region configuration to ensure the S3 object and Rekognition operation were correctly aligned.
- Inspected the image-processing Lambda execution role to verify the required `s3:GetObject` permission.
- Reviewed the Rekognition permissions required for moderation and label detection.
- Examined the S3 object reference passed to the Rekognition API operations.

**Resolution**

I reviewed and corrected the image-processing execution-role permissions and verified the S3 bucket and object-key references used by the function.

The required IAM permissions included:

| **IAM action** | **Purpose** | **Resource** |
|---|---|---|
| `s3:GetObject` | Access uploaded image objects | `arn:aws:s3:::nexora-media-intake-mosun-o/uploads/*` |
| `rekognition:DetectModerationLabels` | Perform image moderation | `*` |
| `rekognition:DetectLabels` | Perform image label detection | `*` |

The Rekognition actions were granted using the required resource scope supported by the service.

I also verified that the image-processing function referenced the correct uploaded S3 object when invoking the Rekognition operations.

**Validation**

I retested the image-processing workflow using uploaded JPEG and PNG images.

I verified the Lambda execution through CloudWatch Logs and confirmed that Amazon Rekognition successfully performed the configured moderation and label detection operations.

The tests produced both `APPROVED` and `FLAGGED` inspection outcomes, which were successfully persisted in DynamoDB.

**Operational Outcome**

Resolved the S3 object access and Rekognition integration issues, enabling the automated image inspection pipeline to retrieve uploaded images, perform moderation and label detection, and persist inspection results in DynamoDB.