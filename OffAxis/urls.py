"""
URL patterns mirroring https://offaxisgigs.com -- routes at root ('/')
Replace HttpResponse stubs with template rendering as pages are built.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"), # /
    path("gigs/", views.gigs, name="gigs"), # /gigs/
    path("artists/", views.artists, name="artists"), # /artists/
    path("venues/", views.venues, name="venues"), # /venues/
    path("about/", views.about, name="about"), # /about/
    path("contact/", views.contact, name="contact"), # /contact/
    path("signup/", views.signup, name="signup"), # /signup/
    path("login/", views.login_view, name="login"), # /signup/
    path("dashboard/", views.dashboard, name="dashboard"), # /dashboard/
]


