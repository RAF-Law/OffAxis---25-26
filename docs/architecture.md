# System Architecture 

## Overview 

The SH28 platform for COMPSCI4015 Professional Software Development is a Django-based system to assist Off Axis Gigs in ticket sales, artist payment, and gig management. This system is an integration of two external systems, they are as follows: 
- **Pretix** which handles the ticketing, reservations, QR-Codes, and check-in features. 
- **Stripe Connect** whihch handles the payment and artist payout functionalities Django acts as the **orchestrator**, that assists with coordination between user actions, payment processing, and ticketing workflows. 

--- 

## Key Components 

### Django: The Core Platform 
- Manages users, gigs, carts, and orders. 
- Stores the references to the Pretix and Stripe objects 
- Handles the checkout **flow** and **API coordination** 

### Pretix: The Ticketing System - Manages the ticket inventory and reservations. 
- Generates the tickets and QR codes 
- Sends the order-related webhooks. 

### Stripe Connect: The Payment System 
- Processes the customer payments. 
- Handles the revenue distribution to artists. 
- Sends the required payment confirmation webhooks. 

--- 


## Catalogue Synchronisation 

Before any ticketing sales can happen, the local gigs **must** be mapped to Pretix items. When a gig is approved, Django will create or link the corresponding Pretix item and stores the Pretix identifiers; this allows later checkout and reservation logic to refer to Pretix ticket items without duplicating Pretix's own ticket catalogue structure. 

This mapping layer was established to ensure: 
- Local gigs remain the main editable objects in Django 
- Pretix remains the ticketing source of truth 
- Checkout, reservation, and ticket sync flows can reliably connect Django gigs to Pretix items. 

---
 
## End-to-End Checkout Flow 
1. The user adds tickets to the cart 
2. Django subsequently reserves the tickets in Pretix 
3. The reservation is stored on 'cart' 
4. User completes payment via Stripe 
5. Stripe sends a 'payment_intent.succeeded' webhook 
6. Django creates a Pretix order using the reservation token 
7. Pretix confirms the order and sends a webhook 
8. Django creates the local Ticket records 
9. User can view and scan tickets
 --- 
 
 ## Webhook Authentication and Confirmation 
 
 Both Stripe and Pretix will communicate back to Django using webhook events.
  
 **Pretix Webhooks**: The Pretix webhooks are authenticated before processing. Django then verifies the incoming credentials and rejects unauthenticated requests. This is to prevent unauthorized systems from triggering ticket or order state changes. After this authentication, the webhook events are used to confirm Pretix-side lifecycle updates such as order payment and ticket availabilty. 
 **Stripe Webhooks**: The Stripe webhooks are used to confirm successful payment events. Django only proceeds with payment-dependent workflows once the webhook has been validated and processed. The webhook confirmation is key because it ensures the platform reacts to externally confirmed payments and order changes instead of relying on client side redirects. 
 
 --- 
 
 ## Idempotency, Failure Handling, and Security 
 
 ### Idempotency 
 The Pretix and ticketing workflows are designed in a way so that repeated events do not create duplicate state changes unnecessarily. 
 Examples: 
 - Duplicate webhook deliveries are handled safely 
 - Local ticket persistance avoids duplicate ticket creation 
 - Ticket scanning prevents reused tickets form being accepted twice. 
 
 ### Failure Handling 
 The platform handles external integration failures explicityly. 
 Examples include: 
 - Pretix reservation failures 
 - Pretix order creation failures 
 - Payment confirmation failures 
 - Expired reservation tokens 
 - Invalid or reused ticket scans These failures have been logged and surfaced in a controlled way to allow for the system to fail safely without sliently corrupting order/ticket state. 
 
 ### Security Hardening Security is handled through: 
 - Authenticated webhook handling 
 - Stripe webhook signature verification 
 - Pretix webhook signature verification 
 - Controlled reservation and order creation logic 
 - Artist specific scan validation so one artist cannot validate another artist's ticket 
 
 ---
 
 ## State Transitions 
 
 ### Cart 
 * Empty -> Reserved -> Expired / Consumed 
 A cart begins empty, becomes reserved once the Pretix reservation succeeds, and later either expires or is consumed during Pretix order creation.
 
 ### Order 
 * Pending -> Paid -> Failed 
 Orders begin in a pending state during checkout. After confirmed payment they switch to the 'paid' state. If payment or downstream processing fails, it may enter a 'failed' state. 
 
 ### Ticket 
 * Valid -> Used A ticket is valid after successful persistance and remains usable until scanned. Once a successful scan has occurred, it becomes used and connot be redeemed again. 
 
 --- 
 
 ## External Integration Responsibilities 
 
  | System         | Responsibility                    |
  |----------------|-----------------------------------|
  | Django         | Orchestration, User Data, Linking | 
  | Pretix         | Ticketing, Reservations, QR Codes | 
  | Stripe Connect | Payments, Transfers, Refunds      | 
  
 --- 
 
 ## High-Level Sequence
 
```mermaid
sequenceDiagram
    participant User
    participant Django
    participant Pretix
    participant Stripe
    participant Scanner
    
    User ->>Django: Add tickets to cart
    Django->>Pretix: Reserves tickets
    Pretix-->>Django: Reservation Token
    
    User->>Stripe: Pay
    Stripe-->>Django: payment_intent.succeeded webhook
    
    Django->>Pretix: Create order using reservation token
    Pretix-->>Django: Order confirmed
    
    Pretix-->>Django: Paid order webhook / fetch confirmation
    Django->>Django: Persist local ticket records
    
    User->>Scanner: Present ticket
    Scanner->>Django: Scan ticket
    Django-->>Scanner: Valid / Invalid / Already used
```

--- 

## Design Principles 

* Pretix is the source of truth for ticketing. 
* Stripe is the source of truth for payments. 
* Django links both systems together. 

---

## Extensibility 

Future additions to the Off Axis Gigs website are detailed as follows: 
* Additional Pretix webhook event types 
* Richer email notification workflows 
* Expanded reporting and analytics dashboards 
* More detailed scan/check-in workflows 
* Better admin tooling for reservation and order visibility 
* Future syncing of more Pretix order metadata into Django 
* Ticket scanning enhancements and additions
