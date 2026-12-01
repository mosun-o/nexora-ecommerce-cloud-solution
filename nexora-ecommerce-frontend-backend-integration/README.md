## Nexora Commerce: Frontend and Backend Services Configuration, Integration and Implementation

*This section documents how I developed, deployed, configured and integrated the Nexora Commerce frontend application with its AWS backend services*


### The Frontend Application Implementation

I implemented the Nexora Commerce frontend application using HTML, CSS and JavaScript to provide a customer-facing interface for order submission and product image uploads.

The frontend communicates with the AWS backend through Amazon API Gateway, which invokes the appropriate AWS Lambda functions to handle customer requests and initiate the corresponding processing workflows.

I designed the application to support two core business workflows:

- **Order ingestion and processing:** Customers submit order details through the frontend. The backend validates the request, stores the order in Amazon DynamoDB and publishes an event to Amazon SNS. SNS distributes the event to independent Amazon SQS queues, allowing separate Lambda workers to handle fulfillment, analytics and notification processing.

- **Media upload and image processing:** Customers select product images through the frontend. The application requests a temporary presigned S3 upload URL from the backend and uses the returned URL to upload the image directly to Amazon S3. An S3 object-created event subsequently triggers an image-processing Lambda function, which uses Amazon Rekognition to inspect the uploaded image and stores the processing results in DynamoDB.

I used the browser Fetch API to send HTTP requests to the API Gateway endpoints, handle backend responses, validate customer input and display success or error messages.

I also implemented reusable JavaScript helper functions for response parsing, message display and error handling to maintain consistent communication between the frontend and backend.


**Frontend and Backend API Integration**

The JavaScript application communicates with the AWS backend through the following API Gateway endpoints:


| **API Gateway Endpoint** | **Backend Lambda Function** | **Purpose** | 
| ------ | ------ | ------ | 
| `POST /orders` | `OrderIngestionLambda` | Receives customer order details for validation, DynamoDB storage and SNS event publication |

| `POST /upload-url` | `GeneratePresignedURLLambda` | Generates a temporary presigned S3 URL that allows the frontend to upload images directly to the media intake bucket | 


The frontend does not directly invoke the backend Lambda functions. Instead, API Gateway provides the HTTP interface through which customer requests are received and routed to the appropriate Lambda function.


![Nexora-Ecommerce-Frontend-Application-Interface](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-cloudfront/nexora-ecommerce-cloudfront-frontpage.png)

**Frontend and Backend Data Flow:**

The frontend communicates with the AWS backend through two independent application workflows. This separation allows customers to interact with the application without directly accessing the underlying processing services.


**Order Submission Workflow:** 

- The customer enters their customer ID and order amount through the frontend order submission form

- JavaScript validates the submitted information and sends an HTTP POST request to the API Gateway `POST /orders` endpoint

- API Gateway invokes `OrderIngestionLambda`

- The Lambda function validates the request, generates an order ID and stores the order record in `NexoraCommerceDB`

- The function publishes the order event to the `NexoraOrderEvents` SNS topic.

- SNS distributes the event to the configured SQS queues for fulfillment, analytics and notification processing

- The corresponding Lambda workers consume the messages and perform their assigned operations

- API Gateway returns the initial order submission response to the frontend, where JavaScript displays the generated order ID

The frontend response confirms that the initial order ingestion request was accepted and processed successfully. It does not indicate that all asynchronous downstream operations have completed



**Image Upload and Processing Workflow:**

- The customer selects an image through the frontend upload form

- JavaScript validates the selected file's format and size before initiating the upload request

- The frontend sends the file name and content type to the API Gateway `POST /upload-url` endpoint

- API Gateway invokes `GeneratePresignedURLLambda`, which generates a temporary presigned S3 PUT URL

- The Lambda function returns the presigned URL and object key to the frontend

- JavaScript uses the presigned URL to upload the image directly to the Nexora media intake S3 bucket

- Amazon S3 generates an object-created event after the image is uploaded

- The event invokes `ProcessImageLambda`, which uses Amazon Rekognition to detect image labels and moderation findings

- The processing function stores the image inspection results and processing status in NexoraCommerceDB

The frontend confirms successful file upload separately from the subsequent image inspection process.


[Frontend JavaScript Source Code](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/app.js)



### The Application HTML File

I developed the frontend interface using HTML to define the structure and content of the Nexora Commerce web application.

The HTML file provides the customer-facing forms and interface elements required to interact with the application's order management and image upload functionalities.

I defined the order submission form with customer ID and order amount input fields. I also implemented the image upload form, allowing customers to select product images for processing.

The HTML structure includes submission buttons and response display elements that JavaScript uses to capture customer interactions and dynamically display the results of backend requests.

I connected the HTML elements to the JavaScript application through their respective element IDs. This allows the application logic to retrieve customer input, handle form submissions and update the interface with success or error messages.

**Key interface components:**

- Order submission form

- Customer ID and order amount input fields

- Image selection and upload form

- Order and image upload submission buttons

- Response elements for displaying success and error messages


[Frontend HTML Source Code](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/index.html)



### The Application CSS File

I implemented the frontend styling using CSS to define the visual presentation, layout and appearance of the Nexora Commerce web interface.

The stylesheet controls the presentation of the application components, including the order submission form, image upload section, input fields, buttons and response messages.

I used CSS to maintain consistent spacing, alignment, typography, colors and component styling across the application. I also applied visual distinctions to success and error messages to make application feedback easier for customers to identify.

I maintained the stylesheet separately from the HTML structure and JavaScript application logic, allowing the presentation layer to be modified without changing the underlying application functionality.

[Frontend CSS Source Code](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/styles.css)


### Provisioning and Configuring the Frontend Amazon S3 Bucket

I provisioned an Amazon S3 bucket to store the Nexora Commerce frontend application files, including the HTML, CSS and JavaScript components.

I selected Amazon S3 for frontend asset storage because it provides durable, scalable and cost-effective object storage without requiring a dedicated web server or continuously running compute infrastructure.

The S3 bucket serves as the origin for the Amazon CloudFront distribution. Rather than exposing the bucket directly to the internet, I integrated it with CloudFront using Origin Access Control (OAC).

This configuration allows CloudFront to retrieve the frontend application objects while keeping the underlying S3 bucket private. It separates frontend content storage from public content delivery and avoids granting direct public access to the bucket. 


**S3 Bucket Configuration**

| **Configuration** | **Setting** | 
| ------- | ------- | 
| Bucket name | `nexora-frontend-mosun-o`| 
| AWS Region | us-east-1 | 
| Object Ownership | Bucket owner enforced | 
| Block Public Access | Enabled | 
| Bucket Versioning | Enabled | 
| Default Encryption | Server-side encryption with Amazon S3 managed keys (SSE-S3) | 
| Static Website Hosting | Disabled | 
| Origin Access Control | Integrated with CloudFront | 


*I kept S3 static website hosting disabled because I used the S3 bucket's REST API endpoint as the CloudFront origin rather than an S3 website endpoint. CloudFront handles public content delivery and HTTPS access*


**Deploying the Frontend Application Files**

After provisioning the bucket, I uploaded the frontend application files to the S3 bucket.

The uploaded objects included:

- `index.html`: Defines the structure of the customer-facing application.

- `styles.css:` Controls the frontend layout and visual presentation.

- `app.js`: Implements the frontend application logic and communication with the AWS backend.

![Frontend-S3-Bucket-Objects](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-s3-bucket/nexora-ecommerce-frontend-s3-bucket.png)


**Bucket Security and Access Control**

I enabled all four Amazon S3 Block Public Access settings to prevent public access through bucket policies or access control lists.

I also configured Object Ownership as **Bucket owner enforced**, which disables ACL-based access management and ensures that access is controlled through IAM policies and the bucket policy.

To allow CloudFront to retrieve the frontend application files without making the bucket public, I configured an S3 bucket policy that grants the CloudFront service principal permission to retrieve objects through the designated distribution.

**Configuring the S3 Bucket Policy for CloudFront Access**

I configured the bucket policy to authorize the CloudFront distribution to perform the `s3:GetObject` action on objects within the frontend bucket.

The policy uses the CloudFront service principal and an `AWS:SourceArn` condition to restrict access to the designated CloudFront distribution.

The main policy configuration: 

| **Policy Configuration** | **Implementation** | 
| ------ | ----- | 
| Principal | `cloudfront.amazonaws.com` | 
| Effect | Allow | 
| Action | `s3:GetObject` | 
| Resource | `arn:aws:s3:::nexora-frontend-mosun-o/*` | 
| Condition | `AWS:SourceArn` restricted to the CloudFront distribution ARN | 

This restriction ensures that the designated CloudFront distribution is authorized to retrieve frontend objects without granting direct public access to the S3 bucket.

[S3-Bucket-Policy](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-s3-bucket/nexora-frontend-s3-bucket-policy.json)


### Provisioning and Configuring Amazon CloudFront

I provisioned an Amazon CloudFront distribution to deliver the Nexora Commerce frontend application to customers over the internet.

I configured CloudFront to use the private frontend S3 bucket as its origin. The distribution retrieves the application files from S3 and delivers them through CloudFront edge locations.

I selected CloudFront because it provides a globally distributed content delivery network, supports HTTPS delivery and reduces the need for customers to retrieve static application files directly from the S3 origin.

I also configured Origin Access Control (OAC) to secure communication between CloudFront and the S3 bucket. This ensures that CloudFront can retrieve the frontend files while the underlying S3 bucket remains private.

**The deployed Nexora Commerce frontend is accessible through the CloudFront distribution domain:**

https://d1oedsop0wdy6a.cloudfront.net


**CloudFront distribution configuration:**

| **Configuration** | **Setting** | 
| ---- | ---- | 
| Distribution name | `nexora-ecommerce-frontend-distrubution` | 
| Distribution type | Single website configuration | 
| Origin type | Amazon S3 | 
| Origin domain | Frontend S3 bucket REST endpoint | 
| Origin Access | Origin Access Control (OAC) | 
| Viewer Protocol Policy | Redirect HTTP to HTTPS | 
| Default Root Object | `index.html` | 
| Supported HTTP versions | HTTP/2 | 
| Allowed HTTP methods | HEAD, GET | 
| Cache policy | Managed-CachingOptimized |
| Price Class | Use all edge locations | 

**Configuring CloudFront Origin Access Control**

OAC allows CloudFront to authenticate requests to the S3 origin using AWS Signature Version 4 (SigV4), ensuring that requests are signed before they reach the bucket.

| **Configuration** | **Setting** | 
| ---- | ---- | 
| Name | `oac-nexora-frontend-mosun-o.s3.us-east-1.amazonaws.c-mw6ej764s91` | 
| Origin type | S3 | 
| Signing behavior | Sign requests | 
| Signing protocol | SigV4 | 


I associated the OAC with the frontend S3 origin and updated the S3 bucket policy to authorize the designated CloudFront distribution. This integration ensures that the S3 origin accepts authorized requests from CloudFront without requiring public read permissions.

I also configured the CloudFront Viewer Protocol Policy to **Redirect HTTP to HTTPS**. This ensures that customers accessing the frontend through an HTTP request are redirected to the HTTPS version of the application.

![CloudFront-Distribution-OAC-Settings](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-cloudfront/nexora-cloudfront-oac-settings.png)

![CloudFront-Distribution](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-cloudfront/nexora-ecommerce-frontend-cloudfront.png)

**CloudFront and S3 Integration**

The integration between CloudFront and the frontend S3 bucket follows this sequence:

- A customer accesses the Nexora Commerce CloudFront distribution domain.

- CloudFront receives the browser request.

- CloudFront retrieves the requested frontend object from the S3 origin when required.

- OAC signs the origin request using SigV4.

- The S3 bucket policy evaluates the request and authorizes access from the designated distribution.

- S3 returns the requested frontend object to CloudFront.

- CloudFront delivers the content to the customer's browser over HTTPS.

This configuration keeps the S3 bucket private while allowing customers to access the application through the CloudFront distribution.


### Frontend Integration Testing and Validation

I performed end-to-end frontend integration testing to validate the communication between the Nexora Commerce web application and its backend AWS infrastructure.

The objective was to verify that frontend requests were correctly routed to the backend APIs, the appropriate Lambda functions were invoked, and the downstream AWS services processed and persisted the submitted data as expected.


[frontend-backend-integration-testing-and-validation](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/frontend-backend-integration-testing-and-validation/README.md)




