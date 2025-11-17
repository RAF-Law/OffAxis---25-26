# WooCommerce +  vs Pretix: Features & Cost Comparison

---

## 1. Context and Goals

Off-Axis currently sells tickets through a **WordPress** + **WooCommerce** setup, with ticketing functionality provided entirely through the **FooEvents** plugin. FooEvents handles: 
- ticket PDFs,
- QR-Codes,
- attendee records,
- and basic check-in via the FooEvents mobile app

During the first sprint we agreed that:
* While **WooCommerce** covers the core e-commerce needs (products, cart, checkout, Stripe payment processing), **FooEvents** introduces dependencies on plugin updates, WordPress logins, and licensing. 
* Pretix has been suggested as the dedicated ticketing platform with more reliable event workflows. 

The goal of this document is to provide a clear, evidence-based comprison of WooCommerce + FooEvents versus Pretix, including a hybrid option to guide the decision making for the MVP. We wanted it to be clear that **all possible options** were mulled over. 

---

## 2. High-Level Summary

### 2.1 Brief Comparison

- **WooCommerce** + **FooEvents**: Flexible general e-commerce platform extended with ticketing plugins. Lower direct fees, but requires more moving parts, more plugin maintenance, abd less 'out-of-the-box' workflow.
- **Pretix**: Specialist ticketing platform with built-in ticket workflows, check-in tools, and reporting. Has a cleaner event/ticket UX, but adds per-ticket fees and introduces a new system to maintain. 

### 2.2 Ideal Use Cases
* **WooCommerce** + **FooEvents**
    The WooCommerce + FooEvents system is best suited for organizations that need:
    - **General e-commerce flexibility**, such as selling merchandies, bundles, memberships, or mixed product types.
    - A **single integrated WordPress site**, where content pages, blog postsm and the store live in one location. 
    - **Full control over customisation**, theming, and plugin ecosystem choices,
    - A system where ticketing is **only one part** of a broader online shop.
    - Lower direct ticket costs 

* **Pretix**
    The Pretix system is best suited for organizations that prioritize:
    - **Specialized event ticketing** with robust workflows around quotas, seating plans, attendee data, and multi-day events,
    - **Operational reliablity** for scanning, check-ins, door sales, and offline functionality,
    - Built-in tools for **check-in management**, staff roles, access lists, and multiple entry points.
    - A polished and consistent **attendee experience**, especially when complex ticket logic is required,
    - Minimizing reliance on multiple WordPress plugins and reducing long-term maintenance overhead. 

---

## 3. The Current System's Problems 

Throughout the review of the current existing setup for Off-Axis, several problems became clear. These are the reasons for the evaluation of Pretix as our replacement ticketing system, or even look into adopting a hybrid approach.

### 3.1 Ticketing Depends on Multiple Plugins

WooCommerce does not include ticketing by default and Off-Axis currently relies on **FooEvents** to handle:
* Ticket PDFs,
* QR-Codes,
* Check-In/Scanning,
* and Event Listings

Because FooEvents is a third-party plugin tightly tied to WordPress logins and updates, any plugin issue or update can disrupt the ticketing workflow. Scanning also requires WordPress authentication and offers limited offline capability.

### 3.2 Email Unreliability

WordPress transactional emails (including those used for tickets) have ofte been reported to end up in the 'spam' or 'junk' folders, fail to send, or get blocked by the hosting provider which can create extra work for the Off-Axis team. FooEvents helps to mitigate this concern but it is not a permanent fix. 

## 3.3 Limited Event Management 

WooCommerce is not built for event handling and management, so the ticketing features will feel stitched together and lacks the coherency needed for a good ticketing-workflow. FooEvents does "add" ticketing features on top of WooCommerce's product model. 

Furthermore, the WooCommerce platform treats events like products and that remains problematic because:
* there's no bilt-in event dashboard, 
* check-in system, 
* or attendee tools,

 which requires the client to rely on FooEvents for all event-related functionality, and because plugins do not always integrate cleanly with WooCommerce’s product model, the workflow becomes inconsistent and harder to manage.


 ### 3.4 Limitations in Scanning and Check-In Tools

 The current QR scanning depends on the FooEvents plugin which is:
 * basic,
 * requires WordPress login,
 * lacks advanced audit trails,
 * does not support strong offline functionality,
 * and simply is not designed for multiple entry points.

 This also remains problematic as Off-Axis grows to host larger, and more frequent events.

 ### 3.5 Maintenance Burden and Scalability Complexity Remains High 
 
 Because FooEvents is one of many plugins:
 * WooCommerce and WordPress updates frquently break integrations,
 * diagnosing issues will take more time and requires more technical effort on the Client side,
 * and plugin conflicts are common 

This also increases long-term cost and risk for Off-Axis because the setup becomes increasingly harder to manage and less reliable. 

 **In Short**:
 Although the current WooCommerce + FooEvents setup **works** as the current solution, our investigations in accordiance with the client's initial concerns have reflected fragility, a heavy reliance on plugins (primarily FooEvents), and that the current workflow has real operational limitations that need resolved. 

---

 ## 4. Feature Comparison Table

| Area | WooCommerce + FooEvents | Pretix | Hybrid (WooCommerce + FooEvents + Pretix) |
|------|-------------------------|--------|-------------------------------------------|
| **Core Purpose** | General e-commerce platform using FooEvents for ticketing | Dedicated event ticketing system | WooCommerce for site/merch; Pretix handles all ticketing |
| **Event Model** | Events stored as WooCommerce “products”; FooEvents adds ticket fields | Native event model (events, quotas, dates, add-ons, seating) | WooCommerce pages for event info; Pretix backend for events |
| **Ticket Generation** | FooEvents generates PDFs + QR codes | Built-in PDFs, QR codes, customizable templates | Pretix handles PDFs + QR; WooCommerce unaffected |
| **Check-In / Scanning** | FooEvents mobile app; requires WordPress login; limited offline mode | Dedicated Pretix Check-In app (offline, multi-entry, device roles) | Pretix handles all scanning; FooEvents not used for check-in |
| **Staff Workflow** | WordPress dashboard + FooEvents settings | Pretix admin dashboard purpose-built for events | Staff use Pretix for ticketing & check-in; WooCommerce for content/merch |
| **Reporting** | WooCommerce analytics + FooEvents data (limited) | Detailed event stats, attendance logs, voucher usage | Pretix for ticketing reports; WooCommerce for merch + site metrics |
| **Email Delivery** | WordPress transactional emails (known reliability issues) | Pretix sends ticket emails reliably through its own engine | Pretix sends tickets; Woo still sends general WP emails |
| **Integrations** | Large plugin ecosystem (but plugin conflicts common) | API, webhooks, plugins, POS support | Minimal integration needed—Woo embeds or links to Pretix |
| **Reliability** | Depends on FooEvents plugin health + WordPress updates | High reliability; built specifically for ticketing workflows | High reliability for tickets (Pretix); WooCommerce stability unchanged |
| **Branding / Front-End** | Fully customisable via WP themes; FooEvents uses WP styling | Customisable but separate shop unless themed | Pretix can be embedded or linked; WooCommerce controls front-end |
| **Complexity** | Medium–High (many dependencies + plugin maintenance) | Low (all ticketing features built-in) | Medium (two systems, but responsibilities are clear) |


---

## 5. Cost Comparison

### 5.1 WooCommerce + FooEvents

The cost structure of WooCommerce + FooEvents is as follows:
* **Platform**: Free (Open-Source)
* **Plugins**: **FooEvents License** ~£120/year
* **Hosting**: Exisitng WordPress hosting
* **Payment Processing**: Stripe
* **Maintenance Cost**: High - plugin updates can frequently break functionality

### 5.2 Pretix Hosted 

The cost structure of Pretix Hosted is as follows:

* **Platform**: ~2.5% per ticket (capped depending on tier)
* **Hosting**: Included
* **Payment Processing**: Stripe fees still apply
* **Maintenance Cost**: Low - Pretix handles all ticketing operations
* **Additional Costs**: None (unless purchasing POS hardware)

### 5.3 Pretix Self-Hosted (Not Recommended for MVP)

The cost structure of Pretix Self-Hosted is as follows:

* **Platform**: No per-ticket fee
* **Hosting**: Server or VM required
* **Operational Costs**: Developer time for updates, security, and backups
* **Risks**: High - requirees ongoing DevOps, not realistic for student MVP


### 5.4 Hybrid Cost Structure (Cost is clear, recomendation is still uncertain)
The cost structure of a hybrid model, meaning WooCommerce + FooEvents remains the main site + merchandies and the Pretix API handles the ticket sales, QR-Codes, and check-in workflow, is as follows:

**Costs**:
- **WooCommerce (Legacy)**: Platform and Hosting costs stay the same as outlined in 5.1, but there is **No reliance on premium ticketing plugins** (removing plugin costs) and Optionally: WooCommerce is used for merch (no extra cost)
- **Pretix (Ticketing Only)**: Still have a ~2.5%  platfiorm fee for events sold through the API as well as Stripe fees but there is no plugin maitenance cost and there are no WordPress ticketing upgrades needed. 

**Why A Hybrid Model Can Be Cheaper Than A Full Pretix Migration**:
- Off-Axis avoids buying WooCommerce ticketing plugins **and** avoids Woo plugin maintenance.
- Website redesign or rebuild is not necessarily required.
- **Only ticket revenue** (not merch or other items) will ne charged as a Pretix fee.
- Support, scanning, and QR-Codes become dramatically more reliable with zero plugin cost.

### 5.5 Quick Cost Comparison Table

| Cost Factor | WooCommerce + FooEvents | Pretix (Hosted) | Hybrid (WooCommerce + FooEvents + Pretix) |
|-------------|--------------------------|------------------|--------------------------------------------|
| **Platform Fee** | £0 | ~2.5% per ticket | Woo: £0 / Pretix: ~2.5% per ticket |
| **Stripe Fees** | Yes | Yes | Yes |
| **Plugin / Licensing Costs** | Medium–High (FooEvents ≈ £120/yr + add-ons) | None | FooEvents license still required for merch; no ticketing plugins needed |
| **Hosting** | Existing WordPress hosting | Included in Pretix fees | WordPress hosting + Pretix hosting |
| **Maintenance Load** | High (plugin updates, conflicts, WP email issues) | Low (Pretix-managed) | Low for ticketing; Medium for WordPress |
| **Website Rebuild Needed** | No | Possibly (if replacing WordPress) | No (site stays as-is) |
| **Ticketing Reliability** | Depends on FooEvents + WP email | Very high (native system) | Very high (Pretix handles ticketing) |
| **Scanning / Check-In** | FooEvents mobile app (limited) | Pretix Check-In app (robust) | Pretix handles all check-in |

---

## 6. Last Years MVP Summary 
* Last years teams 2024-2025 Django platform included
    - Full event models,
    - Ticket model with QR-Codes,
    - Artist profiles with social links,
    - Credit system with transactions, 
    - CMS (featured gigs, artists of the week, announcements, etc)
    - Admin workflows (approvals, artist management)

---

## 7. Hybrid Options

### Hybrid Model A - Redirect to Pretix
- WordPress continues hosting all event pages.
- "Buy Ticket" link redirects customers to the pretix shop page.
- Ticket generation, QR-codes, and check-in are handled entirely by Pretix.

### Hybrid Model B - Pretix Embedded in WordPress
- Pretix event shop is embedded via iframe or widget.
- Customers stay visually on the Off-Axis website, but Pretix powers all ticket functions.

### Advantages
- Uses Pretix where WooCommerce + FooEvents is weakest (QR-Codes,scanning, reliability).
- No direct **NEED** to rebuild the WordPress site but can still eventually be done in the future.
- Low disruption to current gigs/events and operational workflows.

---

## 8. Migration & Integration: Considerations and Concerns
- **Hybrid is viable**, but introduces a risk of **split workflows**: events may be created in WordPress for general pages, but ticketing lives in Pretix. This could cause confusion if not clearly documented. 
- Important to define a **single source of truth** for event data. Pretix may handle all ticketing data, while WordPress only serves as a marketing layer.
- Previous teams Django back-end already contains event models; Pretix aligns more naturally with these structures than WooCommerce does.
- Full website from scratch needs to be avoided as it would exceed scope and recreate features already built.
- Long term scalability may favor pretix and django, but the hybrid option remainds a practical short term solution for the MVP.


---

## 9. Testing Plan

To verify feasibility, 
- Set up Pretix test instance
- Configure one Off-Axis gig
- Generate test tickets + scan with check-in app
- Compare reliability with FooEvents
- Document which flows work best

---

## 10. Non Binding Recommendations
- Avoid fully committing until Pretix prototype testing is complete
- Trial Pretix with one or two events
- Consider hybrid model for MVP
- Reduce dependency on WordPress plugins wehre possible 
- Reuse Django models for long term stability


 