# SH28 Documentation

Welcome to the documentation for the **SH28 platform**.

This project is a Django-based system for managing gigs, artists, and ticket sales.  
The platform integrates with external services such as **Pretix** for ticketing and **Stripe Connect** for marketplace-style payment processing.

This documentation is intended to support both **current development** and **future handover to subsequent teams**.

---

## Documentation Overview

### Development & Operations

- [Minimal Depoyment Setup](DEPLOYMENT.md)
- [Development Setup](development.md)
- [CI/CD Pipeline](ci-cd.md)

These guides explain how to run the project locally and how the GitLab pipeline is structured.

---

### System Design

- [System Architecture](architecture.md)
- [Backend API](api.md)

These documents describe the overall structure of the system and the backend API design.

---

### External Integrations

- [Pretix Data and API](pretix/pretix-data-and-api.md)
- [Stripe Connect Integration](stripe/stripe-connect.md)

These documents explain how the platform interacts with external services for ticketing and payment processing.

---

### E-commerce Analysis

- [Constraints and Risks](ecommerce/constraints-risks.md)
- [WooCommerce vs Pretix](ecommerce/woocommerce-vs-pretix.md)

These documents describe the reasoning behind technology choices and constraints encountered during the project.

---

### Project Handover

- [Handover Guide](handover.md)

This document provides important context for future teams continuing development of the project.