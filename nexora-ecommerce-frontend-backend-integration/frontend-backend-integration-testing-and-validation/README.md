## Frontend Integration Testing and Validation

After completing the backend configuration, service integration, and individual component testing, I performed end-to-end frontend integration testing to validate the communication between the Nexora Commerce web application and its backend AWS infrastructure.

I hosted the frontend application in Amazon S3 and distributed it through Amazon CloudFront. I used the CloudFront distribution URL to access the application and submit orders and product images through the frontend interface.

The objective was to verify that frontend requests were correctly routed to the backend APIs, the appropriate Lambda functions were invoked, and the downstream AWS services processed and persisted the submitted data as expected.

I validated the two application workflows independently:

**Order Ingestion and Processing**: Validated frontend order submission, API Gateway integration, Lambda execution, DynamoDB persistence, SNS event publication, SQS message consumption, and downstream worker execution.

**Media Upload and Inspection**: Validated frontend image submission, presigned URL generation, direct S3 upload, S3 event notification, image processing through Amazon Rekognition, and inspection record persistence in DynamoDB.

### Order Ingestion and Processing Through the CloudFront-Hosted Application

I accessed the Nexora Commerce frontend through its CloudFront distribution and submitted a test order using the application interface.

**Successful Order Submission**

I submitted an order through the frontend using customer details and order amount. The frontend successfully submitted the request to the API Gateway POST `/orders` endpoint, which invoked the `OrderIngestionLambda` function.

The application returned a successful submission response containing the generated order ID:

Order ID: ORD-0316298C4810

Submission result: Order submitted successfully! 

![frontend-order-submission](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/frontend-order-submission-with-customer-id.png)

![ORD-0316298C4810-created](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/order-received-with-ORD-0316298C4810.png)



**OrderIngestionLambda Execution and SNS Event Publication**

Following the frontend submission, I verified the execution of `OrderIngestionLambda` through Amazon CloudWatch Logs.

The Lambda function successfully processed the incoming API Gateway request, validated the submitted order details, generated the order ID, and persisted the order record in the `NexoraCommerceDB` DynamoDB table.

After successfully writing the order record, the function published an order event to the `NexoraOrderEvents` SNS topic.

*The successful execution confirmed that the frontend request reached the backend processing function and that the initial database persistence and event publication operations were completed*


![ORD-0316298C4810OrderingestionExecution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-orderingestion-lamba-execution.png)



**Order Persistence in DynamoDB**

I inspected the `NexoraCommerceDB` DynamoDB table to verify that the submitted order was successfully persisted. I located the record using the generated order ID, **ORD-0316298C4810**

*The presence of the order record confirmed that the initial database write operation was successful and that the submitted order was available for subsequent processing*



![ORD-0316298C4810-persisted-in-dynamodb](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-persisted-in-dynamodb.png)



**`FulfillmentWorkerLambda` Execution**

After the order event was published to SNS, the message was delivered to the subscribed `NexoraFulfillmentQueue` SQS queue.

I verified the execution of `FulfillmentWorkerLambda`, which consumed the order event and updated the corresponding order record in `NexoraCommerceDB`.

The worker successfully transitioned the order status from `PENDING` to `PROCESSING`.

*This confirmed that the SNS-to-SQS event delivery mechanism was functioning and that the fulfillment worker could consume the event and update the original order record in DynamoDB*


![ORD-0316298C4810-fulfillment-lambda-execution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-fulfillment-lambda-execution.png)



**`AnalyticsWorkerLambda` Execution and Analytics Data Persistence**

I verified the execution of `AnalyticsWorkerLambda`, which consumed the order event from the `NexoraAnalyticsQueue` SQS queue.

The function processed the order information and successfully wrote the corresponding analytics record to the `NexoraAnalytics` DynamoDB table.

I inspected the analytics table and confirmed that the record associated with **ORD-0316298C4810** was successfully persisted.

*This validated the independent analytics processing path and confirmed that order events could be consumed and processed without coupling analytics operations to the fulfillment workflow*


![ORD-0316298C4810-analytics-lamba-execution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-analytics-lamba-execution.png)


![ORD-0316298C4810-analytics-dynamodb-record](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-analytics-dynamodb-record.png)


**`NotificationWorkerLambda` Execution**

I also verified the execution of `NotificationWorkerLambda`, which consumed the order event delivered through the `NexoraNotificationQueue` SQS queue.

The function successfully processed the event and recorded the order notification information in Amazon CloudWatch Logs.

*The execution confirmed that the notification processing path was successfully integrated into the event-driven architecture. The notification worker was responsible for processing the notification event; this test did not establish actual email or SMS delivery.*

![ORD-0316298C4810-notification-lambda-execution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/ORD-0316298C4810-notification-lambda-execution.png)


#### Order Management Integration Test Outcome

*The results demonstrated that the order management architecture supported independent, asynchronous downstream processing through an event-driven serverless design*

The frontend integration test successfully validated the complete order ingestion and asynchronous processing workflow.

Starting from the CloudFront-hosted application, the submitted order was received by API Gateway, processed by OrderIngestionLambda, and persisted in DynamoDB. The order event was subsequently published through SNS and delivered to the three subscribed SQS queues.

The fulfillment, analytics, and notification Lambda workers successfully consumed and processed their respective messages.



### Media Upload and Inspection Through the CloudFront-Hosted Application

I performed a separate end-to-end integration test to validate the media upload and inspection workflow through the CloudFront-hosted frontend.

The test verified that the frontend could request a presigned S3 upload URL, upload an image directly to Amazon S3, and trigger the automated image inspection pipeline.

**Successful Image Submission Through the Frontend**

I accessed the application through its CloudFront distribution and selected an image for upload using the frontend interface.

The application successfully initiated the upload workflow and displayed a successful image upload response:

**Image uploaded successfully! S3 Object: uploads/424aca58-99cd-4b86-97c6-397a2f8266de.jpg Image processing is now pending**

![image-upload-via-cloudfront](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/frontend-application-image-upload-via-cloudfront.png)


**`GeneratePresignedURL` Lambda Execution**

When I submitted the image through the frontend, the application first sent a request to the API Gateway POST `/upload-url` endpoint. API Gateway invoked `GeneratePresignedURLLambda`, which processed the upload request and generated a time-limited S3 presigned PUT URL.

The function generated the URL with the required object key and upload parameters, allowing the browser to upload the image directly to the designated S3 bucket without exposing AWS credentials to the frontend.

I verified the Lambda execution through Amazon CloudWatch Logs and confirmed that the presigned URL was successfully generated.

![generatepresignedurl-lamba-execution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/image-424aca58-generatepresignedurl-lamba-execution.png)



**Successful Image Upload to Amazon S3**

After receiving the presigned URL, the frontend used it to perform a direct HTTP PUT request to Amazon S3. The image was successfully uploaded to the `nexora-media-intake-mosun-o` bucket under the `uploads/` prefix.

I inspected the S3 bucket and verified that the uploaded image object was present.

*This confirmed that the presigned URL provided the required upload authorization and that the frontend could transfer the image directly to S3 without routing the image file through API Gateway or Lambda*


![image-424aca58-s3-object-upload](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/image-424aca58-successful-s3-object-upload.png)

**ProcessImageLambda Execution and Image Inspection**

Following successful object creation in the S3 bucket, the configured S3 event notification triggered ProcessImageLambda. The function retrieved the uploaded image and initiated the image inspection workflow using Amazon Rekognition.

It performed two inspection operations:

- `DetectModerationLabels` to identify potentially inappropriate or unsafe image content.

- `DetectLabels` to identify objects and other visual elements within the image.

The function evaluated the moderation findings against the configured moderation threshold and generated the corresponding inspection result.

I verified the Lambda execution through Amazon CloudWatch Logs to confirm that the uploaded image was successfully received and processed.

![image-424aca58-processimage-lambda-execution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/image-424aca58-processimage-lambda-execution.png)


**Image Inspection Record Persisted in DynamoDB**

After processing the uploaded image, `ProcessImageLambda` stored the inspection results in the configured DynamoDB table. I inspected the table and verified that the record associated with the uploaded image was successfully persisted.

*The record provided the inspection outcome and associated processing information, confirming that the image processing workflow had completed its database persistence operation*


![image-424aca58-dynamodb-record](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/image-424aca58-dynamodb-record.png)


#### Media Upload and Inspection Integration Test Outcome

*The results demonstrated that the media processing architecture supported secure, direct-to-S3 uploads and automated, event-driven image inspection without requiring the frontend to handle AWS credentials or route image files through the backend API*

The frontend integration test successfully validated the media upload and inspection workflow from the initial image submission through automated inspection and database persistence.

The CloudFront-hosted application successfully initiated the upload request, API Gateway invoked `GeneratePresignedURLLambda`, and the function generated a temporary S3 upload URL. The frontend used the URL to upload the image directly to the S3 bucket.

The resulting S3 object creation event triggered `ProcessImageLambda,` which invoked Amazon Rekognition to perform image moderation and label detection. The inspection results were subsequently persisted in DynamoDB.