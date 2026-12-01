## Nexora's Order Processing and Application Decoupling

*This section documents the architectural design, AWS service selection, provisioning, and implementation of Nexora Commerce's order ingestion and processing infrastructure.*

I designed the order processing infrastructure around an **asynchronous, event-driven messaging pattern** to decouple order ingestion from downstream processing. I selected Amazon SNS and Amazon SQS to implement this architecture, enabling independent processing of fulfillment, analytics, and notification workloads without requiring the order ingestion process to wait for each downstream operation to complete.

## Order Processing Flow

The order ingestion and processing workflow follows this sequence:

- **Order submission:** The customer submits an order through the frontend application, which sends a `POST /orders` request to Amazon API Gateway.
- **Order ingestion:** API Gateway invokes `OrderIngestionLambda`, which validates the order details and generates a unique order ID.
- **Order persistence:** The Lambda function stores the order record in the `NexoraCommerceDB` DynamoDB table with an initial `PENDING` status.
- **Event publication:** Following successful order persistence, `OrderIngestionLambda` publishes an order event to the `NexoraOrderEvents` SNS topic.
- **Event distribution:** Amazon SNS distributes the published event to the three subscribed SQS queues: `NexoraFulfillmentQueue`, `NexoraAnalyticsQueue`, and `NexoraNotificationQueue`.
- **Independent consumption:** Each SQS queue is polled through its respective Lambda event source mapping, invoking the corresponding consumer function to process the order event independently.
- **Downstream processing:** The consumer functions execute their respective fulfillment, analytics, and notification responsibilities, with the relevant order status updates and analytical records persisted in DynamoDB.

## AWS Services and Architectural Decisions

I used **Amazon API Gateway** to expose the `POST /orders` endpoint and integrated it with `OrderIngestionLambda`, which handles incoming order requests, validates order details, generates unique order IDs, persists order records, and publishes order events.

For order persistence, I selected **Amazon DynamoDB** because the workload primarily involves storing, retrieving, and updating individual order records using predictable key-based access patterns. Its managed, serverless architecture and ability to handle variable workloads make it suitable for Nexora's database requirements without provisioning or maintaining database servers.

I adopted **AWS Lambda** as the compute layer for executing the order processing business logic. I selected Lambda over self-managed virtual machine infrastructure because its event-driven execution model allows functions to execute in response to application requests and incoming messages, while AWS manages the underlying compute infrastructure.

I configured **Amazon SNS** to publish order events to the `NexoraOrderEvents` topic after successful order persistence. I integrated the topic with three dedicated **Amazon SQS** queues through individual SNS subscriptions, implementing a publish/subscribe fan-out pattern that distributes each published order event to the fulfillment, analytics, and notification processing paths.

I configured each SQS queue with an independent Lambda event source mapping to enable its corresponding consumer function to retrieve and process messages. This separates the downstream workloads, allowing each consumer to process messages independently while SQS provides message buffering and decouples message production from consumption.

The three downstream processing paths are:

- **Fulfillment:** `NexoraFulfillmentQueue` is consumed by `FulfillmentWorkerLambda`, which updates the corresponding order record in `NexoraCommerceDB` from `PENDING` to `PROCESSING`.

- **Analytics:** `NexoraAnalyticsQueue` is consumed by `AnalyticsWorkerLambda`, which extracts relevant order information and stores analytical records in the `NexoraAnalytics` DynamoDB table.

- **Notifications:** `NexoraNotificationQueue` is consumed by `NotificationWorkerLambda`, which processes order notification events and logs the relevant order and customer details, keeping notification processing independent of the fulfillment and analytics workloads.

I configured a dedicated **Dead-Letter Queue (DLQ)** for each of the three SQS processing queues to isolate messages that repeatedly fail processing after exceeding the configured maximum receive attempts. This provides a failure-handling mechanism that prevents unsuccessful messages from continuously cycling through the primary queues and allows failed messages to be investigated separately.

I also configured and tested SQS redrive functionality to validate the recovery and reprocessing of failed messages after the underlying processing issues have been resolved.

I configured dedicated **AWS IAM execution roles and identity-based policies** for the Lambda functions, following the principle of least privilege. Each function receives only the permissions required to access its designated AWS resources and perform its assigned operations.

I also configured the necessary **resource-based permissions** to support service integrations, including API Gateway's permission to invoke the order ingestion Lambda function and the relevant SNS and SQS permissions required for message delivery.

## Service Implementation, Integration Configurations, and IAM Permissions.

### Deploying and Configuring API Gateway for Order Ingestion

I provisioned Amazon API Gateway as the HTTP entry point for receiving customer order submissions from the Nexora Commerce frontend application.

I created a Regional REST API `NexoraCommerceAPI` and configured its `/orders` resource with a POST method integrated with `OrderIngestionLambda`. I also configured an OPTIONS method to handle CORS preflight requests from the CloudFront-hosted frontend.

**API Gateway REST API configuration**

| **Configuration** | **Value** | 
| ----- | ----- | 
| API name | `NexoraCommerceAPI` | 
| API type | REST API | 
| AWS Region | us-east-1 | 
| Endpoint type | Regional | 
| Deployment stage | `dev` | 
| API protocol | HTTPS | 
| Resource path | `/orders` | 
| Backend service | AWS Lambda | 
| Integration type | AWS (Lambda) | 
| Frontend application | Amazon S3, delivered through CloudFront | 
| API Gateway endpoint | API_ENDPOINT | 


Within the `NexoraCommerceAPI` REST API, I created the `/orders` resource to provide a dedicated endpoint for receiving customer order submissions.

This resource serves as the entry point for the order ingestion workflow. The frontend sends order details to this endpoint, and API Gateway forwards the request to the configured Lambda function.


**POST Method Configuration: Order Submission**

*I configured a POST method under the `/orders` resource and integrated it with `OrderIngestionLambda`. I enabled Lambda proxy integration so that API Gateway forwards the incoming HTTP request details to the Lambda function, including the request body, headers, and HTTP method*

The frontend sends customer order information to API Gateway as a JSON request. API Gateway forwards the request to `OrderIngestionLambda`, which validates the customer_id and total_amount fields, generates a unique order ID, stores the order record in the `NexoraCommerceDB` DynamoDB table, and publishes the order event to the `NexoraOrderEvents` SNS topic.


| **Configuration** | **Value** | 
| ------ | ------ | 
| Resource path | `/orders` | 
| HTTP method | POST | 
| Integration type | AWS (Lambda) | 
| Lambda proxy integration | Enabled | 
| Lambda function| `OrderIngestionLambda` | 
| Integration HTTP method | POST | 
| Authorization | NONE | 
| Request content type | application/json | 


**OPTIONS Method Configuration: CORS**

*I configured an OPTIONS method under the `/orders` resource to handle Cross-Origin Resource Sharing (CORS) preflight requests. The frontend application is hosted in Amazon S3 and delivered through Amazon CloudFront. Since the frontend and API Gateway use different origins, the browser performs a preflight request to verify whether the frontend is permitted to send the intended cross-origin POST request*


| **Configuration** | **Value** |
| ----------------- | --------- |
| Resource | `/orders` | 
| HTTP method | `OPTIONS` | 
| Integration type | MOCK |
| Authorization | NONE |
| API Key Required | False |
| Integration response | HTTP 200

**CORS response headers**

| **Response header** | **Configured value** | 
| ------ | ------ | 
| Access-Control-Allow-Origin | https://d1oedsop0wdy6a.cloudfront.net | 
| Access-Control-Allow-Methods | `POST`, `OPTIONS` | 
| Access-Control-Allow-Headers | Content-Type, Authorization | 


The allowed origin identifies the CloudFront-hosted frontend application. The allowed methods specify the HTTP methods permitted by the CORS response, while the allowed headers identify the request headers the browser is permitted to send.



![Nexora Ecommerce API GAteway](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/api-gateway/nexora-ecommerce-api.png)

![API-GATEWAY-POST-METHOD](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/api-gateway/api-gateway-post-method.png)

![API-GATEWAY-POST-OPTION-METHOD](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/api-gateway/api-gateway-post-option-methods.png)


**API Deployment and Stage Configuration**

After configuring the `/orders resource`, POST and OPTIONS methods, Lambda integration, and CORS responses, I deployed the REST API to the `dev` stage.


![API-GATEWAY-STAGES](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/api-gateway/api-gateway-stages.png)


**How the Integration Works**: 

*The integration establishes how API Gateway forwards incoming HTTP requests to the Lambda function*

- A customer submits an order through the frontend application

- The frontend sends the order details as a JSON POST request to the API Gateway `/orders` endpoint

- API Gateway handles the `OPTIONS` preflight request through a MOCK integration, returning an HTTP 200 response with the configured CORS headers to verify the permitted origin, HTTP methods, and request headers

- Once the preflight request succeeds, the frontend proceeds with the actual HTTP `POST` request containing the customer's order data 

- API Gateway receives the request through the `/orders` resource and forwards the request payload and context to `OrderIngestionLambda` through Lambda proxy integration

- `OrderIngestionLambda` validates and processes the order, writes the order record to DynamoDB, and publishes the order event to SNS

- The Lambda function returns an HTTP response, which API Gateway forwards to the frontend



**Lambda Resource-Based Policy**: this authorizes API Gateway to invoke `OrderIngestionLambda`

[Lambda Resource-Based Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/lambda-resource-based-policy.json)

![OrderIngestionLambdaAPIGatewayTrigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/order-ingestion-lamba-api-gateway-trigger.png)


### Deploying and Configuring the Nexora Database Using Amazon DynamoDB

I provisioned two Amazon DynamoDB tables to support Nexora's order management, analytics, and media inspection workflows. I separated the application's operational order data from its analytics records to keep the two workloads logically independent and organize data storage around their respective access patterns.

The two tables serve different purposes:

- **`NexoraCommerceDB`**: Stores customer order records and supports the order ingestion and fulfilment workflows, including order status updates.
- **`NexoraAnalytics`**: Stores order-related analytics records, providing a separate data structure for capturing information used for business analysis and insights.

 
#### DynamoDB Table Configuration and Integration

**Order Table configuration:**

| **Settings** | **Value** |
| ------- | ------ | 
| Table Name | `NexoraCommerceDB` |
| Partition key | PK | 
| Partition key type | String |
| Sort key | SK |
| Sort key type | String |
| Capacity mode | On-demand |

**The order records follow this key pattern:**

| **Attribute** | **Example** |
| --------- | ------- | 
| PK | `ORDER#ORD-12345` | 
| SK | DETAILS |
| order_id | ORD-12345 | 
| customer_id | CUST-001 |
| total_amount | 25000 |
| status | PENDING | 
| created_at | Timestamp | 


![Nexora DynamoDB Ecommerce Table](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/dynamodb-tables/nexora-ecommerce-dynamodb-table.png)

![Nexora DynamoDB Ecommerce Table Entries](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/dynamodb-tables/nexora-ecommerce-dynamodb-table-entries.png)

**Analytics Table Configuration**

| **Settings** | **Value** | 
| ------------ | --------- |
| Table name | `NexoraAnalytics` | 
| Partition key | PK |
| Partition key type | String | 
| Sort key | SK |
| Sort key type | String | 
| Capacity mode | On-demand | 


![Nexora DynamoDB Analytics Table](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/dynamodb-tables/nexora-ecommerce-dynamodb-analytics-table.png)

![Nexora DynamoDB Analytics Table Entries](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/dynamodb-tables/nexora-ecommerce-dynamodb-analytics-table-entries.png)


**Application Integration**

I integrated DynamoDB with the order ingestion workflow through `OrderIngestionLambda` rather than configuring a direct API Gateway-to-DynamoDB integration.

The Lambda function accesses NexoraCommerceDB through its IAM execution role, which grants the required `dynamodb:PutItem` permission. After successfully storing an order record, the function publishes the corresponding order event to Amazon SNS for downstream processing.

The `AnalyticsWorkerLambda` independently writes order-related analytics records to the NexoraAnalytics table using `PutItem`. This keeps analytics data separate from the operational order records, while the `FulfillmentWorkerLambda` uses `UpdateItem` to update the order status in NexoraCommerceDB.

**Lambda Function:** `OrderIngestionLambda`

`OrderIngestionLambda` validates incoming customer order requests, generates a unique order ID, and structures the order record with the order_id, customer_id, total_amount, created_at, and initial status (PENDING).

It uses the DynamoDB `PutItem` operation to persist the order record in `NexoraCommerceDB`, using ORDER#{order_id} as the partition key and DETAILS as the sort key. After successfully storing the order, it publishes the corresponding event to the NexoraOrderEvents SNS topic for downstream processing.

[OrderIngestionLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/order-ingestion-sns-dynamodb-lambda.py)


**Deploying and Configuring the `OrderIngestionLambda` Function**

*Function Creation and Runtime Configuration:*

AWS Lambda -> Functions -> Create function -> Author from scratch

*The function settings:*

| **Configuration** | **Value** | 
| ------- | ----- | 
| Function name | `OrderIngestionLambda` |
| Runtime | Python 3.14 |
| Architecture | x86_64 | 
| Execution role | `NexoraOrderIngestionRole` |

![OrderIngestionLambdaOverview](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/order-ingestion-lambda-function-overview.png)


**Configuring Environment Variables:**

*These variables provide the function with the resource identifiers and application settings required during execution, without hardcoding them into the source code*

| **Key** | **Value** | 
| ----- | ----- | 
| TABLE_NAME | NexoraCommerceDB |
| SNS_TOPIC_ARN | arn:aws:sns:us-east-1:<ACCOUNT_ID>:NexoraOrderEvents | 
| ENVIRONMENT | `dev` | 

![OrderIngestionLambdaEnvironmentVariable](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/order-ingestion-lambda-environment-variables.png)

**IAM Execution Role and Policies**

`NexoraOrderIngestionRole` is the IAM execution role assigned to `OrderIngestionLambda`. AWS Lambda assumes this role when the function executes, providing it with the permissions required to write order records to the `NexoraCommerceDB` DynamoDB table and publish order events to the `NexoraOrderEvents` SNS topic.

![NexoraOrderIngestionRole](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-roles/nexora-order-ingestion-role.png)

![NexoraOrderIngestionPermission](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/order-ingestion-lambda-function-permissions.png)

*The role has the following policies:*

`AWSLambdaBasicExecutionRole` (AWS managed): Allows the Lambda function to create and write execution logs to Amazon CloudWatch Logs.

`NexoraOrderIngestionDynamoDBPolicy` (customer managed): Grants `dynamodb:PutItem` permission on the NexoraCommerceDB table, allowing the function to persist newly generated order records.

[NexoraOrderIngestionDynamoDBPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/order-ingestion-dynamodb-policy.json)

`NexoraOrderIngestionSNSPolicy` (customer managed): Grants `sns:Publish` permission on the NexoraOrderEvents topic, allowing the function to publish order events after successful database writes.
[NexoraOrderIngestionSNSPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/order-ingestion-sns-policy.json)



### Deploying and Configuring SNS for Order Event Distribution

I provisioned Amazon Simple Notification Service (SNS) as the publish/subscribe messaging layer for Nexora's order ingestion architecture. I selected SNS to distribute order events to multiple downstream processing services without requiring `OrderIngestionLambda` to communicate with each consumer individually. This reduces direct application dependencies and supports independent processing across the fulfillment, analytics, and notification workflows.

![Nexora SNS Topic](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-topic/nexora-ecommerce-sns.png)

*SNS Topic Configuration*

| **Setting** | **Configuration** |
| ------ | ------ |
| Topic type | Standard |
| Topic name | `NexoraOrderEvents` |
| Encryption at rest | Enabled |
| Publisher | `OrderIngestionLambda` |
| Subscription protocol | Amazon SQS | 


*SNS-to-SQS Subscription Configuration*

| **Topic ARN** | **Protocol** | **Endpoint** |
| ----- | ------ | ----- | 
| NexoraOrderEvents | Amazon SQS | NexoraFulfillmentQueue |
| NexoraOrderEvents | Amazon SQS | NexoraAnalyticsQueue |
| NexoraOrderEvents | Amazon SQS | NexoraNotificationQueue | 


**Application Integration and Event Distribution**

After `OrderIngestionLambda` has successfully persisted an order record in NexoraCommerceDB, the function publishes the corresponding order event to NexoraOrderEvents using the SNS Publish operation.

The Lambda execution role, `NexoraOrderIngestionRole`, has the required `sns:Publish` permission through the NexoraOrderIngestionSNSPolicy. SNS then distributes the published event to the three subscribed SQS queues

**SNS Topic Resource-Based Access Policy**

This policy is attached to the `NexoraOrderEvents` SNS topic and defines which IAM principals are authorized to access the topic and perform specified actions, such as publishing messages. I configured the policy to grant the `NexoraOrderIngestionRole` permission to publish to the topic, providing resource-level access control and restricting publishing to the authorized Lambda execution role

[SNSTopicAccessPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-topic/sns-topic-access-policy.json)


### Deploying and Configuring SQS for Downstream Order Processing

I provisioned three independent Amazon SQS Standard queues to receive and buffer order events distributed by the `NexoraOrderEvents` SNS topic. I selected separate queues to allow the fulfillment, analytics, and notification processing workflows to consume events independently without being tightly coupled to one another.

Each queue is connected to its respective Lambda worker through an SQS event source mapping. Lambda polls the queues, retrieves available messages, and invokes the corresponding worker function for asynchronous processing.

- `NexoraFulfillmentQueue`: receives order events for downstream order fulfillment processing

- `NexoraAnalyticsQueue`: receives order events for analytics processing and record generation

- `NexoraNotificationQueue`: receives order events for notification related processing


*Queue Configuration*

| **Configuration** | **Value** | 
| ----- | ----- | 
| Queue type | Standard |
| Queue names | Three dedicated processing queues |
| Message retention period | 4 days |
| Visibility timeout | 60 seconds initially |
| Encryption | Enabled |
| Receive message wait time | 20 seconds |
| Maximum message size | Default | 

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-fulfillment-queue.png)

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-analytics-queue.png)

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-notification-queue.png)


**Lambda Function:**  `FulfillmentWorkerLambda`

`FulfillmentWorkerLambda` processes order events received from `NexoraFulfillmentQueue.` It extracts the order details from the SQS message and updates the corresponding order record in NexoraCommerceDB using DynamoDB `UpdateItem.`

The function changes the order status from `PENDING` to `PROCESSING` and records execution details in Amazon CloudWatch Logs

[FulfillmentWorkerLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/fulfillment-worker-lambda.py)


**Deploying and Configuring the `FulfillmentWorkerLambda` Function**

*Function Creation and Runtime Configuration:*

AWS Lambda -> Functions -> Create function -> Author from scratch

*The function settings:*

| **Configuration** | **Value** | 
| ------- | ----- | 
| Function name | `FulfillmentWorkerLambda` |
| Runtime | Python 3.14 |
| Architecture | x86_64 | 
| Execution role | `NexoraFulfillmentRole` |


![FulfillmentWorkerLambdaOverview](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/fulfillment-worker-lambda-function-overview.png)


![FulfillmentWorkerLambdaSQSTrigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/fulfillment-worker-lambda-sqs-trigger.png)


**Configuring Environment Variables:**

`FulfillmentWorkerLambda` -> Configuration -> Environment variables -> Edit

*These variables provide the function with the resource identifiers and application settings required during execution, without hardcoding them into the source code*

| **Key** | **Value** | 
| ----- | ----- | 
| TABLE_NAME | NexoraCommerceDB |

![FulfillmentWorkerLambdaEnvironmentVariables](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/fulfillment-worker-lambda-environment-variables.png)



**IAM Execution Role and Policies**

`NexoraFulfillmentRole` is the IAM execution role assigned to `FulfillmentWorkerLambda`. AWS Lambda assumes this role when the function executes, providing it with the permissions required to consume messages from `NexoraFulfillmentQueue` and update existing order records in the `NexoraCommerceDB` DynamoDB table.

![NexoraFulfillmentRole](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-roles/nexora-fulfillment-role.png)

![FulfillmentWorkerLambdaPermissions](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/fulfillment-worker-lambda-function-permissions.png)

*The role has the following policies:*

`AWSLambdaBasicExecutionRole` (AWS managed): Allows the function to write execution logs to CloudWatch Logs.

`NexoraFulfillmentDynamoDBPolicy` (customer managed): Provides DynamoDB permissions required for the fulfillment workflow to access and update order records in NexoraCommerceDB.

[NexoraFulfillmentDynamoDBPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/fulfillment-dynamodb-policy.json)

`NexoraFulfillmentDynamoDBInlinePolicy` (inline): Grants the specific `dynamodb:UpdateItem` permission required to update order processing statuses.

[NexoraFulfillmentDynamoDBInlinePolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/fulfillment-dynamodb-update-inline-policy.json)

`NexoraFulfillmentSQSPolicy` (customer managed): Grants the SQS permissions required for the Lambda function to receive, process, and delete messages from NexoraFulfillmentQueue.

[NexoraFulfillmentSQSPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/fulfillment-sqs-policy.json)


**Lambda Function**: `AnalyticsWorkerLambda`

`AnalyticsWorkerLambda` processes order events received from `NexoraAnalyticsQueue.` It extracts relevant order information and writes analytics records to the separate NexoraAnalytics DynamoDB table using `PutItem`.

The function organizes analytics records using a date-based partition key (ANALYTICS#{YYYY-MM-DD}) and an order-based sort key (ORDER#{order_id}). This keeps analytics records separate from the operational order records stored in NexoraCommerceDB.

[AnalyticsWorkerLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/analytics-worker-lambda.py)


**Deploying and Configuring the `AnalyticsWorkerLambda` Function**

*Function Creation and Runtime Configuration:*

AWS Lambda -> Functions -> Create function -> Author from scratch

*The function settings:*

| **Configuration** | **Value** | 
| ------- | ----- | 
| Function name | `AnalyticsWorkerLambda` |
| Runtime | Python 3.14 |
| Architecture | x86_64 | 
| Execution role | `NexoraAnalyticsRole` |

![AnalyticsWorkerLambdaOverview](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/analytics-worker-lambda-function-overview.png)


![AnalyticsWorkerLambdaSQSTrigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/analytics-worker-lambda-sqs-trigger.png)

**Configuring Environment Variables:**

`AnalyticsWorkerLambda` -> Configuration -> Environment variables -> Edit

*These variables provide the function with the resource identifiers and application settings required during execution, without hardcoding them into the source code*

| **Key** | **Value** | 
| ----- | ----- | 
| TABLE_NAME | NexoraAnalytics |

![AnalyticsWorkerLambdaEnvironmentVariable](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/analytics-worker-lamba-environment-variables.png)


**IAM Execution Role and Policies**

`NexoraAnalyticsRole` is the IAM execution role assigned to `AnalyticsWorkerLambda`. Lambda assumes this role when the function executes, providing it with the permissions required to consume messages from `NexoraAnalyticsQueue` and write analytics records to the `NexoraAnalytics` DynamoDB table.

![NexoraAnalyticsRole](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-roles/nexora-analytics-role.png)

![NexoraAnalyticsRolePermissions](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/analytics-worker-lambda-function-permissions.png)

*The role has the following policies:*

`AWSLambdaBasicExecutionRole` (AWS managed): Allows the function to write execution logs to CloudWatch Logs.

`NexoraAnalyticsDynamoDBPolicy` (customer managed): Grants the DynamoDB permissions required to write analytics records to the NexoraAnalytics table.

[NexoraAnalyticsDynamoDBPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/analytics-dynamodb-policy.json)

`NexoraAnalyticsDynamoDBWritePolicy` (inline): Provides the specific `dynamodb:PutItem` permission for creating analytics records.

[NexoraAnalyticsDynamoDBWritePolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/analytics-dynamodb-write-inline-policy.json)

`NexoraAnalyticsSQSPolicy` (customer managed): Grants the SQS permissions required for the function to receive, process, and delete messages from NexoraAnalyticsQueue.

[NexoraAnalyticsSQSPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/analytics-sqs-policy.json)


**Lambda Function:** `NotificationWorkerLambda`

`NotificationWorkerLambda` consumes order events from `NexoraNotificationQueue` through its SQS event source mapping. It extracts relevant order and customer information from each message and records processing details in Amazon CloudWatch Logs.

[NotificationWorkerLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/notification-worker-lambda.py)


**Deploying and Configuring the `NotificationWorkerLambda` Function**

*Function Creation and Runtime Configuration:*

AWS Lambda -> Functions -> Create function -> Author from scratch

*The function settings:*

| **Configuration** | **Value** | 
| ------- | ----- | 
| Function name | `NotificationWorkerLambda` |
| Runtime | Python 3.14 |
| Architecture | x86_64 | 
| Execution role | `NexoraNotificationRole` |

![NotificationWorkerLambda](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/notification-worker-lambda-function-overview.png)

![NotificationWorkerLambdaSQSTrigger](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/notification-worker-lambda-sqs-trigger.png)

**IAM Execution Role and Policies**

`NexoraNotificationRole` is the IAM execution role assigned to `NotificationWorkerLambda`. Lambda assumes this role when the function executes, providing it with the permissions required to consume messages from `NexoraNotificationQueue` and publish execution logs to Amazon CloudWatch Logs.

![NexoraNotificationRole](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-roles/nexora-notification-role.png)

![NexoraNotificationRolePermission](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-lambda-functions/notification-worker-lambda-function-permission.png)

*The role has the following policies attached:*

`AWSLambdaBasicExecutionRole` (AWS managed): Allows the function to write execution logs to CloudWatch Logs.

`NexoraNotificationSQSPolicy` (customer managed): Grants the Lambda function the necessary SQS permissions to consume messages from `NexoraNotificationQueue`, including receiving, deleting and retrieving message attributes.

[NexoraNotificationSQSPolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-ingestion-iam-policies/notification-sqs-policy.json)


##### SQS Queue Resource-Based Access Policies

I configured a resource-based access policy on each SQS queue to authorize Amazon SNS to deliver messages to the subscribed queues.

The policies grant the `sns.amazonaws.com` service principal permission to perform `sqs:SendMessage.` I also scoped this permission using the aws:SourceArn condition, restricting message delivery to the `NexoraOrderEvents` SNS topic. This prevents unrelated SNS topics from sending messages to the processing queues.

[AnalyticsQueuePolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-analytics-queue-policy.json)

[FulfillmentQueuePolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-fulfillment-queue-policy.json)

[NotificationQueuePolicy](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/nexora-notification-queue-policy.json)


##### Configuring SQS Event Source Mappings for Lambda Workers

I integrated each SQS processing queue with its corresponding Lambda worker using AWS Lambda event source mappings. This configuration enables Lambda to poll the associated queues, retrieve available messages in batches, and invoke the worker functions for asynchronous event processing

![EventSourceMapping](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/analytics-sqs-trigger-event-source-mapping.png)

![EventSourceMapping](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/fulfillment-sqs-trigger-event-source-mapping.png)

![EventSourceMapping](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sqs-queues/notification-sqs-trigger-event-source-mapping.png)


##### Configuring the SQS Dead-Letter Queue and Redrive Policies

I implemented a dedicated Dead-Letter Queue (DLQ) for each processing queue to isolate messages that repeatedly fail during processing. This prevents unsuccessful messages from continuously cycling through the main queues and interfering with normal event processing.

Each DLQ stores messages that reach the configured maximum receive count, allowing failed events to be investigated and subsequently recovered through the Amazon SQS redrive feature.


- Messages exceeding the configured retry threshold are moved to their respective DLQs instead of repeatedly blocking normal queue processing.
- Failed messages are then inspected and investigated before being redriven to the source queue for reprocessing. This provides fault isolation and a recovery mechanism for failed downstream processing.


| **Main queue** | **DLQ** |
| ---------- | --- |
| NexoraFulfillmentQueue | NexoraFulfillmentDLQ |
| NexoraAnalyticsQueue | NexoraAnalyticsDLQ |
| NexoraNotificationQueue | NexoraNotificationDLQ |

**DLQ configuration for each source queue**:

| Configuration	| Value |
| -----------   | ----- |
| Queue type | Standard | 
| Queue name | NexoraFulfillmentDLQ | 
| Visibility timeout | 60 seconds |
| Message retention | 14 days | 
| Encryption | Enabled (SSE-SQS) | 
| Receive message wait time | 20 seconds | 
| Access policy | Default | 

*The same configuration was applied to the other two DLQs: NexoraAnalyticsDLQ and NexoraNotificationDLQ*

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-queues/nexora-analytics-dlq-queue.png)

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-queues/nexora-fulfillment-dlq-queue.png)

![screenshots](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-queues/nexora-notification-dlq-queue.png)

**Source Queue Redrive Policy Configuration**

| **Configuration** | **Value** |
| ----------------- | --------- |
| Dead-letter queue	| Corresponding dedicated DLQ |
| Maximum receive | count	3 |
| Redrive policy | Enabled |
| Redrive destination | Dedicated DLQ ARN

**How the Redrive Policy and Message Recovery Work:**

*Using the fulfillment workflow as an example:*

- An order event is delivered to `NexoraFulfillmentQueue`.

- `FulfillmentWorkerLambda` receives the message through its SQS event source mapping.

- If processing fails, the message is not successfully acknowledged and deleted.

- After the visibility timeout expires, SQS makes the message available for another receive attempt.

- Once the message reaches the configured maximum receive count, SQS moves it to `NexoraFulfillmentDLQ`.

- I can then inspect the failed message, investigate the underlying processing issue, and resolve the cause.

- After resolving the issue, I use the SQS redrive feature to move the message from the DLQ back to its source queue for reprocessing.

*The same failure handling and recovery mechanism applies independently to the analytics and notification queues*


### End-to-End Integration Testing and Validation Using cURL

I conducted an end-to-end integration testing and validation of the Nexora Commerce order management workflow to verify that the individual AWS services were correctly integrated and could successfully process customer orders across the entire event-driven architecture.

I divided the testing into two phases:

**Successful downstream order processing**: Validating the complete order submission and processing workflow.

**Simulated processing failure and message recovery**: Validating failure handling, Dead-Letter Queue (DLQ) isolation, CloudWatch alerting, and message recovery through DLQ redrive.

[End-to-End-integration-Testing-and-Validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation)