## Nexora E-Commerce: Automated Order Processing & Media Processing Serverless Architecture

This project demonstrates the design and implementation of a serverless, event-driven e-commerce platform built on Amazon Web Services (AWS). The solution automates core e-commerce operations, including order ingestion, fulfillment coordination, analytics processing, notification event handling, product media uploads, and intelligent image inspection.

I designed and implemented the architecture using AWS managed services, including Amazon S3, Amazon CloudFront, Amazon API Gateway, AWS Lambda, Amazon DynamoDB, Amazon SNS, Amazon SQS, Amazon Rekognition, and Amazon CloudWatch. The solution leverages asynchronous messaging, event-driven workflows, and serverless computing to establish a loosely coupled, distributed application with improved scalability, operational resilience, and workload isolation.

## Project Overview: 

Nexora Commerce Ltd. is a fast-growing online retail company selling consumer electronics, fashion accessories, household products, and lifestyle goods through its e-commerce platform.

As the business expands, increasing customer orders, product media uploads, fulfillment activities, and customer communication requirements place additional demands on its existing application infrastructure.

The existing application relies heavily on manual order processing and tightly coupled application components, creating several operational challenges:

- **Order Processing Delays:** Centralized order processing creates bottlenecks during periods of increased customer activity.

- **Limited Scalability:** Growing traffic and transaction volumes place additional demands on the existing application infrastructure.

- **Media Management Risks:** Uploaded product images are not automatically inspected for potentially inappropriate content, introducing content moderation and platform integrity risks.

- **Limited Operational Visibility:** Insufficient separation of processing workloads makes it difficult to monitor individual application components and identify processing failures.

- **Notification Reliability**: Failures in notification-related workloads can disrupt communication processes and potentially affect other application components.

## The Business Objective

Nexora Commerce required a more scalable and reliable cloud infrastructure to automate its growing e-commerce operations and address the limitations associated with centralized order processing, manual media inspection, and tightly coupled application components.

As the AWS Cloud/DevOps Engineer responsible for delivering the solution, I designed and implemented a serverless, event-driven AWS architecture to automate these operations, decouple application components, and improve communication between distributed workloads.

I adopted AWS managed services and asynchronous messaging patterns to establish independent processing workflows. This architectural approach supports workload scalability, failure isolation through message queues and Dead-Letter Queues (DLQs), and reduced operational overhead associated with provisioning and managing traditional application servers.

## My Role and Responsibilities

As the AWS Cloud/DevOps Engineer responsible for the project, I led the architectural design, infrastructure provisioning, application implementation, service integration, and testing of the platform.

My responsibilities included:

- **AWS Architecture Design:** Designed the cloud architecture and defined service integrations, communication patterns, and application workflows.

- **Infrastructure Provisioning:** Provisioned and configured AWS resources required to support the application infrastructure.

- **Serverless Application Development**: Developed and deployed Python-based serverless applications using AWS Lambda.

- **Event-Driven Integration:** Implemented asynchronous messaging workflows using Amazon SNS and Amazon SQS to decouple order ingestion from downstream processing.

- **Identity and Access Management:** Configured IAM execution roles, identity-based policies, and resource permissions following the principle of least privilege.

- **Fault Tolerance and Recovery:** Implemented Dead-Letter Queues (DLQs), configured message redrive policies, and validated message recovery.

- **Monitoring and Observability**: Implemented Amazon CloudWatch logging and monitoring to provide operational visibility into application execution and processing activities.

- **Testing and Troubleshooting:** Conducted integration testing, resolved configuration and permission issues, and validated end-to-end application workflows.


## The Solution Architecture Overview

I designed the architecture around two primary application workflows: **Order Ingestion and Processing** and **Product Media Upload and Inspection**. Both workflows use a shared frontend application and a centralized API Gateway REST API, while maintaining independent backend processing paths. The architecture combines synchronous API request handling with asynchronous event-driven processing to separate customer-facing operations from downstream application workloads

![Nexora-Ecommerce-Architecture](nexora-ecommerce-cloud-solution/nexora-ecommerce-architecture/nexora-ecommerce-architecture.drawio.png)


## Architecture and Data Flow

The Nexora E-Commerce platform operates through two primary serverless workflows: **Order Ingestion and Processing** and **Product Media Upload and Inspection**. Both workflows are integrated with a web frontend delivered through Amazon CloudFront and uses AWS managed services to handle application requests, process data, and maintain operational visibility.

I designed the workflows to operate independently, allowing order transactions and media uploads to be processed without creating unnecessary dependencies between application components.


## Nexora Commerce Order Ingestion and Processing Workflow

I designed the order processing infrastructure around an asynchronous, event-driven messaging pattern to separate order ingestion from downstream fulfillment, analytics, and notification workloads.

I selected Amazon SNS and Amazon SQS to implement a publish-subscribe messaging architecture, allowing multiple independent consumers to receive and process the same order event without introducing direct dependencies between application components. Each SQS queue has a dedicated Dead-Letter Queue (DLQ) configured through its redrive policy to isolate messages that repeatedly fail processing after the configured maximum receive attempts.

This architecture separates order ingestion from downstream processing, supports independent workload execution, and improves failure isolation across the order management infrastructure.

Detailed implementation and service provisioning: [nexora-ecommerce-order-management](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/README.md)


## Nexora Product Media Upload and Inspection Workflow

I designed the product media processing infrastructure to automate product image uploads, content inspection, and classification using Amazon S3, AWS Lambda, and Amazon Rekognition.

I implemented a presigned URL upload mechanism to allow the frontend to upload images directly to Amazon S3 without exposing AWS credentials or routing the actual file transfer through the backend Lambda function.

This workflow introduces automated media inspection while maintaining separation between file uploads and downstream image processing.

Detailed implementation and service provisioning: [nexora-ecommerce-media-upload-processing](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/README.md)



## Nexora Commerce Frontend Delivery and Backend API Integration

The frontend application is hosted in an Amazon S3 bucket and delivered to users through Amazon CloudFront. I configured CloudFront with Origin Access Control (OAC) to securely access the frontend S3 origin without requiring the bucket to be publicly accessible.

I provisioned a single Amazon API Gateway REST API, `NexoraCommerceAPI`, to expose the backend endpoints used by both application workflows.

The API provides two primary resource paths:

| **API Resource** | **HTTP Method** | **Lambda Integration** | 
| --- | ---- | ---- | 
| `/orders` | POST | `OrderIngestionLambda` | 
| `/upload-url` | POST | `GeneratePresignedURLLambda` | 

**Frontend delivery flow:**

Amazon S3 (Frontend Hosting) → Amazon CloudFront (OAC) → User Browser

**Backend API communication:**

User Browser → Amazon API Gateway (`NexoraCommerceAPI`) → Appropriate AWS Lambda Function

Detailed implementation and service provisioning: [nexora-ecommerce-frontend-backend-implementation](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/README.md)


## Nexora Commerce CloudWatch Monitoring, Logging and Operational Visibility

I integrated Amazon CloudWatch into the Nexora Commerce architecture to provide centralized logging, monitoring, and operational visibility across the serverless application components.

This implementation provides an operational foundation for troubleshooting application failures, investigating service execution, monitoring asynchronous workflows, and identifying issues that could affect order processing and media inspection.

Detailed implementation and service provisioning: [nexora-ecommerce-cloudwatch](nexora-ecommerce-cloud-solution/nexora-ecommerce-cloudwatch/README.md)


## AWS Services and Their Roles in the Solution

*I selected, provisioned, configured, and integrated the following AWS services to support the platform's application workflows, infrastructure requirements, security, and operational needs*S

| **AWS Service** | **Role in the Solution** |
|---|---|
| **Amazon CloudFront** | Delivers the frontend application globally and securely accesses the frontend S3 origin using Origin Access Control (OAC) |
| **Amazon S3** | Hosts the frontend application files and provides object storage for uploaded product images |
| **Amazon API Gateway** | Exposes REST API endpoints and integrates incoming HTTP requests with the appropriate Lambda functions |
| **AWS Lambda** | Executes Python-based serverless business logic across order ingestion, fulfillment, analytics, notification event handling, presigned URL generation, and image inspection |
| **Amazon DynamoDB** | Stores order records, order processing statuses, analytics records, and image inspection results |
| **Amazon SNS** | Publishes order events and distributes them to subscribed SQS queues using a publish-subscribe messaging pattern |
| **Amazon SQS** | Provides asynchronous message buffering and workload decoupling through independent processing queues and dedicated Dead-Letter Queues (DLQs) |
| **Amazon Rekognition** | Analyses uploaded product images using object and label detection and content moderation capabilities |
| **Amazon CloudWatch** | Collects Lambda execution logs and provides monitoring and operational visibility into application activities, metrics, and processing failures |
| **AWS IAM** | Controls access between AWS services through execution roles, identity-based policies, and resource permissions, following the principle of least privilege |


## Nexora Commerce Architecture Integration Testing and Validations

Following the provisioning and configuration of the individual components of the Nexora Commerce architecture, I conducted component-level and end-to-end integration tests to validate service functionality, communication between AWS resources, and the successful execution of the application's business workflows.

The testing activities and their corresponding implementation evidence are documented in the following sections:

- **Frontend and Backend Integration Testing**

Validated the connectivity between the customer-facing frontend application and the AWS backend services. Testing covered order submission, presigned URL generation, direct image uploads to Amazon S3, and the initiation of the image inspection and moderation workflow.

Detailed Testing Documentation: [frontend-backend-integration-testing-and-validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/README.md)


- **Order Management Backend Testing and Validation**

Conducted backend testing of the order management workflow to validate order ingestion, DynamoDB persistence, SNS event publication, SQS message distribution, and downstream Lambda processing. I also simulated message-processing failures to validate Dead-Letter Queue (DLQ) handling and message redrive operations.

Detailed Testing Documentation: [order-management-backend-testing-and-validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/order-management-backend-testing-and-validation/README.md)


- **Media Upload Processing Backend Testing and Validation**

Validated the backend media-processing workflow, including S3 event triggering, automated image inspection, label detection, and content moderation using Amazon Rekognition. I also tested image uploads that produced moderation findings to verify that flagged images were correctly identified and their inspection results recorded.

Detailed Testing Documentation: [media-upload-processing-backend-testing-and-validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/media-upload-processing-backend-testing-and-validation/README.md)


## Challenges Encountered and Technical Resolutions

The challenges encountered during the development and integration of Nexora Commerce, along with the troubleshooting steps taken and the resolutions implemented, are summarized below

*Detailed technical investigations, corrective actions, and validation results are documented here:*

[frontend-backend-integration-challenges-and-troubleshooting](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/README.md)

[media-upload-processing-challenges-and-troubleshooting](nexora-ecommerce-cloud-solution/nexora-ecommerce-media-upload-processing/challenges-and-troubleshooting/README.md)

[order-management-challenges-and-troubleshooting](/nexora-ecommerce-cloud-solution/nexora-ecommerce-order-management/challenges-and-troubleshooting/README.md)


| **Challenge** | **Technical area** | **Resolution** | 
| ----- | ----- | ----- | 
| Missing S3 upload permission | IAM and S3 | Corrected `s3:PutObject` permission on the media intake bucket's `uploads/` prefix |
| Incorrect frontend request parameters | API Gateway and Lambda | Corrected `fileName/fileType` to `file_name/content_type` | 
| Image inspection failure | S3 and Rekognition | Investigated `InvalidS3ObjectException` and corrected the relevant object-access and processing configuration | 
| Fulfillment message parsing | SNS, SQS and Lambda | Corrected extraction of `order_id` from the SNS notification envelope | 
| Frontend CORS errors | Browser, API Gateway and Lambda | Used Developer Tools Network and Console panels to investigate and correct duplicate CORS headers | 
| Lambda service permissions | IAM and AWS integrations | Reviewed execution roles, IAM policies and Lambda resource-based invocation permissions | 


## Key Learnings and Technical Skills Demonstrated

Through the design, implementation, and testing of Nexora Commerce, I gained practical experience in AWS cloud engineering, serverless architecture, infrastructure integration, and operational troubleshooting.

Key technical skills demonstrated include:

- **AWS Cloud Architecture:** Designing scalable, loosely coupled, event-driven serverless solutions.
- **Serverless Computing:** Developing Python-based AWS Lambda functions and integrating API Gateway endpoints.
- **Event-Driven Processing:** Implementing SNS, SQS, asynchronous message processing, and Dead-Letter Queues (DLQs).
- **Database Management:** Configuring DynamoDB tables for transactional order records, analytics, and image inspection results.
- **Cloud Storage and Content Delivery:** Implementing S3 storage, presigned URL uploads, and CloudFront distribution.
- **Cloud Security:** Applying IAM least-privilege permissions, Lambda execution roles, resource-based policies, and secure service-to-service communication.
- **Image Processing:** Integrating Amazon Rekognition for automated image moderation and label detection.
- **Monitoring and Troubleshooting:** Using Amazon CloudWatch Logs to monitor Lambda execution, investigate errors, and validate processing outcomes.
- **Testing and Validation:** Performing API testing, frontend integration testing, failure simulation, and end-to-end workflow validation.

## Project Outcomes

Successfully designed, implemented, and validated an AWS serverless e-commerce solution with two independently integrated workflows:

**Order Management**
- Automated order ingestion, validation, and DynamoDB persistence.
- SNS-to-SQS event distribution for independent fulfillment, analytics, and notification processing.
- Dead-Letter Queue configuration and message redrive testing for failure handling and recovery.

**Media Upload and Inspection**
- Secure image uploads using time-limited S3 presigned URLs.
- Automated image inspection through Amazon Rekognition.
- Moderation and label detection with inspection results persisted in DynamoDB.

**Infrastructure and Operations**
- CloudFront-hosted frontend integrated with API Gateway and backend Lambda functions.
- IAM least-privilege security and service integration permissions.
- CloudWatch logging and operational visibility.
- Successful backend and frontend end-to-end testing.

The project demonstrates practical implementation of scalable cloud infrastructure, asynchronous processing, automation, security, reliability, and troubleshooting using AWS managed services.

## Future Improvements

Potential enhancements to extend the solution include:

- **CI/CD Automation:** Implement GitHub Actions for automated testing and deployment of Lambda functions and frontend assets.
- **Infrastructure as Code:** Provision and manage AWS resources using Terraform or AWS CloudFormation.
- **Enhanced Monitoring:** Create CloudWatch dashboards and alarms for Lambda failures, throttling, SQS queue backlogs, and DLQ message accumulation.
- **Notification Delivery:** Integrate Amazon SES or Amazon SNS notifications for actual customer email or SMS delivery.
- **Authentication and Authorization:** Implement Amazon Cognito for secure customer registration, authentication, and API access control.
- **Infrastructure Security:** Extend security monitoring with AWS Config, GuardDuty, and IAM Access Analyzer.

## Conclusion

Nexora Commerce demonstrates my practical ability to design and implement AWS serverless infrastructure, integrate managed cloud services, automate application workflows, and apply cloud security best practices.

Through this project, I applied Python, AWS Lambda, event-driven architecture, IAM, cloud storage, database management, monitoring, and troubleshooting to build and validate a functional cloud-based e-commerce solution.

The project represents a practical step in my development as an AWS Cloud and DevOps Engineer, with a focus on scalable infrastructure, automation, security, and operational reliability.


