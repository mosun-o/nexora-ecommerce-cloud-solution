
/* =========================================
   NEXORA COMMERCE
   FRONTEND APPLICATION JAVASCRIPT
   ========================================= */


/* 1. API CONFIGURATION */

// Replace YOUR_API_ID with your actual API Gateway ID.
const API_BASE_URL =
    "https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/dev";

// API Gateway resource paths.
const ORDER_ENDPOINT = `${API_BASE_URL}/orders`;
const UPLOAD_URL_ENDPOINT = `${API_BASE_URL}/upload-url`;


/* 2. DOM ELEMENTS */

// Order form elements.
const orderForm = document.getElementById("orderForm");
const customerIdInput = document.getElementById("customerId");
const amountInput = document.getElementById("amount");
const submitOrderBtn = document.getElementById("submitOrderBtn");
const orderResponse = document.getElementById("orderResponse");

// Image upload elements.
const uploadForm = document.getElementById("uploadForm");
const imageFileInput = document.getElementById("imageFile");
const uploadImageBtn = document.getElementById("uploadImageBtn");
const uploadResponse = document.getElementById("uploadResponse");


/* 3. GENERAL HELPER FUNCTIONS */

// Display success or error messages.
function displayMessage(element, message, type = "success") {

    element.textContent = message;

    element.className = type;
}


// Parse API Gateway responses, including Lambda proxy responses.
async function parseResponse(response) {

    const responseText = await response.text();

    let data = {};

    if (responseText) {
        try {
            data = JSON.parse(responseText);
        } catch {
            data = { message: responseText };
        }
    }

    // Handle a Lambda proxy response wrapped in API Gateway.
    if (
        typeof data.body === "string" &&
        data.body.trim().startsWith("{")
    ) {
        try {
            data.body = JSON.parse(data.body);
        } catch {
            // Retain the original body if it is not valid JSON.
        }
    }

    if (!response.ok) {

        const errorMessage =
            data.message ||
            data.body?.message ||
            data.error ||
            `Request failed with HTTP ${response.status}`;

        throw new Error(errorMessage);
    }

    return data;
}


// Extract the actual response body.
function getResponseData(data) {

    return data.body && typeof data.body === "object"
        ? data.body
        : data;
}


/* 4. ORDER SUBMISSION */

// Listen for order form submission.
orderForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    // Collect form values.
    const customerId = customerIdInput.value.trim();
    const amount = Number(amountInput.value);

    // Basic validation.
    if (!customerId || !Number.isFinite(amount) || amount <= 0) {

        displayMessage(
            orderResponse,
            "Please enter a valid Customer ID and order amount.",
            "error"
        );

        return;
    }

    // Prevent repeated submissions.
    submitOrderBtn.disabled = true;
    submitOrderBtn.textContent = "Submitting...";

    orderResponse.textContent = "";
    orderResponse.className = "";

    try {

        // Prepare order payload.
        const orderData = {

            customer_id: customerId,

            total_amount: amount

        };

        // Send order to API Gateway.
        const response = await fetch(ORDER_ENDPOINT, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(orderData)

        });

        const data = await parseResponse(response);
        const result = getResponseData(data);

        // Display order confirmation.
        const orderId =
            result.order_id ||
            result.orderId;

        const message = orderId
            ? `Order submitted successfully! Order ID: ${orderId}`
            : result.message || "Order submitted successfully!";

        displayMessage(
            orderResponse,
            message,
            "success"
        );

        // Reset form after successful submission.
        orderForm.reset();

    } catch (error) {

        console.error("Order submission error:", error);

        displayMessage(
            orderResponse,
            `Order submission failed: ${error.message}`,
            "error"
        );

    } finally {

        submitOrderBtn.disabled = false;
        submitOrderBtn.textContent = "Submit Order";

    }

});


/* 5. IMAGE UPLOAD */

// Listen for image upload form submission.
uploadForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const file = imageFileInput.files[0];

    // Ensure an image is selected.
    if (!file) {

        displayMessage(
            uploadResponse,
            "Please select an image to upload.",
            "error"
        );

        return;
    }

    // Validate image type.
    const allowedTypes = [
        "image/jpeg",
        "image/png"
    ];

    if (!allowedTypes.includes(file.type)) {

        displayMessage(
            uploadResponse,
            "Invalid file type. Please select a JPEG or PNG image.",
            "error"
        );

        return;
    }

    // Optional upload size limit: 5 MB.
    const MAX_FILE_SIZE = 5 * 1024 * 1024;

    if (file.size > MAX_FILE_SIZE) {

        displayMessage(
            uploadResponse,
            "Image is too large. Maximum allowed size is 5 MB.",
            "error"
        );

        return;
    }

    // Prevent duplicate uploads.
    uploadImageBtn.disabled = true;
    uploadImageBtn.textContent = "Uploading...";

    uploadResponse.textContent = "";
    uploadResponse.className = "";

    try {

        /* STEP 1: REQUEST PRESIGNED URL */

        displayMessage(
            uploadResponse,
            "Requesting secure upload URL...",
            "success"
        );

        const urlResponse = await fetch(UPLOAD_URL_ENDPOINT, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                file_name: file.name,

                content_type: file.type

            })

        });

        const urlData = await parseResponse(urlResponse);
        const uploadDetails = getResponseData(urlData);

        // Support common response field names.
        const presignedUrl =
            uploadDetails.upload_url ||
            uploadDetails.uploadUrl ||
            uploadDetails.presigned_url ||
            uploadDetails.url;

        const objectKey =
            uploadDetails.object_key ||
            uploadDetails.objectKey ||
            "";

        if (!presignedUrl) {

            throw new Error(
                "The API did not return a valid presigned upload URL."
            );

        }


        /* STEP 2: UPLOAD IMAGE DIRECTLY TO S3 */

        uploadImageBtn.textContent = "Uploading image...";

        displayMessage(
            uploadResponse,
            "Secure upload URL received. Uploading image to S3...",
            "success"
        );

        const s3Response = await fetch(presignedUrl, {

            method: "PUT",

            headers: {

                "Content-Type": file.type

            },

            body: file

        });

        if (!s3Response.ok) {

            throw new Error(
                `S3 upload failed with HTTP ${s3Response.status}.`
            );

        }


        /* STEP 3: DISPLAY UPLOAD SUCCESS */

        const successMessage = objectKey
            ? `Image uploaded successfully!\nS3 Object: ${objectKey}\nImage processing is now pending.`
            : "Image uploaded successfully! Image processing is now pending.";

        displayMessage(
            uploadResponse,
            successMessage,
            "success"
        );

        // Clear selected file.
        uploadForm.reset();


    } catch (error) {

        console.error("Image upload error:", error);

        displayMessage(
            uploadResponse,
            `Image upload failed: ${error.message}`,
            "error"
        );

    } finally {

        uploadImageBtn.disabled = false;
        uploadImageBtn.textContent = "Upload Image";

    }

});


/* 6. INITIAL APPLICATION MESSAGE */

console.log("Nexora Commerce frontend initialized successfully.");
