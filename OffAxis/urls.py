"""
URL patterns mirroring https://offaxisgigs.com -- routes at root ('/')
Replace HttpResponse stubs with template rendering as pages are built.
"""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from . import views

admin.site.site_header = "Off Axis Administration"
admin.site.index_title = "Admin Dashboard"
admin.site.site_title = "Off Axis Admin Portal"
admin.site.site_url = "/"
admin.site.enable_nav_sidebar = True
admin.site.empty_value_display = "-"
admin.site.login_url = "/admin/login/"
admin.site.logout_url = "/admin/logout"

urlpatterns = [
    path("artists/", views.artists_view, name="artists"),
    path("artist/<slug:slug>/", views.artist_view, name="artist"),
    path("register/", views.register, name="register"),
    path("gigs/", views.gigs, name="gigs"),
    path("gigs/<str:artist>/<int:id>/", views.gig, name="gig"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("login-redirect/", views.login_redirect_view, name="login_redirect"),
    path("admin/logout/", views.admin_logout_view),
    path(
        "api/toggle-artist-approval/",
        views.admin_toggle_artist_approval,
        name="admin_toggle_artist_approval",
    ),
    path(
        "api/toggle-artist-approvals-batch/",
        views.admin_toggle_artist_approvals_batch,
        name="admin_toggle_artist_approvals_batch",
    ),
    path(
        "api/toggle-gig-approvals-batch/",
        views.admin_toggle_gig_approvals_batch,
        name="admin_toggle_gig_approvals_batch",
    ),
    path(
        "api/search-artists/",
        views.artist_search_suggestions,
        name="artist_search_suggestions",
    ),
    path(
        "awaiting-aritst-approval/",
        views.admin_awaiting_approval_view,
        name="awaiting_artist_approval",
    ),
    path(
        "awaiting-gig-approval",
        views.gig_awaiting_approval_view,
        name="awaiting_gig_approval",
    ),
    path("", views.index, name="index"),
    path("components", views.components, name="components"),
    path("approve_artist/<slug:slug>/", views.approve_artist, name="approve_artist"),
    path("approve-gig/<int:id>/", views.approve_gig, name="approve_gig"),
    path("close-gig/<int:id>/", views.close_gig, name="close_gig"),
    path("create-gig/<slug:slug>/", views.create_gig, name="create-gig"),
    path(
        "export-gig-tickets/<int:id>/",
        views.export_gig_tickets,
        name="export_gig_tickets",
    ),
    path(
        "upload_profile_picture/",
        views.upload_profile_picture,
        name="upload_profile_picture",
    ),
    path("update_text/", views.update_text, name="update_text"),
    path("add_genre/", views.add_genre, name="add_genre"),
    path(
        "add_social_link_on_artist/",
        views.add_social_link_on_artist,
        name="add_social_link_on_artist",
    ),
    path("contact", views.contact, name="contact"),
    path("cart/", views.cart, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("checkout/completed/", views.checkout_completed, name="checkout_completed"),
    path("contact/", views.contact, name="contact"),
    path("festivals/", views.festivals, name="festivals"),
    path("festivals/<str:slug>/", views.festival, name="festival"),
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset.html",
            email_template_name="registration/password_reset_email.html",
            html_email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/password_reset_sent.html",
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirmation.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_successful.html"
        ),
        name="password_reset_complete",
    ),
    path(
        "delete_social_link/<int:social_link_id>/",
        views.delete_social_link,
        name="delete_social_link",
    ),
    path("stripe/webhook/", views.stripe_webhook, name="stripe_webhook"),
    path("pretix/webhook/", views.pretix_webhook, name="pretix_webhook"),
    path("scan-tickets/", views.scan_tickets, name="scan_tickets"),
    path("scan-tickets/<int:id>", views.ticket_scanner, name="ticket_scanner"),
    path("scan-tickets-api/<str:code>", views.scan_ticket_api, name="scan_ticket_api"),
    path(
        "artist/<slug:slug>/add-social-link/",
        views.add_social_link,
        name="add_social_link",
    ),
    path(
        "artist/<slug:slug>/remove-social-link/<str:social_type>/",
        views.remove_social_link,
        name="remove_social_link",
    ),
    path("become-artist/", views.become_artist, name="become_artist"),
    path("profile/", views.client_profile, name="client_profile"),
    path("add-favorite-genre/", views.add_favorite_genre, name="add_favorite_genre"),
    path(
        "clear-favorite-genres/",
        views.clear_favorite_genres,
        name="clear_favorite_genres",
    ),
    path("my-tickets/", views.my_tickets, name="my_tickets"),
    path("artist/<slug:slug>/ticket-stats/", views.artist_ticket_stats, name="artist_ticket_stats"),
    path("stripe_set_up/", views.stripe_set_up, name="stripe_set_up"),
    path("clear-artist-genres/", views.clear_artist_genres, name="clear_artist_genres"),
    path("artist/<slug:slug>/social-links/", views.artist_social_links, name="artist_social_links"),
    path("delete_social_link_by_fields/", views.delete_social_link_by_fields, name="delete_social_link_by_fields"),
    path("apply_coupon/", views.apply_coupon, name="apply_coupon"),
    path("del_apply_coupon/", views.del_apply_coupon, name="del_apply_coupon"),
    path("artist/<slug:slug>/create_coupon/", views.create_coupon, name="create_coupon"),
    path("coupon/<int:coupon_id>/delete/", views.delete_coupon, name="delete_coupon"),
    path("donation_on/", views.donation_on, name="donation_on"),
    path("donation_off/", views.donation_off, name="donation_off"),
]
