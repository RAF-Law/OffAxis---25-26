from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.text import slugify
from django.urls import path
from . import views


from .forms import ArtistForm
from .models import (
    Artist,
    Client,
    SocialLink,
    GenreTag,
    Gig,
    ContactInformation,
    CMS,
    Order,
    OrderItem,
    PendingTransfer,
    ArtistCoupon,
    OrderCoupon,
)


class OffAxisAdminSite(AdminSite):
    site_header = "Off Axis Admin"
    index_template = "admin/index.html"

    def index(self, request, extra_context=None):
        context = {
            "app_list": self.get_app_list(request),
            "unapproved_artists": Artist.objects.filter(is_approved=False),
            "approved_artists": Artist.objects.filter(is_approved=True),
            "cms": CMS.objects.first(),
            "recent_unapproved_artists": Artist.objects.filter(
                is_approved=False
            ).order_by("-user__date_joined")[:5],
            "approved_gigs": Gig.objects.filter(is_approved=True),
            "unapproved_gigs": Gig.objects.filter(is_approved=False),
            "upcoming_unapproved_gigs": Gig.objects.filter(is_approved=False).order_by(
                "date"
            )[:5],
        }
        if extra_context:
            context.update(extra_context)
        return super().index(request, extra_context=context)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "awaiting-artist-approval/",
                self.admin_view(views.admin_awaiting_approval_view),
                name="awaiting_artist_approval",
            ),
            path(
                "awaiting-gig-approval/",
                self.admin_view(views.gig_awaiting_approval_view),
                name="awaiting_gig_approval",
            ),
        ]
        return custom + urls


class ArtistAdmin(admin.ModelAdmin):
    form = ArtistForm
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "cart",
                    "bio",
                    "is_approved",
                    "profile_picture",
                    "social_links",
                    "genre_tags",
                    "slug",
                    "stripe_account_id",
                    "onboarded",
                )
            },
        ),
    )
    list_display = ("user", "is_approved", "slug", "stripe_account_id", "onboarded")
    search_fields = ("user__username", "slug")
    list_filter = ("is_approved",)

    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug = slugify(obj.user.username)
        super().save_model(request, obj, form, change)


@admin.register(ContactInformation)
class ContactInformationAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "email",
        "message_type",
        "message_content",
    )
    list_filter = ("message_type",)
    search_fields = ("first_name", "last_name", "email", "message_type")


admin_site = OffAxisAdminSite(name="OffAxisAdmin")
admin_site = OffAxisAdminSite(name="admin")
admin.site = admin_site
admin_site.register(Artist, ArtistAdmin)
admin.site.register(Client)
admin.site.register(SocialLink)
admin.site.register(GenreTag)
admin.site.register(Gig)
admin.site.register(CMS)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PendingTransfer)
admin.site.register(ArtistCoupon)
admin.site.register(OrderCoupon)
