# E-Commerce Constraints, Dependencies, and Risk Analysis

This document will summarize the constraints, dependencies, assumptions, risks, and costs associated with the three ticketing pathways considered:
- **Pretix** (hosted or self-hosted): primary recommended option.
- **Custom / Django Integration Layer** : not in our scope.
- **WooCommerce (Legacy)**: documented for migration context.

The client has consistently expressed a desire to move away from WooCommerce however, a fully custom ticketing system is out of scope for this project and timeline. The following analysis supports the Sprint 2 planning and subsequent client meetings. 

---

## 1. Dependencies

### 1.1 Shared Dependencies

- **Payment Processing**
    - Stripe (current) is our current payment processor and is responsible for handling card payments, fraud checks, refunds, bank transfers, and compliance. These services are required for any online checkout feature.
    - All ticketing platforms (Pretix, WooCommerce, Eventbrite, Shopify, or any custom-built system) must still use a payment processor underneath the hood. Stripe fees therefore apply regardless of the ticketing tool chosen. 
    - Pretix does not charge card fees. It only manages the ticketing workflows such as QR-Code generation, attendee lists, and order management, while Stripe processes the payment itself. Very normal behavior for online ticketing systems. 

- **Email Delivery**
    - A reliable email-sending system will be required to deliver order confirmations, recipets, and tickets with QR-Codes. This can be handled through SMTP (e.g., hosting provider's mail server) or a dedicated email service such as:
        * SendGrid,
        * Mailgun,
        * Amazon SES.
    - Email delivereability is critical as customers need to recieve tickets quickly and consistently. If email deliverability is poor (e.g., tickets landing in the 'junk' folder), the ticketing workflow breaks down.
    - Our ticketing system needs to support customizable email templates so Off-Axis can include branding, event information, and QR-Codes in a consistent format. 

- **Operational Dependencies**
    - Events will require staff to use mobile devices to scan tickets at the door so the chosen system must support iOS and Android scanning apps.
    - Internet availability at venues affects ticket validation. If real-time validation is required, a stable internet connection must be guaranteed.
    - Some ticketing systems will support offline scanning mode, where the ticket data is synced to the device before the event. This will allow for scanning to continue even in places with poor signal. 
    - Multiple entry points (e.g., 'Front', 'Backstage', 'VIP Entrances) will have to require either:
        - multiple scanning devices, and/or
        - a ticketing system that syncs redemption status across devices. 

## 1.2 WooCommerce (Legacy) - Not Preferred

The client currently uses WooCommerce on WordPress to handle ticket sales. However, they have expressed that they **do not want to continue using the service provided as the current setup relies heavily on plugins, which the team has identified to be a potential source of instability and maitenance overhead. This section is to document the present environment and guide the migration process. 

### **Characteristics of the Current System**
- WooCommerce is a **general e-commerce tool**, not a specialized ticketing platform.
- Ticketing depends on **third-party plugins**, which in the wider WordPress ecosystem are known to differ in stability, support quality, and compatibility after updates. These factors can introduce maintenance effort and potential points of failure in the workflow.
- Email sending relies on WodPress hosting, which is often unreliable and prone to spam filtering.

### **Dependencies**
- WordPress core installation
- WooCommerce base plugin
- Ticketing Plugin (varies)
- Stripe payment gateway
- WordPress email system or SMTP plugin
- Hosting compatible with WordPress/PHP

### **Summary**
WooCommerce is documented as the legacy system
It is **not** a future option to maintenance burden, plugin fragility, and the client's stated preference to move away.

---

## 1.3 Pretix (Recommended Direction)

Pretix is a dedicated ticketing platform designed for events. It provides stable, professional features that resolve many of the reliability issues of WooCommerce.


### **Core Strengths**
- Built specifically for ticketing and event workflows.
- Includes built-in QR-Code generation and mobile scanning apps.
- Robust, well-maintained open-source project with commercial support. 
- Flexible integration options with existing websites.
- Supports offline mode for scanning if internet is unreliable. 

Pretix does **not** replace Stripe. 
Stripe continues to handle card payments, as in the current system. 

---

### **Pretix Hosted** vs. **Pretix Self-Hosted**
1. **Pretix Hosted**:
    * Pretix cloud handles hosting, security, updates, backups, and deliverability.

    **Dependencies**
    - Pretix Cloud subscription (monthly or per-ticket)
    - Stripe / Paypal (payment processing)
     - Pretix email delivery system
    - Pretix Scanner app (Android/iOS compatible)

    **Advantages**
    - Very low maitenance for the client
    - Highly reliable ticketing workflow
    - Automatic updates and security patches
    - Easiest to integrate via widets or links

    **Considerations**
    - Involves recurring cost - must confirm budget

2. **Pretix Self-Hosted**
    * Pretix can also run on a private server. This avoids Pretix's hosting fee but introduces significant operational burden.

    **Dependencies**
    - Linux server or VPS
    - PostgreSQL database
    - File storage for tickets and QR images
    - HTTPS/SSL certificates
    - Manual updates, monitoring, and backups
    - Payment processor (Stripe?) gateway configuration

    **Advantages**
    - No Pretix hosting fee
    - Full control over setup

    **Limitations**
    - Requires technical administration
    - Poses long-term maintenance risk for the client

---

## 1.4 Custom / Django Solution (Integration Layer Only)

A fully custom ticketing system (payments, scanning, QR generation, admin interface) is **far beyond the scope** of this academic project. This is also not feasible for Off-Axis to maintain long-term without dedicated developers.

However, small Django integrations **with Pretix** are possible.
- Possiblities are detailed as follows:
    - syncing data
    - embedding Pretix components
    - creating dashboards
    - linking event pages to ticketing pages

### **Dependencies**
- Django hosting
- Payment processor API integration (limited use)
- Pretix API (if syncing)
- Basic maintenance

### **Summary**
We cannot build a full custom ticketing system. Only light integrations are feasible and will be encouraged.

---

# 2. Constraints

## 2.1 Non-Technical Constraints
- The client prefers to **migrate away from WooComerce**,
- Potential confusion about Pretix + Stripe fees must be clarified:
     - Stripe fees apply under every system if utilized. 
     - Pretix does not add card processing fees. 
- Project timeline limits the team to **configuration and integration**, not full platform development. 
- Current understanding is that client has limited capacity for managing servers which reduces the feasibility of Pretix self-hosting.
- Solutions ideally will avoid downtime and disrupted sales.
- Ongoing subscription costs will have to be considered. 

---

## 2.2 Technical Constraints
- A full custom ticketing engine is not feasible within time or team capacity. 
- WooCommerce plugin ecosystem is unreliable. 
- Pretix self-hsoting requires:
    - server maintenance
    - system updates
    - backups
    - troubleshooting
- Pretix Hosted reduces technical risks but introduces subscription cost.
- Offline scanning needs may influence which Pretix deployment mode is chosen. 

---

# 3. Cost Clarification

- **Stripe fees apply regardless of the ticketing platform chosen.**
- Stripe is the current payment processor and will remain so unless the client chooses another processor. These fees are not unique to Pretix - they are simply the cost of processing card payments. 
- Pretix will replace **ticketing**, not **payment processing**
- Pretix Hosted will introduce a **ticketing**, which is not the same as a **payment** fee.


# 4. Cost Comparison Table 

| Platform | Ticketing Cost Structure | Example Range | Payment Processor Fees | Pros | Cons |
|----------|---------------------------|----------------|-------------------------|------|------|
| **WooCommerce (Legacy)** | One-off or annual plugin fees | £0–£200/yr depending on plugins | Stripe: ~1.4% + 20p per transaction | Already set up; low entry cost | Maintenance overhead; plugin issues; not built for ticketing |
| **Pretix Hosted** | Subscription or per-ticket | ~£30–£70/mo or small per-ticket fee | Stripe: same as above | Highly reliable; lowest maintenance; official support | Recurring cost (budget discussion needed) |
| **Pretix Self-Hosted** | Free (open-source) | £0 Pretix cost (server costs apply) | Stripe: same | Full control, no Pretix fees | Requires server hosting, updates, technical capability |
| **Custom Django (Integration Only)** | Minimal (only integration) | Depends on scope | Stripe: same | Flexible for small additions | Cannot replace full Pretix functionality; maintenance needed |
| **Eventbrite** | Percentage of each ticket sale | High (often 5–10%+) | Included | Easy to set up; known brand | Very expensive long-term; takes a large cut of revenue |

# 5. Risk Analysis
## WooCommerce (Legacy)

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|-----------|
| Plugin instability | Medium | High | Migrate away |
| Security vulnerabilities | Medium | High | Migrate away |
| Poor event/ticketing support | High | Medium | Migrate away |

---

## Pretix

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|-----------|
| Cost concerns (Hosted) | Medium | Medium | Provide transparent pricing |  
| Maintenance burden (Self-host) | High | High | Choose Hosted unless client has capacity |
| API learning curve | Medium | Medium | Limit integration scope |
| Integration complexity | Medium | Medium | Use built-in widgets |

---

## Custom / Django (Integration Layer Only)

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|-----------|
| Full custom ticketing is out of scope | High | High | Only integrate with Pretix |
| Payment security concerns | Medium | High | Use Stripe official libraries |
| Long-term maintenance | High | High | Keep integration minimal |
| QR workflow issues if custom | Medium | High | Rely on Pretix scanning |

---

# 6. Questions for Client 

- Do you prefer Pretix Hosted or Pretix Self-Hosted, knowing the maintenance differences?  
- What is your typical ticket volume per event?  
- Do you need offline scanning?  
- How many scanning devices do you use at events?  
- Are you happy to continue using Stripe?  
- Do you have a monthly budget ceiling for software?  

# 7. Preliminary Conclusion

- **Pretix Hosted** is the most reliable and sustainable option for Off-Axis given project constraints.
- **Pretix Self-Hosted** is technically possible but carries long-term maintenance risks.
- **WooCommerce** is the legacy system that the client will leave.
- **Custom Django Ticketing** is not feasible; only light integrations will be realistic for the time frame. 
