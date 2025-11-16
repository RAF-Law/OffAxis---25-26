# WooCommerce vs Pretix: Features & Cost Comparison

---

## 1. Context and Goals

Off-Axis currently sells tickets through a **WordPress** + **WooCommerce** setup, with ticketing functionality provided via **third-party plugins** (QR-Codes, event tickets, etc). 

From our first sprint we agreed that:
* WooCommerce aloready covers **most** core e-commerce needs (products, cart, checkout, Stripe payment processing, and basic reporting).
* Ticketing features currently work but arent very efficent.
* Pretix is being considered as the dedicated ticketing platform.

The goal of this document is to provide a structured comparison of WooCommerce vs Pretix so the team and client can work together to make an informed decision and narrow down our most realistic options for fulfiling the MVP. 

---

## 2. High-Level Summary

### 2.1 Brief Comparison

- **WooCommerce**: Flexible general e-commerce platform extended with ticketing plugins. Lower direct fees, but requires more moving parts, more plugin maintenance, abd less 'out-of-the-box' workflow.
- **Pretix**: Specialist ticketing platform with built-in ticket workflows, check-in tools, and reporting. Has a cleaner event/ticket UX, but adds per-ticket fees and introduces a new system to maintain. 

### 2.2 Ideal Use Cases
* **WooCommerce**
    The WooCommerce system is best suited for organizations that need:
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

Throughout the review of the current existing setup for Off-Axis, several problems became clear. These are the reasons for the evaluation of Pretix as our replacement ticketing system, or we could even adopt a hybrid approach.

### 3.1 Ticketing Depends on Multiple Plugins

WooCommerce does not inc lude ticketing by default and Off-Axis currently relies on several plugins to handle:

* Ticket PDFs,
* QR-Codes,
* Check-In/Scanning,
* and Event Listings

This means that if any of these plugins breaks or becomes outdated, the whole ticketing flow will be disrupted. 

### 3.2 Email Unreliability

WordPress transactional emails (including those used for tickets) have ofte been reported to end up in the 'spam' or 'junk' folders, fail to send, or get blocked by the hosting provider which can create extra work for the Off-Axis team.

## 3.3 Limited Event Management 

WooCommerce is not built for event handling and management, so the ticketing features will feel stitched together and lacks the coherency needed for a good ticketing-workflow. 

The WooCommerce platform treats events like products and that remains problematic because:
* there's no bilt-in event dashboard, 
* check-in system, 
* or attendee tools,

 requiring the client to rely on plugins for extended functionality and because plugins do not always connect well with each other, the workflow becomes colluded. 

 ### 3.4 Limitations in Scanning and Check-In Tools

 The current QR scanning depends on the plugin used which can be:
 * basic,
 * unreliable,
 * missing proper check-in logs,
 * and simply not designed for offline use or multiple entry points.

 This also remains problematic as Off-Axis grows to host larger, and more frequent events.

 ### 3.5 Maintenance Burden and Scalability Complexity Remains High 
 
 Because the ticketing system is built from several third-party plugins:

 * updates can break features,
 * plugins sometimes conflict with one another,
 * diagnosing issues will take more time and requires more technical effort on the Client side. 

 Furthermore, this also increases long-term cost and risk for Off-Axis because WooCommerce's plugin-based setup becomes increasingly harder to manage and less reliable. 

 **In Short**:
 Although the current WooCommerce setup **works**, in addition to the concerns expressed by the client in the first meeting, our investigations have reflected fragility, a heavy reliance on plugins, and that the current workflow has real operational limitations that need resolved. 

---

 ## 4. Feature Comparison Table

| Area | WooCommerce | Pretix | Hybrid (WooCommerce + Pretix) |
|------|-------------|--------|-------------------------------|
| **Core Purpose** | General e-commerce platform; ticketing via plugins | Dedicated event ticketing platform | WooCommerce for website + content, Pretix for ticketing |
| **Event Model** | Events treated as products; limited structure | Native event, quota, date-range, and seating models | WooCommerce pages + Pretix event backend |
| **Ticket Generation** | Plugin-generated PDFs & QR codes | Built-in PDFs, QR codes, and customizable ticket layouts | Pretix generates tickets; Woo hosts event info |
| **Check-In / Scanning** | Depends on plugin quality; limited reporting | Native check-in app, offline mode, multiple entry lists | Pretix handles all scanning; Woo not involved |
| **Staff Workflow** | Woo dashboard + plugins | Pretix admin dashboard designed for events | Staff use Pretix for tickets; Woo for CMS/merch |
| **Reporting** | WooCommerce analytics + plugin add-ons | Detailed event stats, attendance logs, voucher usage | Pretix provides ticketing reports; Woo for sales/merch |
| **Email Delivery** | WordPress transactional emails (unreliable) | Pretix handles ticket emails reliably | Pretix sends ticket emails; Woo sends general site emails |
| **Integrations** | Huge plugin ecosystem; can be fragile | API, webhooks, plugin support | Woo site embeds or links to Pretix; minimal integration needed |
| **Reliability** | Varies heavily with plugin behavior | Very stable; built for events | Core ticketing becomes highly reliable; Woo stays simple |
| **Branding / Front-End** | Fully customisable via WordPress themes | Customisable but separate shop feel | Pretix embedded or linked; consistent site branding |
| **Complexity** | High (many plugins) | Low (all ticketing built-in) | Medium; two systems but clear separation of responsibilities |

---

## 5. Cost Comparison

### 5.1 WooCommerce

The cost structure of WooCommerce is as follows:

* **Platform**: Free (Open-Source)
* **Plugins**: £30-£150/year each (QR-Codes, ticket PDFs, check-in, events)
* **Hosting**: Exisitng WordPress hosting is already paid for
* **Payment Processing**: Stripe fees
* **Email Reliability**: May require SMTP plugin or paid email relay service
* **Maintenance Cost**: High - plugin updates can frequently break ticketing features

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


### 5.4 Hybrid Cost Structure

The cost structure of a hybrid model, meaning WooCommerce remains the main site and Pretix API handles the ticketing, is as follows:

**Costs**:
- **WooCommerce (Legacy)**: Platform and Hosting costs stay the same as outlined in 5.1, but there is **No reliance on premium ticketing plugins** (removing plugin costs) and Optionally: WooCommerce is used for merch (no extra cost)
- **Pretix (Ticketing Only)**: Still have a ~2.5%  platfiorm fee for events sold through the API as well as Stripe fees but there is no plugin maitenance cost and there are no WordPress ticketing upgrades needed. 

**Why A Hybrid Model Can Be Cheaper Than A Full Pretix Migration**:
- Off-Axis avoids buying WooCommerce ticketing plugins **and** avoids Woo plugin maintenance.
- Website redesign or rebuild is not necessarily required.
- **Only ticket revenue** (not merch or other items) will ne charged as a Pretix fee.
- Support, scanning, and QR-Codes become dramatically more reliable with zero plugin cost.

### 5.5 Quick Cost Comparison Table

| Cost Factor | WooCommerce | Pretix (Hosted) | Hybrid (WooCommerce + Pretix) |
|-------------|-------------|------------------|-------------------------------|
| Platform Fee | £0 | ~2.5% per ticket | Woo: £0 / Pretix: ~2.5% per ticket |
| Stripe Fees | Yes | Yes | Yes |
| Plugin Costs | Medium–High | None | None (tickets handled by Pretix) |
| Hosting | Existing WP hosting | Included | WP hosting + Pretix hosting |
| Maintenance Load | High (plugins) | Low | Low (ticketing), Medium (site) |
| Website Redesign Needed | No | Possibly | No |
| Ticketing Reliability | Plugin-dependent | Very high | Very high |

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
- WordPress hosts content
- "Buy Ticket" redirects to pretix shop page

### Hybrid Model B - Pretix Embedded in WordPress
- Pretix iframe/shop embed
- Seamless front-end, Pretix back-end

### Advantages
- Uses Pretix whre WooCommerce is weakest (tickets)
- No direct **NEED** to rebuild the WordPress site but can still eventually be done 
- Low disruption to current gigs/events and operations

---

## 8. Migration and Integration Considerations
- Decide whether the website remains in WordPress or partially migrate to Django 
- Determine staff workflow
- Branding adjustments for Pretix if embedded,
- Decide whether events and artist data stays in Django or migrates.

---

## 9. Testing Plan

To verify feasibility, 
- Set up Pretix test instance
- Configure one Off-Axis gig
- Generate test tickets + scan with check-in app
- Compare WooCommerce plugin reliability
- Document which flows work best

---

## 10. Non Binding Recommendations
- **Do not fully commit** to WooCommerce or Pretix yet  
- **Prototype Pretix** with 1–2 events  
- **Evaluate hybrid model** for MVP  
- **Avoid plugin-dependence** for critical workflows  
- **Leverage Django for data consistency**


 