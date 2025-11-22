# Routes (MVP)
This document lists public facing routes replicated from https://offaxisgigs.com and their current implementation status.
| **Path** | **View Function** | **Purpose** | **Status** | **Notes** |
|-----------|-------------------|--------------|------------|------------|
| `/` | `home` | Home Page | Working | Placeholder 'HttpResponse' |
| `/gigs` | `gigs` | Browse gigs / events | Working | To render `gigs.html` later |
| `/artists` | `artists` | Artists directory / events | Working | - |
| `/venues` | `venues` | Venue directory | Working | - |
| `/about` | `about` | About Off-Axis | Working | - |
| `/contact` | `contact` | Contact page | Working | - |
| `/signup` | `signup` | New user / artist registration | Working | Connect to auth later |
| `/login` | `login_view` | Login page | Working | Connect to auth later |
| `/dashboard` | `dashboard` | User / Artist dashboard | Working | Role-based later |

**Testing**
- Run: `python manage.py runserver`.
- Expect HTTP 200 at each path for now.
