
## Frontend-to-Backend CORS Configuration and Troubleshooting

During integration of the CloudFront-hosted frontend with the backend API Gateway endpoints, I encountered Cross-Origin Resource Sharing (CORS) errors that prevented the browser from completing certain API requests.

The issue affected communication between the frontend application hosted through Amazon CloudFront and the backend API endpoints.

### Challenge: Browser-based CORS errors and duplicate response headers

During frontend-to-backend integration, I encountered CORS errors that prevented the browser-hosted Nexora Commerce application from successfully communicating with the API Gateway backend.

The issue was particularly noticeable during requests to the `/upload-url` endpoint.

![frontend-application-order-upload-error](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/frontend-application-order-upload-error.png)

![frontend-application-image-upload-error](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/frontend-application-image-upload-error.png)

![CORS-errors](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/CORS-errors.png)

Although the API endpoint was deployed, the browser reported cross-origin request errors. Further investigation revealed that the upload URL resource had duplicate CORS response headers resulting from the way CORS was configured across the API Gateway and Lambda response handling.

### Troubleshooting using Browser Developer Tools

Rather than relying solely on the API response from cURL, I used the browser's Developer Tools to investigate the issue in the actual frontend environment.

![dev-tool-upload-error](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/frontend-dev-tool-upload-error-inspection.png)

I carried out the following checks:

**Console panel**

![dev-tool-network-error](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/frontend-dev-tool-network-error-inspection.png)

![dev-tool-network-order](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/frontend-dev-tool-network-order-inspection.png)

- I opened the browser Developer Tools and inspected the Console panel while reproducing the image upload request.

- I reviewed the browser-generated error messages to establish whether the failure was related to cross-origin restrictions, an unsuccessful API request, or another frontend integration issue.

- The CORS errors indicated that the browser was not accepting the API response because of the cross-origin response configuration.

**Network panel**

- I switched to the Network panel and repeated the upload operation from the frontend.

- I inspected the network requests associated with the `/upload-url` endpoint, paying particular attention to:

- The HTTP method used by the browser.

- The request URL and API resource path.

- The OPTIONS preflight request issued before the actual POST request.

- The HTTP status returned by the preflight request.

- The request headers, including Origin, Access-Control-Request-Method, and Access-Control-Request-Headers.

- The response headers returned by API Gateway and the Lambda integration.

**OPTIONS preflight response inspection**

I examined the OPTIONS response to verify whether the API returned the required CORS headers.

I specifically checked:

`Access-Control-Allow-Origin`

`Access-Control-Allow-Methods`

`Access-Control-Allow-Headers`

The investigation identified duplicate CORS response headers in the upload URL response configuration. This indicated that the CORS headers were being added in more than one response-handling location.

![duplicate-cors-response](nexora-ecommerce-cloud-solution/nexora-ecommerce-frontend-backend-integration/challenges-and-troubleshooting/duplicate-CORS-response-headers.png)

### Resolution

I reviewed the API Gateway OPTIONS method configuration and the Lambda response headers.

I corrected the duplicate header configuration and aligned the allowed origin with the deployed CloudFront frontend domain.

The corrected CORS response configuration included:

| **Header** | **Configured value** | 
| ---- | ---- | 
| Access-Control-Allow-Origin | https://d1oedsop0wdy6a.cloudfront.net | 
| Access-Control-Allow-Methods | OPTIONS, POST | 
| Access-Control-Allow-Headers | Content-Type | 

I then repeated the browser request and inspected the Network panel to confirm that the OPTIONS response returned the expected headers without duplication.

### Validation and outcome

Following the correction, the upload URL endpoint successfully supported browser-based requests from the CloudFront-hosted frontend.

The frontend was subsequently able to request a presigned URL and proceed with the image upload workflow.

This troubleshooting process helped establish the importance of inspecting actual browser network traffic rather than relying exclusively on successful API tests using cURL.