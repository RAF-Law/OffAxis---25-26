import csv
import json
import math
import re
from urllib.parse import urlencode, urlparse

import stripe
import os
from datetime import timedelta
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse, QueryDict
from django.http.response import (HttpResponseBadRequest,
                                  HttpResponseForbidden,
                                  HttpResponseNotAllowed)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from decimal import Decimal, ROUND_HALF_UP

from OffAxis.helpers.pretix_catalogue import (
    PretixCatalogue,
    PretixCatalogueError,
)
from OffAxis.helpers.pretix_checkin import (
    check_in_ticket,
    PretixCheckinError,
)
from OffAxis.helpers.pretix_gig_sync import (
    PretixGigSyncError,
    ensure_pretix_item_for_gig,
)
from OffAxis.helpers.pretix_reservation import (
    PretixReservationError,
    reserve_cart_in_pretix,
)
from OffAxis.helpers.coupon_total import format_money, calculate_coupon_total
from OffAxis.helpers.checkout import (create_platform_payment_intent)
from OffAxis.helpers.coupon_validation import validate_cart_coupon
from .api.spotify_utils import get_artist_top_track
from .forms import (
    AddressForm,
    ClientForm,
    ContactInformationForm,
    GigForm,
    VenueForm,
    CreateCouponForm,
)
from .helpers.webhook_auth import verify_pretix_webhook_auth
from .helpers.stripe_webhook import (
    handle_account_updated,
    handle_payment_intent_succeeded,
)
from .helpers.cart import get_or_create_cart
from .models import (
    CMS,
    Artist,
    CartItem,
    ContactInformation,
    Festival,
    GenreTag,
    Gig,
    OrderItem,
    SocialLink,
    Ticket,
    ArtistCoupon,
    CartCoupon,
    PendingTransfer,
)

PLATFORM_FEE_PER_TICKET = Decimal(os.getenv("PLATFORM_FEE_PER_TICKET", "1.25"))


def components(request):
    return render(
        request,
        "components/components_show_room.html",
        {
            "test_options": [
                {"label": "United States", "value": "US"},
                {"label": "Canada", "value": "CA"},
                {"label": "Mexico", "value": "MX"},
            ]
        },
    )


def index(request):
    context = {}
    cms = CMS.objects.first()
    context["cms"] = cms
    context["just_announced_gigs"] = cms.just_announced_gigs.filter(is_approved=True)[:4]
    context["featured_gigs"] = cms.featured_gigs.filter(is_approved=True)[:4]
    context["artist_of_the_week"] = cms.artist_of_the_week
    return render(request, "Off_Axis/index.html", context)


def artist_search_suggestions(request):
    query = request.GET.get("q", "").strip()
    if len(query) < 1:
        return JsonResponse({"results": []})

    artists = (
        Artist.objects
        .filter(is_approved=True, user__username__icontains=query)
        .select_related("user")
        .order_by("user__username")[:8]
    )

    results = [{"name": a.user.username, "slug": a.slug} for a in artists]
    return JsonResponse({"results": results})


def artists_view(request):
    context = {}
    artists = Artist.objects.all()
    context["artists"] = artists
    return render(request, "Off_Axis/artists.html", context)


def create_gig(request, slug):
    artist = get_object_or_404(Artist, slug=slug)

    address_form = AddressForm(prefix="address")
    venue_form = VenueForm(prefix="venue")
    gig_form = GigForm(prefix="gig")

    if request.method == "POST":
        post_data = request.POST.copy()

        address_form = AddressForm(post_data, prefix="address")
        venue_form = VenueForm(post_data, prefix="venue")
        gig_form = GigForm(post_data, request.FILES, prefix="gig")

        if not address_form.is_valid():
            print(address_form.errors)
        if not venue_form.is_valid():
            print(venue_form.errors)
        if not gig_form.is_valid():
            print(gig_form.errors)

        if address_form.is_valid() and venue_form.is_valid() and gig_form.is_valid():
            try:
                requested_date = gig_form.cleaned_data["date"]
                requested_venue_name = venue_form.cleaned_data["name"].strip().lower()
                buffer = timedelta(hours=5)

                conflict = Gig.objects.filter(
                    venue__name__iexact=requested_venue_name,
                    date__gte=requested_date - buffer,
                    date__lte=requested_date + buffer,
                ).exists()
                if conflict:
                    context = {
                        "address_form": address_form,
                        "venue_form": venue_form,
                        "gig_form": gig_form,
                        "artist": artist,
                        "venue_conflict_error": "A gig is already scheduled at this venue on this date.",
                    }
                    return render(request, "Off_Axis/create_gig.html", context)

                with transaction.atomic():
                    address = address_form.save()
                    venue = venue_form.save(commit=False)
                    venue.address = address

                    if "venue-venue_picture" in request.FILES:
                        venue.venue_picture = request.FILES["venue-venue_picture"]
                    else:
                        return JsonResponse({"error": "Venue picture is required"}, status=400)
                    venue.save()

                    gig = gig_form.save(commit=False)
                    gig.venue = venue
                    gig.artist = artist
                    gig.booking_fee = Decimal("1.25")
                    if "gig-gig_picture" in request.FILES:
                        gig.gig_picture = request.FILES["gig-gig_picture"]
                    else:
                        return JsonResponse({"error": "Gig picture is required"}, status=400)

                    gig.save()
                    gig_form.save_m2m()
                    if all(
                        [
                            getattr(settings, "PRETIX_BASE_URL", ""),
                            getattr(settings, "PRETIX_API_TOKEN", ""),
                            getattr(settings, "PRETIX_ORGANIZER", ""),
                            getattr(settings, "PRETIX_EVENT", ""),
                        ]
                    ):
                        ensure_pretix_item_for_gig(gig)

                return redirect(reverse("artist", args=[artist.slug]))

            except PretixGigSyncError as e:
                return JsonResponse({"error": str(e)}, status=400)

    context = {
        "address_form": address_form,
        "venue_form": venue_form,
        "gig_form": gig_form,
        "artist": artist,
    }
    return render(request, "Off_Axis/create_gig.html", context)


def create_coupon(request, slug):
    artist = get_object_or_404(Artist, slug=slug)

    if request.user != artist.user:
        return redirect(reverse("index"))

    if request.method == "POST":
        form = CreateCouponForm(request.POST)

        if form.is_valid():
            coupon = form.save(commit=False)

            coupon.artist = artist
            coupon.save()

            return redirect(reverse("artist", args=[artist.slug]))

    else:
        form = CreateCouponForm()

    return render(request, "Off_Axis/create_coupon.html", {
        "form": form,
        "artist": artist,
    })


def artist_view(request, slug):
    artist = get_object_or_404(Artist, slug=slug)
    coupons = ArtistCoupon.objects.filter(artist=artist).order_by("expires_at")
    pending_transfers = PendingTransfer.objects.filter(
        artist=artist,
        status__in=["pending", "failed"]
    )

    if request.user == artist.user and artist.onboarded is True:
        pending_count = pending_transfers.count()
        total_cents = pending_transfers.aggregate(
            total=Sum("amount")
        )["total"] or 0
        pending_total = total_cents / 100
    else:
        pending_count = 0
        pending_total = 0

    # Get Spotify top track if artist has Spotify link
    top_track = None
    spotify_link = artist.social_links.filter(type="Spotify").first()
    if spotify_link:
        top_track = get_artist_top_track(spotify_link.url)

    genres = GenreTag.objects.all()
    select_options = []
    for each in genres:
        select_options.append({"label": each.tag, "value": each.tag})

    context = {
        "artist": artist,
        "options": select_options,
        "top_track": top_track,
        "coupons": coupons,
        "pending_count": pending_count,
        "pending_total": pending_total,
    }
    return render(request, "Off_Axis/artist.html", context)


def delete_coupon(request, coupon_id):
    coupon = get_object_or_404(ArtistCoupon, id=coupon_id)

    if request.user != coupon.artist.user:
        return redirect(reverse("index"))

    if request.method == "POST":
        artist_slug = coupon.artist.slug
        coupon.delete()

        return redirect("artist", slug=artist_slug)


def register(request):
    client_form = ClientForm()

    if request.method == "POST":
        client_form = ClientForm(request.POST)
        if client_form.is_valid():
            try:
                client = client_form.save()
                login(request, client.user)

                return redirect("/")

            except IntegrityError:
                return render(
                    request,
                    "registration/register.html",
                    {"error": "Username already exists", "clientForm": client_form},
                )

    return render(
        request,
        "registration/register.html",
        {"clientForm": client_form},
    )


def gigs(request):
    context = {}
    context["gigs"] = Gig.objects.all()

    return render(request, "Off_Axis/gigs.html", context)


def gig(request, artist, id):
    context = {}
    gig = Gig.objects.get(id=id)

    context["gig"] = gig
    context["tickets_sold"] = context["gig"].tickets_sold()
    context["capacity_last_few"] = context["gig"].capacity * 0.9

    # # Pretix ticket options
    # pretix_enabled = all(
    #     [
    #         getattr(settings, "PRETIX_BASE_URL", ""),
    #         getattr(settings, "PRETIX_API_TOKEN", ""),
    #         getattr(settings, "PRETIX_ORGANIZER", ""),
    #         getattr(settings, "PRETIX_EVENT", ""),
    #     ]
    # )

    # context["pretix_enabled"] = pretix_enabled
    # context["pretix_ticket_options"] = []
    # context["pretix_error"] = None

    # if pretix_enabled:
    #     try:
    #         context["pretix_ticket_options"] = PretixCatalogue().list_ticket_options()
    #     except PretixCatalogueError as e:
    #         context["pretix_error"] = str(e)

    return render(request, "Off_Axis/gig.html", context)


def login_redirect_view(request):
    if request.user.is_staff:
        return redirect("/admin/")
    elif hasattr(request.user, "artist") and request.user.artist.is_approved:
        return redirect(reverse("artist", args=[request.user.artist.slug]))
    else:
        return redirect("/")


@login_required
def my_tickets(request):
    if not hasattr(request.user, "client"):
        return HttpResponseForbidden()

    tickets = Ticket.objects.filter(user=request.user.client).order_by("-created_at")

    return render(
        request,
        "Off_Axis/my_tickets.html",
        {"tickets": tickets},
    )


@login_required
def client_profile(request):

    if hasattr(request.user, "artist") and request.user.artist.is_approved:
        return redirect("artist", slug=request.user.artist.slug)

    artist = getattr(request.user, "artist", None)

    genre_options = [{"label": g.tag, "value": g.tag} for g in GenreTag.objects.all()]
    favorite_genres = []
    if hasattr(request.user, "client"):
        favorite_genres = request.user.client.favorite_genres.all()

    genre_options = [{"label": g.tag, "value": g.tag} for g in GenreTag.objects.all()]
    return render(
        request,
        "Off_Axis/client_profile.html",
        {
            "artist": artist,
            "favorite_genres": favorite_genres,
            "genre_options": genre_options,
        },
    )


@login_required
def add_favorite_genre(request):
    if request.method == "POST":
        genre_tag = request.POST.get("genre")
        if not genre_tag:
            return JsonResponse({"error": "No genre provided"}, status=400)

        if not hasattr(request.user, "client"):
            return JsonResponse({"error": "user is not a client"}, status=403)

        client = request.user.client
        genre, _ = GenreTag.objects.get_or_create(tag=genre_tag)
        if client.favorite_genres.filter(tag=genre_tag).exists():
            return JsonResponse({"success": False, "error": "already_exists"})

        client.favorite_genres.add(genre)

        return JsonResponse({"success": True, "tag": genre.tag})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def clear_favorite_genres(request):
    if request.method == "POST":
        if not hasattr(request.user, "client"):
            return JsonResponse({"error": "user is not a client"}, status=403)

        client = request.user.client
        client.favorite_genres.clear()

        return JsonResponse({"success": True})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def become_artist(request):
    user = request.user

    if hasattr(user, "artist") and user.artist.is_approved:
        return redirect("artist", slug=user.artist.slug)

    if request.method == "POST":
        artist, _ = Artist.objects.get_or_create(user=user)
        return redirect("add_social_link", slug=artist.slug)

    return render(request, "registration/become_artist.html")


@login_required
def approve_gig(request, id):
    gig = get_object_or_404(Gig, id=id)
    if request.method == "POST":
        if "approve" in request.POST:
            gig.approve()
        else:
            gig.unapprove()
    return redirect(reverse("gig", args=[gig.artist.slug, gig.id]))


@login_required
def close_gig(request, id):
    if not request.user.is_staff:
        return HttpResponseForbidden()

    gig = get_object_or_404(Gig, id=id)
    if request.method == "POST":
        gig.is_closed = not gig.is_closed
        gig.save()

    return redirect(reverse("gig", args=[gig.artist.slug, gig.id]))


@login_required
def approve_artist(request, slug):
    artist = get_object_or_404(Artist, slug=slug)
    if request.method == "POST":
        artist.is_approved = "approve" in request.POST
        artist.save()
    return redirect(reverse("artist", args=[artist.slug]))


@login_required
def upload_profile_picture(request):
    artist_slug = request.POST.get("artist_slug")
    artist = get_object_or_404(Artist, slug=artist_slug)

    if artist.profile_picture:
        artist.profile_picture.delete()

    if (
        "profile_picture" in request.FILES
    ):  # Ensure the name matches the name in the JavaScript
        artist.profile_picture = request.FILES["profile_picture"]
        artist.save()
        return JsonResponse({"picture_url": artist.profile_picture.url})

    return JsonResponse({"error": "No file uploaded"}, status=400)


@login_required
def update_text(request):
    if request.method == "POST":
        section_id = request.POST.get("section_id")
        new_text = request.POST.get("new_text")

        artist_slug = request.POST.get("artist_slug")
        artist = get_object_or_404(Artist, slug=artist_slug)

        if section_id == "bio-text":
            artist.bio = new_text
            artist.save()
        else:
            return JsonResponse({"error": "Invalid section ID"}, status=400)

        return JsonResponse({"success": True})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def add_genre(request):
    if request.method == "POST":
        genre_tag = request.POST.get("genre")
        artist_slug = request.POST.get("artist_slug")
        artist = get_object_or_404(Artist, slug=artist_slug)

        genre, created = GenreTag.objects.get_or_create(tag=genre_tag)
        artist.genre_tags.add(genre)
        artist.save()

        return JsonResponse({"success": True})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def clear_artist_genres(request):
    if request.method == "POST":
        artist_slug = request.POST.get("artist_slug")
        artist = get_object_or_404(Artist, slug=artist_slug)

        artist.genre_tags.clear()
        return JsonResponse({"success": True})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def artist_ticket_stats(request, slug):
    artist = get_object_or_404(Artist, slug=slug)

    if request.user != artist.user and not request.user.is_staff:
        return HttpResponseForbidden("You are not allowed to view this page.")

    days = 30
    today = now().date()
    start_date = today - timedelta(days=days - 1)

    gigs = (
        Gig.objects.filter(artist=artist, date__date__gte=today)
        .select_related("venue", "venue__address")
        .order_by("date")
    )

    chart_cards = []
    chart_payload = []

    for gig in gigs:
        daily_sales = (
            OrderItem.objects.filter(
                gig=gig,
                order__status="paid",
                order__paid_at__date__gte=start_date,
                order__paid_at__date__lte=today,
            )
            .annotate(day=TruncDate("order__paid_at"))
            .values("day")
            .annotate(sold=Sum("quantity"))
            .order_by("day")
        )

        sales_by_day = {item["day"]: item["sold"] for item in daily_sales}
        labels = [(start_date + timedelta(days=i)).strftime("%d %b") for i in range(days)]
        values = [sales_by_day.get(start_date + timedelta(days=i), 0) for i in range(days)]

        venue_name = gig.venue.name if gig.venue else "Unknown venue"
        city = gig.venue.address.city if gig.venue and gig.venue.address else ""
        location = f"{venue_name}, {city}" if city else venue_name
        total_paid_tickets = (
            OrderItem.objects.filter(gig=gig, order__status="paid")
            .aggregate(total=Sum("quantity"))
            .get("total")
            or 0
        )

        chart_cards.append(
            {
                "gig_id": gig.id,
                "gig_date": gig.date.strftime("%d %b %Y"),
                "location": location,
                "total_last_30": sum(values),
                "total_all_time": total_paid_tickets,
            }
        )
        chart_payload.append(
            {
                "gig_id": gig.id,
                "labels": labels,
                "values": values,
            }
        )

    return render(
        request,
        "Off_Axis/artist_ticket_stats.html",
        {
            "artist": artist,
            "chart_cards": chart_cards,
            "chart_data_json": json.dumps(chart_payload),
            "days": days,
        },
    )


@login_required
def logout_view(request):
    logout(request)
    return redirect("/")


@user_passes_test(lambda u: u.is_staff)
def admin_logout_view(request):
    logout(request)
    return redirect("/admin/login/?next=/admin/")


@staff_member_required
def gig_awaiting_approval_view(request):
    gigs = Gig.objects.all().order_by("date")
    unapproved_gigs = [gig for gig in gigs if not gig.is_approved]
    approved_gigs = [gig for gig in gigs if gig.is_approved]

    for gig in unapproved_gigs + approved_gigs:
        try:
            gig.admin_change_url = reverse(
                f"admin:{gig._meta.app_label}_{gig._meta.model_name}_change", args=[gig.id]
            )
        except Exception:
            gig.admin_change_url = "#"

    context = {
        "unapproved_gigs": unapproved_gigs,
        "approved_gigs": approved_gigs,
    }
    return render(request, "admin/awaiting_gig_approval.html", context)


@staff_member_required
def admin_awaiting_approval_view(request):
    artists = Artist.objects.all()
    unapproved_artists = [artist for artist in artists if not artist.is_approved]
    approved_artists = [artist for artist in artists if artist.is_approved]
    context = {}
    context["unapproved_artists"] = unapproved_artists
    context["approved_artists"] = approved_artists
    return render(request, "admin/awaiting_artist_approval.html", context)


@staff_member_required
@require_POST
def admin_toggle_artist_approval(request):
    slug = request.POST.get("slug")
    if not slug:
        return JsonResponse({"error": "missing slug"}, status=400)

    artist = get_object_or_404(Artist, slug=slug)
    approve_val = request.POST.get("approve", "false")
    artist.is_approved = approve_val in ("true", "True", "1", "on")
    artist.save()
    return JsonResponse(
        {"success": True, "slug": artist.slug, "is_approved": artist.is_approved}
    )


@staff_member_required
@require_POST
def admin_toggle_artist_approvals_batch(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    approvals = data.get("approvals")
    if not isinstance(approvals, list):
        return JsonResponse({"error": "Invalid payload"}, status=400)

    slugs = [a.get("slug") for a in approvals if isinstance(a, dict) and "slug" in a]
    artists = Artist.objects.filter(slug__in=slugs)
    artist_map = {a.slug: a for a in artists}

    updated = []
    for item in approvals:
        slug = item.get("slug")
        approve = item.get("approve")
        if slug in artist_map and isinstance(approve, bool):
            artist = artist_map[slug]
            artist.is_approved = approve
            artist.save()
            updated.append(slug)

    return JsonResponse({"success": True, "updated": updated})


@staff_member_required
@require_POST
def admin_toggle_gig_approvals_batch(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
        approvals = payload.get("approvals", [])
    except Exception:
        return JsonResponse({"success": False, "error": "Invalid JSON"}, status=400)

    if not isinstance(approvals, list):
        return JsonResponse({"success": False, "error": "Invalid payload"}, status=400)

    updated = []
    for item in approvals:
        try:
            gig_id = int(item.get("slug"))
            approve = bool(item.get("approve"))
        except Exception:
            continue
        try:
            gig = Gig.objects.get(id=gig_id)
        except Gig.DoesNotExist:
            continue

        if approve:
            gig.approve()
        else:
            if gig.is_approved:
                gig.unapprove()
        updated.append(gig_id)

    return JsonResponse({"success": True, "updated": updated})


def cart(request):
    """
    On POST request add a gig to the cart.

    The user can add a maximum of `settings.MAX_CART_ITEMS` items to the cart.

    The user can add a maximum of `min(gig.tickets_available(),
    settings.MAX_CART_QUANTITY)` tickets to the cart for one gig.

    The request body should be:
    ```
    {
        "gig_id": <string> (required),
        "quantity": <int> (required, >= 0 and <= settings.MAX_CART_QUANTITY)
        (optional if action is "remove"),
        "action": "add" | "update" | "remove" (required)
    }
    ```
    """

    def response():
        url = reverse("cart")
        if context["error"]:
            url += f"?error={context['error']}"

        res = redirect(url)
        res.set_cookie("cart_id", str(cart.id))
        return res

    # find or create cart
    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart_items = CartItem.objects.filter(cart=cart)

    context = {
        "error": request.GET.get("error") or "",
        "cart": cart,
        "cart_items": cart_items,
        "cart_total_price": sum([item.total_price for item in cart_items]),
    }

    if request.method == "POST":
        query_dict = QueryDict(request.body)

        # get gig
        gig_id = int(query_dict.get("gig_id"))

        if not Gig.objects.filter(id=gig_id).exists():
            context["error"] = "Gig does not exist"
            return response()

        gig = Gig.objects.get(id=gig_id)

        if gig.is_closed:
            context["error"] = "Gig is closed"
            return response()

        existing_cart_item = CartItem.objects.filter(cart=cart, gig=gig).first()
        action = query_dict.get("action")

        if (action == "update" or action == "remove") and not existing_cart_item:
            context["error"] = "Item not in cart"
            return response()

        # get quantity
        if query_dict.get("quantity") is None and action != "remove":
            context["error"] = "Quantity required"
            return response()

        quantity = int(query_dict.get("quantity") or 0)
        if quantity < 0:
            context["error"] = "Quantity must be greater than or equal to 0"
            return response()

        if quantity > gig.tickets_available():
            # context["error"] = (
            #     f"Only {gig.tickets_available()} tickets available for '{
            #         gig.name()}'"
            # )
            return response()

        if (
            quantity + (existing_cart_item.quantity if existing_cart_item else 0)
            > settings.MAX_CART_QUANTITY
        ):
            context["error"] = (
                # f"Maximum of {settings.MAX_CART_QUANTITY} tickets can be added to cart for '{
                #     gig.name()}'"
            )
            return response()

        # get action
        if action not in ["add", "update", "remove"]:
            context["error"] = "Invalid action"
            return response()

        # validate action with params
        if action == "add" and quantity == 0:
            context["error"] = "Quantity must be greater than 0 to add item to cart"
            return response()

        if action == "add" and cart_items.count() >= settings.MAX_CART_ITEMS:
            context["error"] = (
                f"Maximum of {settings.MAX_CART_ITEMS} items can be added to cart"
            )
            return response()

        # perform action
        if action == "add":
            if existing_cart_item:
                existing_cart_item.quantity += quantity
            else:
                CartItem.objects.create(
                    cart=cart,
                    gig=gig,
                    quantity=quantity,
                    total_price=gig.full_price() * quantity,
                )
        elif action == "remove" or (action == "update" and quantity == 0):
            existing_cart_item.delete()
            existing_cart_item = None
        elif action == "update":
            existing_cart_item.quantity = quantity

        if existing_cart_item:
            existing_cart_item.total_price = (
                gig.full_price() * existing_cart_item.quantity
            )
            existing_cart_item.save()

        return response()
    context["STRIPE_PUBLISHABLE_KEY"] = settings.STRIPE_PUBLISHABLE_KEY

    # update the coupon-related stats
    cart_coupon, subtotal, discount, transaction_fee, total = calculate_coupon_total(cart)
    context["cart_coupon"] = cart_coupon
    context["subtotal"] = format_money(subtotal)
    context["discount"] = format_money(discount)
    context["transaction_fee"] = transaction_fee
    context["cart_total_price"] = format_money(total) + 1
    # that +1 means defaultly get donation on
    cart.donation = True
    cart.save()

    return render(request, "Off_Axis/cart.html", context)


@require_POST
def donation_off(request):
    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart.donation = False
    cart.save()
    cart_coupon, subtotal, discount, transaction_fee, total = calculate_coupon_total(cart)
    return JsonResponse({
        "success": True,
        "total": format_money(total),
    })


@require_POST
def donation_on(request):
    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart.donation = True
    cart.save()
    cart_coupon, subtotal, discount, transaction_fee, total = calculate_coupon_total(cart)
    total += 1
    return JsonResponse({
        "success": True,
        "total": format_money(total),
    })


def checkout(request):  # API view for JS use
    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart_items = CartItem.objects.filter(cart=cart)

    data = json.loads(request.body)
    email = data.get("email")

    if not cart_items.exists():
        return redirect(reverse("cart") + "?error=Cart is empty")

    payment_intent = create_platform_payment_intent(
        cart,
        cart_items,
        email,
    )

    return JsonResponse({
        "client_secret": payment_intent.client_secret
    })


@require_POST  # frontend view use
def apply_coupon(request):
    data = json.loads(request.body)
    code = data.get("code")

    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart_items = CartItem.objects.filter(cart=cart)

    coupon = ArtistCoupon.objects.filter(
        code=code,
    ).select_related("artist").first()

    if not coupon:
        return JsonResponse({"success": False, "error": "Invalid coupon"})

    if (
        not coupon.is_active
        or (coupon.expires_at and coupon.expires_at < timezone.now())
    ):
        coupon.is_active = False
        coupon.save()
        return JsonResponse({
            "success": False,
            "error": "Coupon expired"
        })

    has_artist = any(
        item.gig.artist_id == coupon.artist_id
        for item in cart_items
    )

    if not has_artist:
        return JsonResponse({"success": False, "error": "Coupon not applicable"})

    CartCoupon.objects.update_or_create(
        cart=cart,
        defaults={
            "artist": coupon.artist,
            "coupon": coupon
        }
    )

    subtotal = Decimal("0.00")
    discount = Decimal("0.00")
    total = Decimal("0.00")
    transaction_fee_total = Decimal("0.00")
    remaining_discount = Decimal("0.00")

    if coupon.type != "percentage":
        remaining_discount = coupon.num

    grouped = {}
    for item in cart_items:
        grouped.setdefault(item.gig.artist, []).append(item)

        transaction_fee_total += Decimal(PLATFORM_FEE_PER_TICKET) * item.quantity

    for artist, items in grouped.items():
        original = sum(
            (item.gig.price * item.quantity for item in items),
            Decimal("0.00")
        )

        subtotal += original

        if artist.id == coupon.artist_id:
            if coupon.type == "percentage":
                discount_amount = original * (coupon.num / Decimal("100"))
                discount += discount_amount
                total += (original - discount_amount)

            else:
                applied = min(remaining_discount, original)
                discount += applied
                total += (original - applied)
                remaining_discount -= applied

        else:
            total += original

    total += transaction_fee_total
    if cart.donation:
        total += 1
    return JsonResponse({
        "success": True,
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "fee": round(transaction_fee_total, 2),
        "total": round(total, 2),
        "couponcode": coupon.code,
    })


def del_apply_coupon(request):
    cart = get_or_create_cart(
        request.user if request.user.is_authenticated else None,
        request.COOKIES.get("cart_id"),
    )
    cart_items = CartItem.objects.filter(cart=cart)

    CartCoupon.objects.filter(cart=cart).delete()

    total = sum((item.gig.price + PLATFORM_FEE_PER_TICKET) * item.quantity for item in cart_items)

    if cart.donation:
        total += 1
    return JsonResponse({
        "success": True,
        "subtotal": round(total, 2),
        "total": round(total, 2),
    })


def checkout_completed(request):
    context = {
        "status": request.GET.get("status") or "success",
    }

    # clear cart only if checkout was successful
    if context["status"] == "success":
        cart = get_or_create_cart(
            request.user if request.user.is_authenticated else None,
            request.COOKIES.get("cart_id"),
        )
        CartItem.objects.filter(cart=cart).delete()
        CartCoupon.objects.filter(cart=cart).delete()

    return render(request, "Off_Axis/checkout/completed.html", context)


def password_change(request):
    return render(request, "registration/password_change_form.html")


def contact(request):
    cooldown_period = 60
    # cache_key = f"contact_form_{
    #     request.user.id if request.user.is_authenticated else request.META['REMOTE_ADDR']}"
    cache_key = ""
    contact_message_type = [
        {"value": key, "label": label} for key, label in ContactInformation.MESSAGE_TYPE
    ]

    last_submission = cache.get(cache_key)
    if last_submission:
        time_remaining = cooldown_period - (now() - last_submission).total_seconds()
        if time_remaining > 0:
            return render(
                request,
                "Off_Axis/contact.html",
                {
                    "form": ContactInformationForm(),
                    "cooldown": math.ceil(time_remaining),
                    "contact_message_type": contact_message_type,
                },
            )

    if request.method == "POST":
        form = ContactInformationForm(request.POST)

        if form.is_valid():
            form.save()
            cache.set(cache_key, now(), timeout=cooldown_period)

            base_url = reverse("contact")
            query_string = urlencode({"contact_page_submission_value": "success"})
            return redirect(f"{base_url}?{query_string}")

    else:
        form = ContactInformationForm()

    return render(
        request,
        "Off_Axis/contact.html",
        {"form": form, "contact_message_type": contact_message_type},
    )


def festivals(request):
    context = {
        "festivals": Festival.objects.filter(is_active=True),
    }

    return render(request, "Off_Axis/festivals.html", context)


def festival(request, slug):
    f = Festival.objects.get(slug=slug)
    context = {
        "festival": f,
        "artists": f.artists.all(),
    }

    return render(request, "Off_Axis/festival.html", context)


def social_link_validation(social_link, type):
    # validating social_link against type shown
    link_regex = {
        "YouTube": r"https://www\.youtube\.com/channel/[a-zA-Z0-9_-]+",
        "Spotify": r"https://open\.spotify\.com/artist/[a-zA-Z0-9]+",
        "Instagram": r"https://www\.instagram\.com/[a-zA-Z0-9_]+",
        "SoundCloud": r"https://soundcloud\.com/[a-zA-Z0-9_-]+",
        "WhatsApp": r"https://wa\.me/[0-9]+",
    }

    if not re.match(link_regex[type], social_link):
        return False
    return True


def add_social_link_on_artist(request):
    if request.method == "POST":
        artist_slug = request.POST.get("artist_slug", "").strip()

        social_type = request.POST.get("type")
        social_url = request.POST.get("url")

        artist = get_object_or_404(Artist, slug=artist_slug)

        if not social_link_validation(social_url, social_type):
            return JsonResponse({"error": "Invalid URL"}, status=400)

        social_link = SocialLink.objects.create(
            artist=artist, type=social_type, url=social_url
        )
        social_link.save()
        artist.social_links.add(social_link)
        artist.save()

        return JsonResponse({"success": True, "id": social_link.id})
    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def artist_social_links(request, slug):
    artist = get_object_or_404(Artist, slug=slug)

    if request.user != artist.user and not request.user.is_staff:
        return HttpResponseForbidden("Not allowed")

    links = [
        {"id": link.id, "type": link.type, "url": link.url}
        for link in artist.social_links.all()
    ]
    return JsonResponse({"links": links})


@login_required
def add_social_link(request, slug):
    artist = get_object_or_404(Artist, slug=slug)

    if request.user != artist.user:
        return HttpResponseForbidden(
            "You are not allowed to edit this artist's social links."
        )

    social_platforms = ["YouTube", "Spotify", "Instagram", "SoundCloud", "WhatsApp"]
    allowed_domains = {
        "spotify.com",
        "youtube.com",
        "soundcloud.com",
        "whatsapp.com",
        "instagram.com",
    }

    social_links_data = [
        {"type": platform, "link": artist.social_links.filter(type=platform).first()}
        for platform in social_platforms
    ]

    if request.method == "POST":
        social_type = request.POST.get("type")
        social_url = request.POST.get("url")

        if not social_type or not social_url:
            return redirect("add_social_link", slug=artist.slug)

        social_url = social_url.strip().lower()

        if not social_url.startswith(("http://", "https://")):
            social_url = "https://" + social_url

        parsed_url = urlparse(social_url)
        domain = parsed_url.netloc.replace("www.", "")

        if domain not in allowed_domains:
            return render(
                request,
                "Off_Axis/add_social_link.html",
                {
                    "artist": artist,
                    "social_links_data": social_links_data,
                    "allowed_domains": allowed_domains,
                    "error_message": f"Invalid URL! Only {', '.join(allowed_domains)} are allowed.",
                },
            )

        existing_link = artist.social_links.filter(type=social_type).first()
        if existing_link:
            return redirect("add_social_link", slug=artist.slug)

        social_link = SocialLink.objects.create(type=social_type, url=social_url)
        artist.social_links.add(social_link)

        return redirect("add_social_link", slug=artist.slug)

    return render(
        request,
        "Off_Axis/add_social_link.html",
        {
            "artist": artist,
            "social_links_data": social_links_data,
            "allowed_domains": allowed_domains,
        },
    )


@require_POST
def delete_social_link(request, social_link_id):
    social_link = get_object_or_404(SocialLink, id=social_link_id)
    social_link.delete()
    return JsonResponse({"success": True})


@login_required
def delete_social_link_by_fields(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    artist_slug = request.POST.get("artist_slug", "").strip()
    social_type = request.POST.get("type", "").strip()
    social_url = request.POST.get("url", "").strip()

    if not artist_slug or not social_type or not social_url:
        return JsonResponse({"error": "Missing data"}, status=400)

    artist = get_object_or_404(Artist, slug=artist_slug)

    if request.user != artist.user and not request.user.is_staff:
        return JsonResponse({"error": "Not allowed"}, status=403)

    link = artist.social_links.filter(type=social_type, url=social_url).first()
    if not link:
        return JsonResponse({"error": "Link not found"}, status=404)

    artist.social_links.remove(link)
    link.delete()
    return JsonResponse({"success": True})


@login_required
def remove_social_link(request, slug, social_type):

    artist = get_object_or_404(Artist, slug=slug)

    if request.user != artist.user:
        return HttpResponseForbidden("You are not allowed to remove this social link.")

    if request.method == "POST":
        social_link = artist.social_links.filter(type=social_type).first()
        if social_link:
            artist.social_links.remove(social_link)
            social_link.delete()

    return redirect("add_social_link", slug=artist.slug)


def scan_tickets(request):
    if not request.user.is_authenticated or not hasattr(request.user, "artist"):
        return HttpResponseForbidden()

    context = {
        "gigs": Gig.objects.filter(artist=request.user.artist).order_by("date")
        # "gigs": Gig.objects.all()
    }

    return render(request, "Off_Axis/scan_tickets.html", context)


def ticket_scanner(request, id):
    if not request.user.is_authenticated or not hasattr(request.user, "artist"):
        return HttpResponseForbidden()

    gig = Gig.objects.filter(artist=request.user.artist, id=id).first()
    if not gig:
        return HttpResponseForbidden()

    context = {"gig": gig}

    return render(request, "Off_Axis/ticket_scanner.html", context)


@csrf_exempt
def scan_ticket_api(request, code):
    if not request.user.is_authenticated or not hasattr(request.user, "artist"):
        return HttpResponseForbidden()

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    try:
        ticket = check_in_ticket(code, request.user.artist)
    except PretixCheckinError as e:
        return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse(
        status=200,
        data={
            "name": ticket.checkout_name,
            "email": ticket.checkout_email,
            "country": ticket.checkout_country,
            "postcode": ticket.checkout_postcode,
            "price": ticket.purchase_price,
            "discount_used": ticket.discount_used,
        },
    )


@login_required
def export_gig_tickets(request, id):
    if not request.user.is_staff:
        return HttpResponseForbidden()

    gig = get_object_or_404(Gig, id=id)
    tickets = Ticket.objects.filter(gig=gig)
    response = HttpResponse(content_type="text/csv")

    response["Content-Disposition"] = f'attachment; filename="{gig.name()}_tickets.csv"'
    writer = csv.writer(response)
    writer.writerow(
        [
            "Name",
            "Email",
            "Country",
            "Postcode",
            "Purchase Price",
            "Discount Used",
            "Gig Booking Fee",
            "Gig Price",
            "Purchase Date",
            "Ticket Used",
        ]
    )
    for ticket in tickets:
        writer.writerow(
            [
                ticket.checkout_name,
                ticket.checkout_email,
                ticket.checkout_country,
                ticket.checkout_postcode,
                ticket.purchase_price,
                ticket.discount_used,
                ticket.gig.booking_fee,
                ticket.gig.price,
                ticket.created_at,
                ticket.is_used,
            ]
        )

    return response


@csrf_exempt
def pretix_webhook(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if not verify_pretix_webhook_auth(request):
        return JsonResponse({"error": "Invalid or missing webhook auth"}, status=403)

    # at the moment we accept authenticated Pretix webhooks;
    # Pretix event processing to be integreated in a subsequent issue.
    return JsonResponse({"success": True}, status=200)


@csrf_exempt
def stripe_webhook(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

    secrets = [
        os.getenv("STRIPE_WEBHOOK_SECRET_PLATFORM"),
        os.getenv("STRIPE_WEBHOOK_SECRET_CONNECT"),
    ]

    event = None

    for secret in secrets:
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, secret
            )
            break
        except Exception:
            return HttpResponseBadRequest(status=400)

    # Handle the event
    if not event:
        return HttpResponseBadRequest(status=400)

    if event["type"] == "account.updated":
        handle_account_updated(event)

    if event["type"] == "payment_intent.succeeded":
        handle_payment_intent_succeeded(event)

    return HttpResponse(status=200)


def stripe_set_up(request):
    if not request.user.is_authenticated or not request.user.artist:
        return HttpResponseForbidden()
    stripe.api_key = settings.STRIPE_SECRET_KEY
    artist = request.user.artist

    if not artist.stripe_account_id:
        account = stripe.Account.create(
            type="express",
        )
        artist.stripe_account_id = account.id
        artist.save()

    if not artist.onboarded:
        refresh_url = request.build_absolute_uri(
            reverse("artist", kwargs={"slug": artist.slug})
        )
        return_url = request.build_absolute_uri(
            reverse("index")
        )
        link = stripe.AccountLink.create(
            account=artist.stripe_account_id,
            refresh_url=refresh_url,
            return_url=return_url,
            type="account_onboarding",
        )
        return redirect(link.url)

    # onboarding completed
    dashboard_link = stripe.Account.create_login_link(artist.stripe_account_id)
    return redirect(dashboard_link.url)
