# Backend API Overview

## Overview

The SH28 platform for COMPSCI4015 Professional Software Development uses a Django back-end to coordinate ticketing, payments, and gig management for Off Axis Gigs. Our back-end API layer exists to be respnsible for handling the core integration points between Django, Pretix, Stripe Connect, and the entire scanning workflow.

This API Structure focueses on the internal and integration-critical endpoints rather than a large public REST API for third-party consumers that allow our platform to:
1. process payment confirmations,
2. authenticate and receive webhook events,
3. validate tickets during scanning,
4. and safely coordinate the external ticketing and payment services.

---

## Key Components

### The Django Endpoints: Integration Layer
1. receives the webhook calls from our external services Pretix and Stripe,
2. validates the incoming requests and credentials,
3. coordinates the reservation, order, and ticket persistence logic,
4. and exposes the ticket scanning functionality for event use.

### The Pretix API Integration
Utilized by Django to reserve the ticket stock, create Pretix orders, fetch order and ticket details, and provides the ticketing source of truth for inventory and ticket related meta data as well. 

### Stripe Webhook Integration
The Stripe Connect webhook integration is utilized by Django to confirm successful payments, ensure the payment-dependent workflows are triggered only **after** verification to support safe payout and order progression handling.

---

## API Responsibilities

The back-end layer is responsible for core behavioral categories; they are as follows:

1. receive and validate Stripe payment events and Pretix webhook events,
2. trigger ticket and order lifecycle transitions,
3. support event scanning and ticket check-in features,
4. and provide controlled service-layer access to the Pretix and Stripe integrations. 

The API layer exists as the entry point for the criticial state changes across the platform. 

---

## Core Endpoints

### Stripe Webhook Endpoint

The Stripe Connect webhook endpoint exists to receive externally confirmed payment events. Its responsibilities are as follows: 

1. validate the Stripe webhook signature,
2. parse the incoming event, 
3. confirm the successful payment completion,
4. and trigger the downstream business logic (e.g., payment confirmation and subsequent order processing.)

This endpoint is especially important as the system should **not** only trust client-side redirect behavior when confirming a payment has verifiably succeeded. 

### Pretix Webhook Endpoint

The Pretix webhook endpoint exists to receive the ticketing and order-related lifecycle events from Pretix. Its responsibilities are as follows:

1. validate incoming Pretix authentication credentials,
2. reject unauthenticated requests,
3. receive Pretix-side order state changes,
4. and support local ticket synchronisation and lifecycle confirmation. 

This endpoint exists to serve as a core part of the ticketing trust boundary because Pretix is the source of truth for the ticket order state. 

### Django Cart Updating Endpoint

The refactored cart used many AJAX to achieve internal status updating without refreshing the page. This is primarily used by coupon apply and donation option. Its responsibilities are as follows:

1. validate coupons when applying to a cart
2. return intuitive messages when failed
3. update internal cart status when succeed
4. record donation option and make corresponding cart status changes
5. pass total calculation statistics to front end

The endpoints provide a modern and user-friendly frontend interface to users' checkout experience, meanwhile ensuring robust and safe commerce related calculations.

---

## End-to-End API Flow

1. The user begins checkout in Django
2. Django interacts with Pretix to reserve tickets
3. The user is prompted to complete payment through Stripe
4. Stripe subsequently sends a webhook to Django
5. Django validates the payment event and creates or confirms the associated Pretix order
7. Pretix sends a webhook or confirms the order state
8. Django fetches Pretix order details and creates local ticket records
9. Subsequent event scanning later uses the Pretix provided app-scanning functionality

---

## Internal Service Layer

Whilst the platform utilizes a small number of HTTP endpoints, much of the core integration logic is implemented through service modules rather than user-facing API routes. These services are responsible for the coordination of communication between Django, Pretix, and Stripe to ensure the business logic is kept seperate from request handling and views. 

The internal service areas included are:

- **Pretix API Client (`pretix_client`)**
    - Handles the authenticated communication with the Pretix API
    - Provides the central abstraction for GET/POST requests
    - Standardises any error handling via `PretixAPIError`
    
- **Catalogue & Gig Mapping (`pretix_gig_mapping`, `pretix_catalogue`)**
    - Links the Django `Gig` objects to the Pretix items
    - Ensures the local gigs correspond to Pretix ticket inventory 
    - Maintains Pretix identifiers for utilization of checkout features
    
- **Reservation Logic (`pretix_reservation`)**
    - Reserves the ticket positions in Pretix
    - Stores the reservation tokens and expiry timestamps on the cart
    - Ensures the reservations are valid **after** successful checkout
    
- **Ticket Synchronization (`pretix_ticket_sync`)**
    - Fetches the data for a confirmed Pretix order
    - Persists local `Ticket` records in Django
    - Ensures ticket creation remains idempotent
    - ** Note: These functions are implemented but not called. Next year students may try to enhance that **

- **Webhook Handling (`pretix_webhook`, `stripe_webhook`)**
    - Processes any incoming webhook events from Pretix and Stripe
    - Triggers the state transitions (e.g., payment confirmed -> ticket creation)
    - Ensures system reacts to verified external events *ONLY*

- **Checkout Calculation (`checkout`)**
    - Makes sure every checkout related calculation is done in backend
    - Model state alternation
    - Create pending transfers and platform payment intents

- **Webhook Authentication (`webhook_auth`)**
    - Verifies authenticity for incoming webhook requests
    - Prevents any unauthorized externals from triggering actions

- **Logging & Observability (`pretix_logging`)**
    - Captures integration errors and any external API failures
    - Provides visibility into reservation and order flows

---

## Authentication and Validation

### Stripe Webhook Validation

The Stripe Connect webhooks are validated using a webhook signing secret. This is to ensure only **genuine** stripe events are accepted. 

### Pretix Webhook Validation

The Pretix webhooks are authenticated utilizing configured credentials; Unauthenticated requests will be rejected before any event processing is able to occur. 

### Scan Validation

Handled by Pretix logic.

---

## Failure Handling 

The API layer must be able to fail safely because oordinating between multiple external systems increases the risk of inconsistent or partial state changes. 

Examples of handled failure cases include:
- invalid Stripe webhook signatures
- failed Stripe payments
- failed Pretix authentication
- failed Pretix reservation requests
- failed Pretix order creation
- incomplete or missing external response data

---

## Idempotency 

A number of the platforms API-driven workflows are designed to be safe under cases of repeated delivery or calls.

Exampls include:
- duplicate webhook deliveries that are processed safely
- ticket sync logic avoiding duplicate ticket persistance
- reused ticket scans that are rejected without creating new state transitions

This is important because external webhook systems may automatically retry delivery. 

---

## State-Sensitive Endpoints
 
  | End Point Type | States Affected                   |
  |----------------|-----------------------------------|
  | Stripe Connect | Order payment state               | 
  | Pretix         | Ticket/ order confirmation        | 
  
From a lifecycle and security perspective these endpoints are most important because of the direct trigger or confirmation of changes in a persistent system state. 

---

## High-Level Sequence Diagram

```mermaid
sequenceDiagram
    participant User
    participant Django
    participant Pretix
    participant Stripe
    participant Scanner
    
    User ->>Django: Start checkout
    User->>Stripe: Complete payment

    Stripe-->>Django: payment_intent.succeeded webhook
    Django->>Django: Validate payment
    Django->>Pretix: Create order/ confirm order using reservation token
    Pretix-->>Django: Order confirmed / webhook
    Django->>Pretix: Reserves tickets
    Pretix-->>Django: Reservation Token

    Django->>Pretix: Mark order as paid
    Pretix->>User: Send confirmation email & QR code
    
    User->>Scanner: Present ticket
    Scanner->>Pretix: Scan ticket
    Pretix-->>Scanner: Valid / Invalid / Already used
```

A refund will be automatically issued if any error happens during the process of a checkout.

---

## Design Principles

- Django serves as the orchestration layer for the overall workflow.
- Pretix serves as the source of truth for ticketing-related external states.
- Stripe serves as the source of truth for payment confirmation.
- Security-sensitive endpoints must validate external input before any state transition can be applied. 

---
