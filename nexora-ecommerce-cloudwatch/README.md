
## Nexora Commerce: Monitoring, Logging, and Operational Visibility

I integrated Amazon CloudWatch into the Nexora Commerce architecture to provide centralized logging, application monitoring, and operational visibility across the order ingestion and image processing workflows.

The monitoring implementation covers the six Lambda functions, the three main Amazon SQS processing queues, and their associated dead-letter queues (DLQs). It allows me to investigate application execution failures, monitor Lambda invocation activity, identify throttling, and detect message accumulation across the asynchronous processing workflows.

I also created a dedicated CloudWatch dashboard to consolidate key operational metrics and configured CloudWatch alarms to identify conditions that may require investigation.

To support alert delivery, I created a separate Amazon SNS topic, `NexoraMonitoringAlerts`, for CloudWatch alarm notifications.

This implementation complements the architecture's asynchronous processing and failure-recovery mechanisms by providing the visibility needed to investigate failures, identify processing bottlenecks, and assess the operational health of the different components.


## Configuring Amazon CloudWatch Logs

I used Amazon CloudWatch Logs as the centralized logging service for the Lambda functions deployed across the Nexora architecture.

I enabled the required logging permissions through the `AWSLambdaBasicExecutionRole` managed policy attached to the Lambda execution roles. This policy allows the functions to create log groups and log streams and publish log events to CloudWatch Logs.

The policy provides the following permissions:

| **IAM permission** | **Purpose** | 
| ---- | ----- | 
| `logs:CreateLogGroup` | Allows the function to create a CloudWatch log group when required | 
| `logs:CreateLogStream` | Allows the function to create log streams within its log group | 
| `logs:PutLogEvents` | Allows the function to publish execution and application log events | 

When a Lambda function executes, its runtime logs are sent to its corresponding CloudWatch log group, provided the execution role has the required permissions

![CloudWatch-Lambda-Log-Groups](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-cloudwatch-lambda-log-groups.png)


I used these log groups to review function execution activity, investigate runtime errors, and troubleshoot application behavior.


| **Lambda function** | **Logging and investigation purpose** | 
| ------ | ---- | 
| `OrderIngestionLambda` | Used to investigate incoming order requests, input validation, DynamoDB operations, and SNS publishing activities | 
| `FulfillmentWorkerLambda` | Used to investigate order event consumption, fulfillment processing, order status updates, and execution errors | 
| `AnalyticsWorkerLambda` | Used to investigate analytics event processing, DynamoDB write operations, and execution results | 
| `NotificationWorkerLambda` | Used to investigate notification event consumption and application execution details | 
| `GeneratePresignedURLLambda` | Used to investigate presigned URL generation requests, input validation, and errors associated with the S3 upload workflow | 
| `ProcessImageLambda` | Used to investigate S3-triggered image processing, Rekognition inspection results, detected labels, and moderation outcomes | 


## Configuring Amazon SNS for CloudWatch Alarm Notifications

I created a dedicated Amazon SNS topic, `NexoraMonitoringAlerts,` to centralize notification delivery for monitoring alarms configured across the Nexora Commerce architecture.

I separated this topic from the `NexoraOrderEvents` topic used by the order ingestion workflow. This keeps operational monitoring notifications separate from business event distribution.


| **Setting** | **Value** | 
| ----- | ----- | 
| Type | Standard |
| Name | `NexoraMonitoringAlerts` |
| Display name | Nexora Alerts | 

![NexoraMonitoringSNS](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-topic/nexora-monitoring-sns-alerts.png)

**Creating an Email Subscription**

To receive monitoring notifications through email, I created an email subscription to the `NexoraMonitoringAlerts` topic.

| **Setting** | **Value** | 
| ----- | ---- | 
| Topic ARN | `NexoraMonitoringAlerts` |
| Protocol | Email |
| Endpoint | Configured email address

![NexoraEmailAlerts](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/sns-topic/sns-alert-email-subscription.png)

![NexoraEmailAlertsNotification](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-monitoring-alert-email-notification.png)


**Connecting CloudWatch Alarms to SNS**

The SNS topic provides the notification destination for CloudWatch alarms.

For an alarm to send notifications through this topic, its alarm actions must be configured to publish to the `NexoraMonitoringAlerts` topic when the alarm enters the ALARM state.

This association is configured through the CloudWatch alarm's Actions section.

The intended notification flow is:

CloudWatch Alarm → `NexoraMonitoringAlerts` → Confirmed Email Subscription → Email Notification


## Provisioning and Configuring the CloudWatch Dashboard

I created a dedicated Amazon CloudWatch dashboard to consolidate the monitoring metrics generated by the Nexora Lambda functions and SQS queues.

The dashboard provides a centralized view of application invocation activity, execution errors, throttling, and message backlogs. This allows me to review the operational state of the different processing components from one monitoring interface.

**Dashboard Configuration**

| **Configuration** | **Setting** | 
| ---- | ----- | 
| AWS service | Amazon CloudWatch | 
| Resource | CloudWatch Dashboard | 
| Dashboard name | `Nexora-Commerce-Monitoring-Dashboard` | 
| Monitoring namespaces | `AWS/Lambda and AWS/SQS` | 
| Dashboard components | Metric graph widgets and monitoring visualizations | 
| AWS Region | us-east-1 | 


![NexoraDashboard](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-commerce-dashboard.png)


I used the dashboard to organize the key metrics associated with the order processing and media processing workflows

**Dashboard Metric Configuration**

I selected the following CloudWatch metrics to provide visibility into Lambda execution activity and SQS queue depth.

| **Dashboard widget** | **Namespace** | **Metric** | **Statistic** | **Period** | 
| ---- | ----- | ----- | ----- | ------ | 
| Lambda Function Errors | AWS/Lambda | Errors | Sum | 5 minutes | 
| Lambda Function Throttles | AWS/Lambda | Throttles | Sum | 5 minutes | 
| SQS Queue Backlog | AWS/SQS | ApproximateNumberOfMessagesVisible | Maximum | 5 minutes | 
Invocation Activity | AWS/Lambda | Invocations | Sum | 5 minutes | 

The metrics use resource dimensions to distinguish the individual Lambda functions and SQS queues being monitored.


**Dashboard Widget Configurations**

**Widget 1: Lambda Invocation Activity**

I configured the Lambda Invocation Activity widget to display the number of invocations across the six Lambda functions.

This metric helps me review how frequently each function is being invoked and provides visibility into application execution activity across the architecture.

| **Configuration** | **Setting** | 
| ---- | ----- | 
| Namespace | AWS/Lambda | 
| Metric | Invocations | 
| Statistic | Sum | 
| Period | 5 minutes | 
| Dimension | FunctionName | 
| Resources | Six Nexora Lambda functions | 
| Widget type | Line graph | 

The six functions included are:

- `OrderIngestionLambda`

- `FulfillmentWorkerLambda`

- `AnalyticsWorkerLambda`

- `NotificationWorkerLambda`

- `GeneratePresignedURLLambda`

- `ProcessImageLambda` 

**Widget 2: Lambda Execution Errors**

I configured the Lambda Execution Errors widget to display failed Lambda executions across the Nexora functions.

This metric helps identify functions experiencing execution failures and provides a starting point for investigating the corresponding CloudWatch log streams.


| **Configuration** | **Setting** | 
| ------ | ----- | 
| Namespace | AWS/Lambda | 
| Metric | Errors | 
| Statistic | Sum | 
| Period | 5 minutes | 
| Dimension | FunctionName | 
| Resources | Six Nexora Lambda functions | 
| Widget type | Line graph | 

**Widget 3: Lambda Throttling**

I configured the Lambda Throttling widget to monitor invocation requests that were throttled.

This provides visibility into potential concurrency-related execution constraints that could affect the processing of incoming orders, asynchronous events, or uploaded media.

| **Configuration** | **Setting** | 
| ----- | ----- | 
| Namespace | AWS/Lambda | 
| Metric | Throttles | 
| Statistic | Sum | 
| Period | 5 minutes | 
| Dimension | FunctionName | 
| Resources | Six Nexora Lambda functions | 
| Widget type | Line graph |

**Widget 4: SQS Queue Backlog**

I configured the SQS Queue Backlog widget to monitor the approximate number of visible messages waiting to be received from the three main processing queues.

A growing number of visible messages may indicate that downstream Lambda consumers are not processing messages at the rate they are being delivered.

| **Configuration** | **Setting** | 
| ----- | ----- | 
| Namespace | AWS/SQS | 
| Metric | ApproximateNumberOfMessagesVisible | 
| Statistic | Maximum | 
| Period | 5 minutes | 
| Dimension | QueueName | 
| Resources | `NexoraFulfillmentQueue`, `NexoraAnalyticsQueue`, `NexoraNotificationQueue` | 
| Widget type | Line graph |


![NexoraDashboardWidget](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-commerce-dashboard-widget.png)


## Configuring Amazon CloudWatch Alarms

I configured CloudWatch alarms to monitor four operational conditions across the Nexora architecture:

- Lambda function execution errors.

- Lambda invocation throttling.

- Messages accumulating in SQS dead-letter queues.

- Message backlogs in the three main SQS processing queues.

I created individual alarms for the relevant Lambda functions and SQS queues so that an issue can be associated with the affected resource rather than being hidden within a single aggregate alarm.

### Lambda Function Error Alarms

The `Errors` metric records the number of function invocations that result in an error. When the metric reaches or exceeds the configured threshold, the corresponding alarm transitions to the ALARM state.

This allows me to identify execution failures across both the order management and media processing workflows.

**Alarm names**

| **Lambda function** | **CloudWatch alarm** | 
| ------ | ------ | 
| `OrderIngestionLambda` | `Nexora-OrderIngestion-Lambda-Errors` | 
| `AnalyticsWorkerLambda` | `Nexora-Analytics-Lambda-Errors` | 
| `FulfillmentWorkerLambda` | `Nexora-Fulfillment-Lambda-Errors` | 
| `NotificationWorkerLambda` | `Nexora-Notification-Lambda-Errors` | 
| `ProcessImageLambda` | `Nexora-ImageProcessing-Lambda-Errors` | 
| `GeneratePresignedURLLambda` | `Nexora-PresignedURL-Lambda-Errors` | 


**Alarm configuration**

| **Configuration** | **Setting** | 
| ----- | ---- | 
| AWS namespace | AWS/Lambda | 
| Metric | Errors | 
| Dimension | FunctionName | 
| Statistic | Sum | 
| Period | 5 minutes (300 seconds) | 
| Comparison operator | Greater than or equal to | 
| Threshold | 1 | 
| Evaluation periods | 1 | 
| Datapoints to alarm | 1 out of 1 | 
| Missing data | Treat as not breaching | 

**How the alarm works:** If a Lambda function records at least one error during the five-minute evaluation period, its corresponding alarm enters the ALARM state.

![LambdaFunctionErrorAlarms](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-ecommerce-cloudwatch-lambda-errors.png)



### Lambda Function Throttling Alarms

Throttling occurs when Lambda cannot accept an invocation because an applicable concurrency limit or execution-capacity constraint has been reached.

I selected the Throttles metric because it provides visibility into throttled invocation requests, helping me identify potential capacity constraints that could affect the processing workflows.

**Alarm names**

| **Lambda function** | **CloudWatch alarm** | 
| ----- | ------ | 
| `OrderIngestionLambda` | `Nexora-OrderIngestion-Lambda-Throttles` | 
| `AnalyticsWorkerLambda` | `Nexora-Analytics-Lambda-Throttles` | 
| `FulfillmentWorkerLambda` | `Nexora-Fulfillment-Lambda-Throttles` | 
| `NotificationWorkerLambda` | `Nexora-Notification-Lambda-Throttles` | 
| `ProcessImageLambda` | `Nexora-ImageProcessing-Lambda-Throttles` | 
| `GeneratePresignedURLLambda` | `Nexora-PresignedURL-Lambda-Throttles` |

**Alarm configuration**

| **Configuration** | **Setting** | 
| ----- | ----- | 
| AWS namespace | AWS/Lambda | 
| Metric | Throttles | 
| Dimension | FunctionName | 
| Statistic | Sum| 
| Period | 5 minutes (300 seconds) | 
| Comparison operator | Greater than or equal to | 
| Threshold | 1 | 
| Evaluation periods | 1 | 
| Datapoints to alarm | 1 out of 1 | 
| Missing data | Treat as not breaching | 

**How the alarm works:** If a Lambda function records at least one throttled invocation during the five-minute evaluation period, its corresponding alarm enters the ALARM state.

![LambdaFunctionThrottlingAlarms](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-ecommerce-cloudwatch-lambda-throttles.png)


### SQS Dead-Letter Queue (DLQ) Backlog Alarms

When a message repeatedly fails processing and exceeds the configured SQS redrive policy's `maxReceiveCount`, SQS moves the message to its associated dead-letter queue.

I used the `ApproximateNumberOfMessagesVisible` metric to detect when messages accumulate in these DLQs. The alarm threshold is set to one message because the appearance of a message in a DLQ indicates that the normal processing path has failed and requires investigation.

These alarms help me identify failed processing operations and determine when message inspection, troubleshooting, or recovery through the SQS redrive mechanism may be required.


**Alarm names and monitored queues**

| **Dead-letter queue** | **CloudWatch alarm** | 
| ------ | ------ | 
| `NexoraFulfillmentDLQ` | `Nexora-Fulfillment-DLQ-Alarm` | 
| `NexoraAnalyticsDLQ` | `Nexora-Analytics-DLQ-Alarm` | 
| `NexoraNotificationDLQ` | `Nexora-Notification-DLQ-Alarm` | 


**Alarm configuration**

| **Configuration** | **Setting** | 
| ------ | ------ | 
| AWS namespace | AWS/SQS | 
| Metric | `ApproximateNumberOfMessagesVisible` | 
| Dimension | QueueName | 
| Statistic | Maximum | 
| Period | 5 minutes (300 seconds) | 
| Comparison operator | Greater than or equal to | 
| Threshold | 1 message | 
| Evaluation periods | 1 | 
| Datapoints to alarm | 1 out of 1 | 
| Missing data | Treat as not breaching | 

**How the alarm works**: When at least one visible message is detected in a monitored DLQ during the evaluation period, its corresponding alarm enters the ALARM state.


![SQSDLQAlarms](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-ecommerce-cloudwatch-dlq-alarm.png)


### SQS Main Queue Backlog Alarms

These queues receive order events distributed through the `NexoraOrderEvents` SNS topic and deliver them to their respective downstream processing functions.

A growing queue backlog may indicate that messages are arriving faster than the consumer functions can process them, or that a consumer is experiencing execution or integration problems.

I configured a threshold of more than 50 visible messages to identify significant message accumulation without triggering an alarm for every small increase in queue depth.

**Alarm names and monitored queues**

| **SQS processing queue** | **CloudWatch alarm** | 
| ------ | ------ | 
| `NexoraNotificationQueue` | `Nexora-Notification-Queue-Backlog` | 
| `NexoraAnalyticsQueue` | `Nexora-Analytics-Queue-Backlog` | 
| `NexoraFulfillmentQueue` | `Nexora-Fulfillment-Queue-Backlog` | 


**Alarm configuration**

| **Configuration** | **Setting** | 
| ------ | ------ | 
| AWS namespace | AWS/SQS | 
| Metric | `ApproximateNumberOfMessagesVisible` | 
| Dimension | QueueName | 
| Statistic | Maximum | 
| Period | 5 minutes (300 seconds) | 
| Comparison operator | Greater than | 
| Threshold | 50 messages | 
| Evaluation periods | 1 | 
| Datapoints to alarm | 1 out of 1 | 
| Missing data | Treat as not breaching | 

**How the alarm works:** When the approximate number of visible messages in a monitored queue exceeds 50 during the evaluation period, its corresponding alarm enters the ALARM state.

This allows me to identify which processing queue is accumulating messages and investigate the associated worker function or downstream processing dependency.

![SQSMainQueueBacklogAlarms](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/nexora-ecommerce-cloudwatch-queue-backlog.png)


## CloudWatch Alarm States

CloudWatch alarms use three main states to communicate the condition of a monitored metric.

| **Alarm state** | **Meaning** | 
| ------ | ------ | 
| `OK` | The monitored metric is not breaching the configured threshold | 
| `ALARM` | The monitored metric has breached the configured threshold | 
| `INSUFFICIENT_DATA` | CloudWatch does not have enough metric data to determine the alarm state | 

For the alarms configured in Nexora, I selected **Treat missing data as not breaching**. This means missing metric datapoints are treated as non-breaching when CloudWatch evaluates the alarm.

This setting does not prove that a resource is healthy when no metric data is available. I therefore need to distinguish between an `OK` state and an `INSUFFICIENT_DATA` state when reviewing the monitoring dashboard.


## Operational Outcome

By integrating CloudWatch Logs, CloudWatch dashboards, CloudWatch alarms, and Amazon SNS notifications, I established a centralized monitoring approach for the Nexora Commerce architecture.

The implementation provides:

- **Centralized logging**: A dedicated CloudWatch log group for each Lambda function, supporting investigation of runtime errors and application execution activity.

- **Lambda execution visibility:** Metrics for invocation activity, execution errors, and throttled requests across the six functions.

- **Queue monitoring:** Visibility into message accumulation across the three main SQS queues.

- **Failure detection:** Dedicated alarms for messages entering the three dead-letter queues.

- **Operational notifications:** A dedicated SNS topic for distributing CloudWatch alarm notifications to a confirmed email subscription once the alarm actions are connected.

- **Troubleshooting support:** A centralized dashboard and corresponding log groups to help identify affected resources and investigate processing issues.

This monitoring layer complements the event-driven architecture by making execution failures, throttling, and message accumulation easier to identify and investigate. It also provides a foundation for extending operational monitoring as the Nexora platform grows.









