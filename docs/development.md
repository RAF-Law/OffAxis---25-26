# Development Notes

## Files / Folders Explained


### CI-CD Related


It is suggested to have a release branch specifically for continuous deployment.

For more information, please refer to ci-cd.md

## Stripe Configuration

Create a `.env` file in the project root (same level as `manage.py`).

Example:

STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

API keys can be obtained from the Stripe Dashboard:

https://dashboard.stripe.com/

For development, use **Stripe sandbox/test mode**.

## Local Testing with Stripe CLI

Stripe webhooks cannot be triggered directly when running the project locally.  
Instead, the Stripe CLI must be used to forward webhook events to the local server.

### Setup

1. Ensure your Stripe account supports **Stripe Connect**.

2. Download the **Stripe CLI**.

3. Log in using:


stripe login


4. Forward webhook events to the local Django server:


stripe listen --forward-to localhost:8000/stripe/webhook/


Stripe will generate a **webhook signing secret**.

### Environment Variables

Add the webhook signing secret to the `.env` file:


STRIPE_WEBHOOK_SECRET=whsec_...


### Running the Local Test Environment

1. Start the Django development server
2. Run the Stripe CLI webhook forwarder
3. Perform payment actions through the website

Stripe events will be forwarded to the local webhook endpoint.