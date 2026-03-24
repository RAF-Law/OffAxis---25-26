# Stripe Connect Documentation

For most of the Stripe-related features to work in deployed version, you will need to manually configure a webhook in Stripe dashboard. For local testing, refer to development.md -> Stripe Configuration -> Local Testing with Stripe CLI

The detailed Stripe 

## Stripe Payment Architecture

The platform uses **Stripe Connect** to support a multi-seller marketplace model where each artist can receive payments directly to their own Stripe account. The platform uses a delayed transfer mechanism to allow reconciliation and prevent failed payouts in case of payment disputes or refunds.

### Artist Onboarding

Each artist can complete a **Stripe Connect onboarding flow** from their profile page.

Once onboarding is finished, the artist's Stripe account is connected to the platform as a **connected account (sub-account)**. This is done via a webhook event.

The platform stores the Stripe account ID associated with each artist so that payments can later be transferred to the correct recipient.

### Payment Flow

When a user purchases a ticket for a gig:

1. The platform creates a **Stripe PaymentIntent**.
2. The payment is processed under the **platform's Stripe account**.
3. A corresponding internal **Transfer record** is created in the system database.
4. The Transfer record indicates how much revenue should eventually be paid out to the artist.

This design allows the platform to keep track of revenue distribution before the actual payout is executed.

### Revenue Distribution

Instead of transferring funds immediately, transfers are processed **periodically** by the system.

During this process:

- Pending transfer records are collected
- Stripe **transfers** are issued to the corresponding connected accounts
- The payout is sent to the artist's Stripe account

This batching mechanism simplifies reconciliation and reduces operational complexity.

### Webhook Integration

Stripe webhooks are used to confirm payment completion.

When a payment succeeds:

1. Stripe sends a `payment_intent.succeeded` webhook event.
2. The platform webhook endpoint receives the event.
3. The system validates the webhook signature.
4. After verification, the application triggers the **ticket reservation workflow**.

This ensures that ticket reservations only occur after a payment has been successfully completed.

### Ticket Reservation

After the webhook confirms a successful payment, the system interacts with the **Pretix API** to create or confirm the corresponding reservation.

This prevents reservations from being created before payment confirmation and ensures consistency between the platform and the ticketing system.

## Transfer Processing Strategy

Originally, transfers to artists were executed immediately after a payment succeeded.

However, this approach caused reliability issues because Stripe balances do not become available instantly.

To address this problem, the transfer logic was refactored.

This queue-based design also makes it easier to implement future features such as refunds, reconciliation, and payout reporting.

### PendingTransfer Model

A new model called **PendingTransfer** was introduced.

Instead of executing transfers immediately after a successful payment, the checkout process now creates a PendingTransfer record containing:

- the destination Stripe connected account
- the transfer amount
- the related order or gig information

This allows the system to track payouts that still need to be processed.

### Delayed Transfer Execution

Stripe balances typically become available several days after a payment is captured.

Attempting to transfer funds before the balance becomes available would cause the transfer to fail.

To avoid this issue, transfers are processed **periodically** instead of immediately.

A scheduled task runs the following Django management command:


*OffAxis/management/commands/process_transfer.py* with:

  

    python manage.py process_transfer

  

This command collects pending transfer records and issues the corresponding Stripe transfers.

### Retry Mechanism

If a transfer fails for any reason (for example due to insufficient available balance), the PendingTransfer record will remain in the queue and will automatically be retried in the next processing cycle.

This mechanism ensures that temporary failures do not permanently block payouts.

### Processing Schedule

Transfers are currently processed **weekly** using a scheduled task on the deployment server.

This schedule was chosen because:

- Stripe balances typically become available after several days
- batching transfers simplifies payout reconciliation
- it reduces operational complexity

The schedule is currently configured **only on the Linux deployment environment** since it is natually supported by Linux system.