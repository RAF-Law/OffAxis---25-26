# Off-Axis Ticketing Platform - CS28 Main
A Django based rebuild of the Off-Axis ticketing and events website. This implementation will replace the existing WordPress site with a modern, maintainable, and scalable system. This repository contains the backend and initial frontend setup for the platform, developed as part of **Professional Software Development / Team Project (H)** module at the University of Glasgow.

---

## Tech Stack
- **Backend:** Django (Python 3)
- **Frontend:** HTML, CSS, JavaScript (template integration planned)
- **Database:** SQLite (development), PostgreSQL (production ready)
- **Version Control:** GitLab
- **Hosting:** Local / Development server (future migration to production)
- **Client:** Off-Axis Gigs

---

## Getting Started
### 1. Setting Up the Environment

```bash
git clone https://stgit.dcs.gla.ac.uk/team-project-h/2025/sh28/cs28-main.git
cd cs28-main
python -m venv .venv
source .venv/bin/activate # For Windows: .venv\Scripts\activate 
pip install -r requirements.txt 
```
### 2. Running the Server
`python manage.py migrate`
`python manage.py runserver`

### 3. Accessing the Website
http://127.0.0.1:8000/

---

## Routes (Current Navigation)
These routes replicate the navigation from the live Off-Axis site (https://offaxisgigs.com). Each route is currently connected to a placeholder Django view that will later render templates.
| **Path** | **View Function** | **Purpose** | **Status** |
|-----------|-------------------|--------------|------------|
| `/` | `home` | Home Page | Working |
| `/gigs` | `gigs` | Browse gigs / events | Working |
| `/artists` | `artists` | Artists directory / events | Working |
| `/venues` | `venues` | Venue directory | Working |
| `/about` | `about` | About Off-Axis | Working |
| `/contact` | `contact` | Contact page | Working |
| `/signup` | `signup` | New user / artist registration | Working |
| `/login` | `login_view` | Login page | Working |l
| `/dashboard` | `dashboard` | User / Artist dashboard | Working |

### Testing Notes
Run `python manage.py runserver`, then visit any of the above paths in your browser to confirm the routes return placeholder text. Future updates will connect these routes to templates and database content. 

--

## Repository Structure
cs28-main/
|--- OffAxis/            # Django App containing views, URLs, Models
     |------ views.py    # Placeholder views for each route
     |------ urls.py     # App-level URL routing
     |------ templates/  # Planned HTML templates for pages
|--- SH28/               # Project level folder with settings and root URLs
     |------ settings.py
     |------ urls.py
     |------ asgi.py
     |------ wsgi.py
|------ manage.py        # Django management script
|------ README.md        # Project documentation
|------ population_script.py  # Data seeding script

--

## Team
| **Name** | **Role** | **Contact Info** |
|-----------|----------|-------------------|
| Anya Graffuis | |2660508G@student.gla.ac.uk |    
| Daniel McDaid | |2870251M@student.gla.ac.uk |
| Reem Yaser | | 2914429R@student.gla.ac.uk |
| Calum McCarthy | |2655113M@student.gla.ac.uk |
| Ostap Babych | | 2951499B@student.gla.ac.uk |
| Chenyao Wu | Coach | 2601386W@student.gla.ac.uk |

--

## Project Overview
The goal of this project is to:
* Replace the existing WordPress-based Off-Axis site with a custom Django Platform.
* Implement an artist self service system with event management and QR-code e-ticketing.
* Improve performance, accessibility, and maintainability while keeping the same user experience. 
* Deliver a Minimum Viable Product (MVP) in six months following agile sprint cycles. 

--

## Future Development
* Connect placeholder views to actual templates. 
* Implement user authentication and dashboards.
* Integrate e-ticket generation (Pretix API). 
* Add database models for gigs, artists, venues, and users. 
* Style pages with a consistent design system.

--


## License
TBD

--

## Acknowledgements
Special thanks to Off-Axis Gigs for their collaboration, and to the University of Glasgow - School of Computing Science for project supervision and guidance. 
