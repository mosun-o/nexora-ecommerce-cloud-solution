## End-to-End Integration Testing and Validation Using cURL

I conducted an end-to-end integration testing and validation of the Nexora Commerce order management workflow to verify that the individual AWS services were correctly integrated and could successfully process customer orders across the entire event-driven architecture.

The testing focused on validating the communication between Amazon API Gateway, AWS Lambda, Amazon DynamoDB, Amazon SNS, Amazon SQS, and the downstream processing Lambda functions.

I divided the testing into two phases:

**Successful downstream order processing:** Validating the complete order submission and processing workflow.

**Simulated processing failure and message recovery**: Validating failure handling, Dead-Letter Queue (DLQ) isolation, CloudWatch alerting, and message recovery through DLQ redrive.


### Successful End-to-End Order Processing

**AWS CLI Environment Configuration**

I used Git Bash on my local machine to execute HTTP requests against the Nexora Commerce API Gateway endpoint using cURL.

AWS CLI was already installed on my machine. I configured the CLI using the aws configure command `aws configure`, providing the required AWS access credentials and default configuration settings.

To verify that the configured credentials could successfully authenticate with AWS, I executed:

`aws sts get-caller-identity`. This returned my authenticated AWS account and IAM identity, confirming that the CLI was correctly configured.

![CLIConfig](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/aws-cli-authenticated-identity.png)


**Submitting a Test Order Through Amazon API Gateway**

- I initiated the end-to-end integration test by submitting a sample customer order through the Nexora Commerce REST API. 

The request included:

- customer_id: Identifies the customer placing the order

- total_amount: Specifies the order amount

Amazon API Gateway received the HTTP POST request and invoked the integrated `OrderIngestionLambda` function. The API returned a successful response containing the generated order ID and its initial status.

**Test order ID: ORD-24D679D0B1FC**

**Initial order status: PENDING**

![APIGatewayTestOrder](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/valid-order-submission-test.png)


**Validating Order Ingestion and Event Publication**

After receiving the API request, `OrderIngestionLambda` executed the order ingestion logic.

The function performed the following operations:

- Extracted and validated the customer ID and order amount from the incoming request.

- Generated a unique order ID.

- Created the order record in the `NexoraCommerceDB` DynamoDB table.

- Published the corresponding order event to the `NexoraOrderEvents` SNS topic.

*I inspected the Lambda execution logs in Amazon CloudWatch to verify that the order was successfully saved and the SNS event was published. The execution logs confirmed successful order ingestion and event publication*

![OrderingestionLambdaProcessing](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/order-ingestion-lamba-valid-order-execution.png)


**Verifying Order Persistence in Amazon DynamoDB**

I inspected the NexoraCommerceDB table to confirm that the submitted order was successfully persisted. The order was stored using the configured partition key and sort key structure.


![DynamoDBOrderRecordORD-24D679D0B1FC](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-24D679D0B1FC-dynamodb-record.png)

**Validating Downstream Fulfillment Processing**

After `OrderIngestionLambda` published the order event to `NexoraOrderEvents`, Amazon SNS distributed the event to its subscribed Amazon SQS queues. The `NexoraFulfillmentQueue` received the order event and triggered `FulfillmentWorkerLambda` through its configured SQS event source mapping.

The function extracted the order ID and updated the corresponding DynamoDB record, changing the order status from `PENDING` to `PROCESSING`.

The execution logs confirmed: `Order ORD-24D679D0B1FC moved to PROCESSING`

*fulfillment worker's CloudWatch execution logs to verified that the function successfully received and processed the order event*

*This validated the integration between Amazon SNS, Amazon SQS, `FulfillmentWorkerLambda`, and `NexoraCommerceDB`*

![FulfillmentWorkerLambaOrderProcessing](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-24D679D0B1FC-fulfillment-worker-lambda-execution.png)


**Validating Analytics Processing**

The order event was also delivered to `NexoraAnalyticsQueue` through the SNS subscription. The configured SQS event source mapping invoked `AnalyticsWorkerLambda`, which extracted the relevant order information and wrote an analytics record to the `NexoraAnalytics` DynamoDB table.

*This confirmed that the analytics worker successfully consumed the order event and persisted the relevant information independently of the fulfillment workflow*

![AnalyticsWorkerLambdaProcessing](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-24D679D0B1FC-analytics-worker-lambda-execution.png)

![AnalyticsTableOrderRecord](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-24D679D0B1FC-analytics-table-record.png)


**Validating Notification Processing**

The order event was also delivered to `NexoraNotificationQueue`, which triggered `NotificationWorkerLambda`. I inspected the notification worker's CloudWatch execution logs to confirm that it successfully received the order event and executed its notification-processing logic.

The logs confirmed that the order notification event was processed, including the relevant order and customer identifiers.

*This validated the independent notification-processing branch of the event-driven architecture*

![NotificationLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-24D679D0B1FC-notification-worker-lambda-execution.png)


#### Operational Outcome

The successful integration test demonstrated that the Nexora Commerce order management architecture could receive customer orders through Amazon API Gateway, process them through OrderIngestionLambda, persist order records in DynamoDB, and distribute order events through Amazon SNS to independently operating SQS-backed Lambda workers.

The test also confirmed that:

- `FulfillmentWorkerLambda` successfully updated order statuses in `NexoraCommerceDB`.

- `AnalyticsWorkerLambda` successfully recorded order information in `NexoraAnalytics`.

- `NotificationWorkerLambda` successfully processed the notification event.

The independent downstream processing workflows operated through their respective SQS queues


### Fulfillment Queue Failure Simulation, Dead-Letter Handling and Message Redrive**

After validating successful downstream processing, I conducted a failure simulation on the fulfillment workflow to test the architecture's resilience and message recovery capabilities.

I performed an end-to-end failure simulation on the Nexora Commerce fulfillment processing workflow to validate how the architecture handles unsuccessful message processing, isolates repeatedly failing messages, and supports message recovery through Amazon SQS Dead-Letter Queues (DLQs).

To simulate an application-level processing failure, I temporarily introduced an exception into `FulfillmentWorkerLambda`. This allowed me to test the interaction between Amazon SQS, AWS Lambda, the configured DLQ redrive policy, and Amazon CloudWatch monitoring and alerting.

The test covered four operational areas:

- **Simulated fulfillment processing failure and message retries.**

- **Automatic isolation of failed messages in the fulfillment DLQ.**

- **CloudWatch monitoring and email notifications.**

- **Recovery of failed messages through DLQ redrive.**

**Simulating a Fulfillment Processing Failure**

To test the failure-handling mechanism, I temporarily modified the Python handler in `FulfillmentWorkerLambda` by introducing an exception at the beginning of the function.

I deployed the modified function to force every invocation to fail before executing the normal fulfillment processing logic.

![FulfillmentWorkerLambdaSimulatedFailure](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-worker-lambda-simulated-failure.png)


After deploying the temporary failure code, I submitted a new test order through the Nexora Commerce API Gateway endpoint using a `POST /orders` request. The test order generated the following order ID: **ORD-F195D94B2E42**

![FailureTestOrder](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/failure-test-api-order-submission-ORD-F195D94B2E42.png)


`OrderIngestionLambda` successfully received and validated the order, stored the order record in the `NexoraCommerceDB` DynamoDB table, and published the order event to the `NexoraOrderEvents` SNS topic.

*The order event was subsequently delivered to the subscribed fulfillment SQS queue for asynchronous processing*

!["ORD-F195D94B2E42](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-F195D94B2E42-orderingestion-lambda-execution.png)

**Lambda Invocation Failures and SQS Message Retries**

When `FulfillmentWorkerLambda` received the order event from `NexoraFulfillmentQueue`, the deliberately introduced exception caused the invocation to fail. CloudWatch Logs recorded the simulated application-level exception

*Because the Lambda invocation failed, the message was not successfully processed and acknowledged. Amazon SQS made the message available for subsequent delivery after the configured visibility timeout. The repeated unsuccessful processing attempts continued until the message exceeded the maximum receive count configured in the source queue's redrive policy.*


![FulfillmentLambdaError](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-worker-lambda-error-retries.png)


**Automatic Message Isolation in the Fulfillment DLQ**

After the message exceeded the configured maximum receive count, Amazon SQS automatically moved the unsuccessful order event from `NexoraFulfillmentQueue` into `NexoraFulfillmentDLQ`.

I accessed the fulfillment DLQ and inspected the received message to verify that the failed order event had been successfully isolated. The message inspection showed a receive count of four, confirming that the message had undergone repeated delivery attempts before reaching the DLQ.

*This demonstrated that the configured SQS redrive policy prevented the repeatedly failing message from remaining indefinitely in the source queue and preserved the failed event for investigation and subsequent recovery*

![FulfillmentDLQMessage](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-dlq-message.png)


**CloudWatch Alarm Activation and Email Notifications**

During the failure simulation, two CloudWatch alarms entered the ALARM state:

| **CloudWatch Alarm** | **What it detected** |
| ------- | ------ | 
| `Nexora-Fulfillment-Lambda-Errors` | Recorded the failed invocations of FulfillmentWorkerLambda | 
| `Nexora-Fulfillment-DLQ-Alarm` | Detected that one or more messages had accumulated in NexoraFulfillmentDLQ | 


![CloudWatchDashboardFulfillmentError](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-managementorder-management-backend-testing-and-validation/cloudwatch-dashboard-fulfillment-dlq-queue-error.png)


![CloudWatchDashboardFulfillmentErrorWidget](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-lamba-function-error-widget.png)


Both alarms triggered email notifications through the configured Nexora Alerts SNS notification workflow. The notifications confirmed that the monitoring and alerting configuration detected both the application-level processing failure and the accumulation of unsuccessful messages in the DLQ.

*These alerts demonstrated that CloudWatch could identify operational issues and notify the configured recipient without requiring continuous manual inspection of Lambda execution logs or SQS queues*

![FulfillmentErrorEmailAlert](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-worker-lambda-error-email-alert.png)

![FulfillmentDLQErrorEmailAlert](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-worker-lambda-dlq-email-alert.png)


**Restoring Fulfillment Processing and Initiating DLQ Redrive**

After confirming that the failed order event had reached `NexoraFulfillmentDLQ`, I removed the temporary exception from `FulfillmentWorkerLambda` and restored the original fulfillment processing logic.

I deployed the restored function to ensure that the worker was available to process messages successfully. I then initiated a DLQ redrive operation from the Amazon SQS console, using `NexoraFulfillmentQueue` as the redrive destination.

*The redrive task completed successfully, with 100% of the messages processed by the redrive operation. The failed order event was returned to the source fulfillment queue for reprocessing*

![FulfillmentDLQRedrive](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/fulfillment-dlq-redrive.png)

**Successful Message Reprocessing**

After the redrive operation, `FulfillmentWorkerLambda` successfully received and processed the recovered order event.

The Lambda execution logs confirmed that the fulfillment worker completed the processing operation and updated the order status to `PROCESSING`. 

**Order ID: ORD-F195D94B2E42**

![FulfillmentOrderReprocessed](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-F195D94B2E42-fulfillment-worker-lambda-reprocessed.png)


I also verified the **ORD-F195D94B2E42** record in the `NexoraCommerceDB` DynamoDB table

*The existing order record was successfully updated by the fulfillment worker, confirming that the recovered event had been processed and the order status had changed from `PENDING` to `PROCESSING`*

![DynamodbOrderRecord](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/ORD-F195D94B2E42-dynamodb-record.png)


**Post-Redrive CloudWatch Monitoring and Alarm Recovery**

After the DLQ redrive operation and successful message reprocessing, I revisited the `Nexora-Commerce-Monitoring-Dashboard` to inspect the current alarm states. The CloudWatch dashboard showed that the fulfillment monitoring alarms had returned to their OK states.

*The dashboard confirmed that the fulfillment workflow had recovered from the simulated failure and that the associated monitoring alarms had returned to their normal operational states*

![CloudWatchOKstate](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/cloudwatch-dashbord-OK-state-post-redrive.png)

#### Operational Outcome

The failure simulation validated the resilience and recoverability of the Nexora Commerce fulfillment processing workflow.

*From an operational perspective, this implementation ensures that a temporary fulfillment processing failure does not automatically result in the loss of an order event or require the customer to submit the order again. Failed messages remain available in the DLQ for investigation and controlled recovery*

The test demonstrated that:

- Application-level failures in `FulfillmentWorkerLambda` were detected through CloudWatch Logs and Lambda error metrics.

- Amazon SQS automatically retried unsuccessful message deliveries until the configured maximum receive count was exceeded.

- The SQS redrive policy successfully isolated the repeatedly failing order event in `NexoraFulfillmentDLQ`

- CloudWatch detected the Lambda failures and DLQ accumulation and generated email notifications through the configured SNS alerting workflow.

- The failed order event was successfully recovered through the SQS DLQ redrive operation.

- After the original processing logic was restored, `FulfillmentWorkerLambda` successfully reprocessed the recovered message and updated the order status in DynamoDB.

- The fulfillment-related CloudWatch alarms returned to their OK states following recovery.


By implementing and testing this mechanism, I validated how Amazon SQS DLQs, Lambda error handling, message redrive, and CloudWatch monitoring work together to improve the reliability, fault isolation, and operational recoverability of the Nexora Commerce order-processing architecture.