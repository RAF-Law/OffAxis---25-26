# Development Notes

Hello, this page contains information of everything you need to know for developing the project. For running locally & deployment & production use, please refer to [Minimal Depoyment Setup](DEPLOYMENT.md).

## Files / Folders Explained

|file name| usage |
|--|--|
| .env | Environment variables necessary for running. It will not be contained in this repo as it includes confidential details. **NEVER PUSH THIS TO GITLAB**.  |
| .gitignore | Files to exclude from Git. Only keep the most important ones and never push stuff like media folder into your repo. |
| db.sqlite3 | This is SQLite database for local development use. Also will not be contained in this repo. |
| LICENSE | You will be discussing this with your customer about how he wish to use this project. It has some legislation use but no code-side effect. |
| requirements.txt | Dependencies required by this project |

The folders follow a conventional Django folder structure, except for that we added in a LastYearProject folder for our own reference.

### CI-CD Related

|file name| usage |
|--|--|
| .dockerignore | Configuration file used by docker to ignore specific files when packing image |
| .flake8 | Flake8 configurations, a python syntax checker |
| .gitlab-ci.yml | Core configuration file for the GitLab CI/CD pipeline. All CI/CD-related stages, jobs, and rules are defined in this file. |
| 0.5.4 etc. | Dependency version number files. |
| bandit.yaml | Used by security test. |
| Dockerfile | Docker configuration file that defines the steps used to build the application image, including installing dependencies and setting up the runtime environment. |
| entrypoint.sh | A startup script executed when the container starts. It performs pre-run tasks such as collecting static files, checking database readiness, conditionally populating data, and finally starting the application service. |
| mkdocs.yml | Configuration file for mkdocs to make documentations. You need to edit this every time you add new pages etc. to documentation. |
| pytest.ini | This is used for integration tests. However, we never really implemented any integration tests. You may utilise it next year. |

It is suggested to have a release branch specifically for continuous deployment.

For more information, please refer to [CI/CD Pipeline](ci-cd.md)

You can temporarily remove them if you regard them as annoying, but you will eventually need something similar during your development process, and they could become handy references.

## Stripe Configuration

Create a `.env` file in the project root (same level as `manage.py`).

Example:

STRIPE_SECRET_KEY=sk_test_...

STRIPE_PUBLIC_KEY=pk_test_...

STRIPE_ACCOUNT_ID=acct_...

STRIPE_WEBHOOK_SECRET_CONNECT=whsec_...

STRIPE_WEBHOOK_SECRET_PLATFORM=whsec_...

The first two API keys can be obtained from the Stripe Dashboard:

https://dashboard.stripe.com/

For development, use **Stripe sandbox/test mode**.

For production use, use normal actual account.

The STRIPE_ACCOUNT_ID is used for populating default artists with dummy accounts.

The latter two can be configured using Stripe Dev webhooks. These will only be used during deployment stage and will not be useful for local dev. The PLATFORM one is configured to listen to payment_intent_succeed (for checkout), while CONNECT one is for account_updated (for artist onboarding). You could find the usage in stripe_webhook view. These two are **different** and depending on the usage they should be listening to different events.

Note: a webhook is something that automatically sends a message to your server when external work completes, so that your server could continue working on corresponding logic.

### Configuring Stripe Webhook

You will need this **only** at the deployment stage.

*(The following instructions are written at the time 23/03/2026, and the actual workflow may change at later time)*

After entering Stripe dashboard, there will be a Developers tab at left-bottom. Click on it and navigate to Webhook section. This is the place where you can configure Stripe Webhooks and check the logs.

You need 2 webhooks up and running.

To configure a webhook for deployment use, do the following:

1. Click on Add destination
2. Choose *Events from* YOUR ACCOUNT
3. Choose *Events* and add payment_intent.succeeded, click on continue
4. *Destination type* Webhook endpoint, click on continue
5. *Endpoint URL* fill it in a fashion of "http(s)://xxxxxx/stripe/webhook", click on create destination
6. View the just created webhook, copy & paste the *Signing secret* to STRIPE_WEBHOOK_SECRET_PLATFORM env variable. Make sure this configuration is in deployment .env not in your local machine.

And similarly:

1. Click on Add destination
2. Choose *Events from* CONNECTED AND V2 ACCOUNTS
3. Choose *Events* and add account_updated, click on continue
4. *Destination type* Webhook endpoint, click on continue
5. *Endpoint URL* fill it in a fashion of "http(s)://xxxxxx/stripe/webhook", click on create destination
6. View the just created webhook, copy & paste the *Signing secret* to STRIPE_WEBHOOK_SECRET_CONNECT env variable. Make sure this configuration is in deployment .env not in your local machine.

As more features being added in, there might be a need to add more events into webhooks.

## Pretix Configuration




## Local Testing with Stripe CLI

Stripe webhooks cannot be triggered directly when running the project locally.  
Instead, the Stripe CLI must be used to forward webhook events to the local server.

Note that Stripe CLI do not distinguish between CONNECT events and PLATFORM events, it forwards everything. So please pay extra attention when configuring Stripe Webhook.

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

## Pretix Scanning

The feature is pretty much handled by Pretix itself and the steps required are minimal:

1. Download pretixSCAN app from AppStore
2. Configure a device token from your Pretix dashboard
3. Scan the QR code on the device
4. Scanning ticket QR codes
