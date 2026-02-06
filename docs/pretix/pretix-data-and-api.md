# Pretix Architecture & Django Integration Guide

## 1. Purpose

This page will document how Pretix works internally and how our Django application should be interacting with it. It will cover:
- The core pretix concepts and data model,
- Order and ticket lifecycle,
- Key REST API endpoints for integration,
- How Django should authenticate, sync data, and consume the Pretix webhooks,
- and recommendations for what we store locally and what is stored in Pretix

This document forms the foundation for our future integrations. 

---

## 2. Pretix Architecture Overview

Pretix is a standalone ticketing system that can:
- Manage **events, items, orders, and tickets** in its own database,
- Exposes a REST API for external systems,
- Supports webhooks for notifications (order placed/paid/canceled)

In our project:
- Pretix is our **system of record** for all ticketing,
- Django holds only a **reference and links the data**,
- and communication with Pretix will happen via **REST API and webhooks**

---

## 3. Core Concepts & Data Model

## 3.1 Pretix Entities (High-Level)
- **Organizer**: the top level namespace for events,
- **Event**: a ticketed event; will include metadata like name, slug, date, and location,
- **Quotas / Seats**: inventory rules and seating maps,
- **Orders**: a purchase made by a customer,
- **Order Positions**: the individual tickets inside an order,
- **Payments / Refunds**: the financial transaction objects tied to orders,
- and **Webhooks**: the callbacks for oder lifecycle changes.

## Simplified Data Structure

Organiser
 |
 |-------- Events
 |-------- Items (ticket types)
 |-------- Quotas / Seats
 |-------- Orders
 |-------- Order Positions (tickets)
 |-------- Payments
 |-------- Refunds

Django will **not** reproduce the Pretix tables but rather store the **IDs and slugs** needed to link to Pretix.

## 4. Pretix Order Lifecycle

1. **Cart / Reservation**
    - Items are reserved with expiary times.
    
2. **Order Created (Pending)**
    - Customer details are captured, awaiting payment.

3. **Order Paid**
    - Payment confirmed,
    - Tickets generated (PDF/QR),
    - Access granted.

4. **Order Updated**
    - May be changed, refunded, or canceled.

5. **Ticket Download & Check-In**
    - Tickets downloaded from Pretix,
    - Check-in handled by Pretix scanners or API.
    
Our Django app will react primarily to:
    - 'order.placed'
    - 'order.paid'
    - 'order.canceled'

---

## 5. Ticket Handling

Pretix handles the following:
    - QR code generation,
    - Ticket file rendering (PDF/ZIP)
    - Check-in state

Django should handle the following:
    - links users to tickets
    - provide a UI to show 'My Tickets'
    - Proxy or redirect to Pretix downloads as needed.
    
Django will **NOT** generate tickets.

---

## 6. Pretix Rest API Overview

Whilst integrating with Pretix, our Django back-end needs a single starting point for all Pretix API requests (i.e., a base URL). Every Pretix installation whether self-hosted or cloud-hosted exposes its API under a predictable URL structure. 

### Example URL
    https://tickets.offaxistickets.com/api/v1 or even something like https://pretix.offaxis.org/api/v1/
Because Pretix's REST API is organized around a root path, every interaction performed will go through a base URL to:
    * Fetching events,
    * Listing ticket types,
    * Retrieving orders,
    * Checking order status,
    * Downloading tickets,
    * Managing cart reservations,
    * and Recieving webhook callbacks
Thus, all of these endpoints will build on top of the teams base API URL.

### How Django Uses the URL

Our Django back-end will store this in settings:

    PRETIX_BASE_URL = "https://tickets.offaxistickets.com/api/v1/"
    PRETIX_API_TOKEN = os.getenv("PRETIX_TOKEN")
    
Then it will construct all Pretix API calls from it:

     url = f"{PRETIX_BASE_URL}organizers/{org}/events/{event}/orders/"
     response = requests.get(url, headers={"Authorization": f"Token {PRETIX_API_TOKEN}")

This will ensure:
    * Consistent request building,
    * Centralized configuration,
    * Easy switching if the client moves Pretix to a new domain,
    * No hardcoded URLs scattered across the codebase.

## 6.1 Authentication

- **Token-based authentication** (recommended)
    'Authorization: Token <token>'
- Token stored in environment variables and injected into the Django settings

## 6.2 Key Endpoints We Will Use

| Entity             | Endpoint Pattern                                                                              | Purpose                                   |
|--------------------|------------------------------------------------------------------------------------------------|-------------------------------------------|
| Organizers         | `/organizers/`                                                                                | Fetch organizer list                      |
| Events             | `/organizers/{org}/events/`                                                                   | List events                               |
| Event Details      | `/organizers/{org}/events/{event}/`                                                           | Single event info                         |
| Items              | `/organizers/{org}/events/{event}/items/`                                                     | Ticket types                              |
| Orders             | `/organizers/{org}/events/{event}/orders/`                                                    | List orders                               |
| Order Details      | `/organizers/{org}/events/{event}/orders/{code}/`                                             | Get single order                          |
| Order Positions    | `/organizers/{org}/events/{event}/orders/{code}/positions/`                                   | Ticket-level info                         |
| Ticket Download    | `/organizers/{org}/events/{event}/orders/{code}/download/{output}/`                           | Download ticket PDFs                      |
| Webhooks           | `/organizers/{org}/webhooks/`                                                                 | Manage webhooks                           |

We will wrap these in a Django **PretixClient** service.

---

## 7. Django Integration Design

### 7.1 What We Store in Django (Local)

- Our own domain data:
    - Users,
    - Internal events,
    - Metadata for admin/analytics

- Pretix link fields:
    - 'pretix_organizer_slug'
    - 'pretix_event_slug'
    - 'pretix_order_code'
    - 'pretix_position_id' (if granular mapping is needed)

### 7.2 What Remains in Pretix

- Full order content (items, taxes, and fees),
- Payments and refunds,
- Ticket PDFs and secrets,
- Seat maps

All ticketing-related data will live in Pretix, Pretix is the system we trust as the official and correct version of that data, and Django will **only** references Pretix; it does not replace or duplicate it.

### 7.3 Proposed Django Model Mapping

| Django Concept        | Pretix Entity        | Stored Fields                          |
|-----------------------|----------------------|-----------------------------------------|
| `User`                | Order customer       | Email link, last Pretix order           |
| `Event` (internal)    | Pretix Event         | Organizer slug, event slug              |
| `TicketAssignment`    | Order + Position     | order code, position ID, user relation  |

### 7.4 Sync Strategy

- **Push Model**: Pretix --> Django via webhooks,
- **Pull Model**: Django --> Pretix via API calls when needed. 

**Webhook Flow**:
    1. Pretix sends the webhook (e.g., 'order.paid'),
    2. Django validates the signature,
    3. Django calls Pretix API --> fetches the latest order details,
    4. Django updates and/or creates local link records
    5. Return '200 OK' response

---

## 8. Integration Flows

### 8.1 User Buys a Ticket
    
    1. User selects ticket
    2. Redirect to Pretix shop **or** use Pretix custom checkout API
    3. User pays
    4. Pretix sends out the webhook (e.g., 'order.paid')
    5. Django fetches the order and links it to the user
    6. User sees the ticket on 'My Tickets' or equivalent page
    
### 8.2 User Downloads a Ticket
    
    1. User opens ticket on 'My Tickets' or equivalent page
    2. Django retrieves or displays Pretix order data
    3. Clicking 'Download Ticket' redirects or proxies Pretix's downloading endpoint

### 8.3 Local Cart -> Pretix Order Creation Flow

This section documents how our Django application converts a locally reserved cart into a formal Pretix order. 

### 8.3.1 Order Creation

Pretix order creation occurs when the checkout submission is recieved by the backend, after all cart items have already been reserved successfully. At this stage, the cart contains only reserved items, no payment has been processed, and Django explicitly creates a Pretix order to proceed.

---

### 8.3.2 Pretix Endpoint

Orders will be created via: POST/api/v1/organizers/{organizer}/events/{event}/orders/. The resulting order is created in a pending (unpaid) state.

---

### 8.3.3 Cart to Order Mappings

Each cart item is mapped directly to a Pretix order position.

| Cart Field | Pretix Field |
|------------|--------------|
| `pretix_item_id` | `item |
| `pretix_variation_id` | `variation`|
| `quantity` | `quantity` |

Example: Request Payload

```json
{
"email": "customer@example.com"
"positions": [
    {
      "item": 123,
      "variation": 456,
      "quantity": 2
    }
  ]
}```

Pricing is not calculated client-side. Pretix will determine final prices, fees, and totals.

---

### 8.3.4 Reservation Behavior

No explicit reservation conversion is required. If the reservation token is still valid, Pretix automatically attaches the reserved items to the new order and enforces inventory consistency. 

---

### 8.3.5 Failure Behavior

If Pretix order creation fails: 
    * The local cart remains intact, 
    * Reservations are not to be cleared,
    * The user is returned to a safe error state with a retry option.

Handled failure cases include:
    * Validation errors (400),
    * Authorization issues (401/403),
    * Reservation conflicts (409/422),
    * And, Pretix service errors (5xx).
    
Failures are logged with sufficient context for debugging.

---

### 8.3.6 Next Steps 

After successful order creation:
    * The Pretix order code and ID are stored locally,
    * Checkout proceeds to payment confirmation (Stripe),
    * Ticket issuance occurs only after Pretix confirms the payment. 

---

## 9. Questions to Clarify
    
    - Should checkout flow use Pretix's built-in shop or custom API checkout? Payment processing (Stripe)?
    - Exact method for linking Django users to Pretix orders
    - Do we need per-ticket models or only order-level?
    - Admin UI expectations in Django vs Pretix admin panel


