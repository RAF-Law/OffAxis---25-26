# Deployment

This is aimed at both our customer and next year students. It contains minimal steps you should take to successfully run this project and make use of its functionalities.

For scanning related features please refer to [pretixSCAN](development.md#pretix-scanning)

The currently eployed site is http://141.147.67.217:8000/

## Local Running

### Prerequisites

You should get the following .env variables:

**Stripe Related .env variables**

- STRIPE_SECRET_KEY

- STRIPE_PUBLISHABLE_KEY

- STRIPE_ACCOUNT_ID

- STRIPE_WEBHOOK_SECRET_CONNECT (From Stripe CLI)

- STRIPE_WEBHOOK_SECRET_PLATFORM (From Stripe CLI)

Where the config is detailed in [Stripe Config](development.md#stripe-configuration) and [Stripe CLI Config](development.md#local-testing-with-stripe-cli)

**Pretix Related .env variables**

- PRETIX_BASE_URL

- PRETIX_ORGANIZER

- PRETIX_EVENT
 
- PRETIX_CLIENT_ID

- PRETIX_CLIENT_SECRET

- PRETIX_API_TOKEN

Where the config is detailed in [Pretix Config](development.md#pretix-configuration)

And

- PLATFORM_FEE_PER_TICKET=1.25

### Running

Navigate to root folder, download dependencies with

    *pip install requirements.txt*

(you are suggested to have a virtual env for this project)

Then for first run, do

    *python manage.py migrate*

    *python populate_db.py*

    *python manage.py runserver*

Which would open a local host server.

Plus please make sure Stripe CLI is up and running on another console.

## Deployment (Non-production)

### Prerequisites

Along with the environment variables above, you should update the following:

STRIPE_WEBHOOK_SECRET_CONNECT (From Stripe webhook)

STRIPE_WEBHOOK_SECRET_PLATFORM (From Stripe webhook)

Where the config is detailed in [Stripe Webhook Config](development.md#configuring-stripe-webhook)

All these .env files should be configured separately in a deployed machine

### Running

This will be mostly similar to local running but may differ with the platform you use.

## Deployment (Production)

### Prerequisites

Usually you will need to add:

DATABASE_URL

To use an external database rather than SQLite. This depends on the specific choice of production database.

For reference, we used SupaBase.

### Running

This will be mostly similar to local running but may differ with the platform you use.

For real production use, we highly recommend the user consult the technicians for server maintainance.
