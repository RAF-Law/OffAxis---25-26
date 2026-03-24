import uuid
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.contrib.auth.models import User
from django.template.defaultfilters import slugify
from django.utils import timezone


# Client will always be made when a user is made.
class Client(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    cart = models.OneToOneField("Cart", null=True, on_delete=models.CASCADE)
    favorite_genres = models.ManyToManyField("GenreTag", blank=True)
    billing_info = models.CharField(
        max_length=100, blank=True
    )  # This will need to change to link to a billing model.
    phone_number = models.CharField(max_length=100, blank=True)

    def __str__(self):

        return self.user.username


# Artist will be made if a user decides then will have to be approved by an admin.
class Artist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="artist")
    cart = models.OneToOneField("Cart", null=True, on_delete=models.CASCADE)
    bio = models.TextField(max_length=500, blank=True)
    is_approved = models.BooleanField(default=False)
    profile_picture = models.ImageField(upload_to="artists/", null=True, blank=True)
    social_links = models.ManyToManyField("SocialLink", blank=True)
    genre_tags = models.ManyToManyField("GenreTag", blank=True)
    slug = models.SlugField(unique=True, default="default-slug")

    stripe_account_id = models.CharField(max_length=255, blank=True, null=True)
    onboarded = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        self.slug = slugify(self.user.username)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.user.username


# social link attribute.
class SocialLink(models.Model):
    SPOTIFY = "Spotify"
    YOUTUBE = "YouTube"
    SOUNDCLOUD = "SoundCloud"
    INSTAGRAM = "Instagram"
    WHATSAPP = "WhatsApp"

    SOCIAL_CHOICES = [
        (SPOTIFY, "Spotify"),
        (YOUTUBE, "YouTube"),
        (SOUNDCLOUD, "SoundCloud"),
        (INSTAGRAM, "Instagram"),
        (WHATSAPP, "WhatsApp"),
    ]

    type = models.CharField(max_length=100, choices=SOCIAL_CHOICES)
    url = models.URLField()

    def __str__(self):
        return f"{self.type}: {self.url}"


# genre tag attribute.
class GenreTag(models.Model):
    tag = models.CharField(max_length=100)

    def __str__(self):
        return self.tag


class ContactInformation(models.Model):
    # Arbitrary max lengths, can be changed
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(max_length=254)
    message_content = models.TextField(max_length=2000)

    MESSAGE_TYPE = [
        ("general_question", "General Question"),
        ("cant_find_tickets", "I can't find my tickets"),
        ("ticket_query", "Ticket Query"),
        ("press_enquiry", "Press Enquiry"),
    ]
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email}) {self.message_type}"


class Gig(models.Model):
    artist = models.ForeignKey("Artist", on_delete=models.CASCADE, related_name="gigs")
    venue = models.ForeignKey("Venue", on_delete=models.CASCADE)
    supporting_artists = models.ManyToManyField(
        "Artist", blank=True, related_name="supporting_artists"
    )  # strip out in the future
    date = models.DateTimeField()
    price = models.DecimalField(max_digits=19, decimal_places=2)
    booking_fee = models.DecimalField(max_digits=19, decimal_places=2, default=Decimal("1.25"))
    capacity = models.IntegerField()
    description = models.TextField(max_length=500)
    gig_picture = models.ImageField(upload_to="gigs/", null=True, blank=True)
    is_approved = models.BooleanField(default=False)

    # Pretix Mappings
    pretix_item_id = models.IntegerField(null=True, blank=True)
    pretix_variation_id = models.IntegerField(null=True, blank=True)

    is_closed = models.BooleanField(default=False)

    def tickets(self):
        return Ticket.objects.filter(gig=self.id)

    def tickets_sold(self):
        return self.tickets().count()

    def tickets_available(self):
        return max(0, self.capacity - self.tickets_sold())

    def full_price(self):
        return self.price + self.booking_fee

    def name(self, upper_artist_name=True, with_city=False, with_date=False):
        name = self.artist.user.username

        if upper_artist_name:
            name = name.upper()

        if with_city:
            name = f"{self.artist.user.username} - {self.venue.address.city}"

        if with_date:
            name = f"{name} - {self.date.strftime('%d/%m/%Y')}"

        return name

    def approve(self):
        self.is_approved = True
        self.save(update_fields=["is_approved"])

        from OffAxis.helpers.pretix_gig_sync import ensure_pretix_item_for_gig
        transaction.on_commit(lambda: ensure_pretix_item_for_gig(self))

    def unapprove(self):
        self.is_approved = False
        self.save(update_fields=["is_approved"])
        CMS.objects.filter(just_announced_gigs=self).update()


class Venue(models.Model):
    name = models.TextField(max_length=500)
    address = models.OneToOneField("Address", on_delete=models.CASCADE)
    description = models.TextField(max_length=500)
    venue_picture = models.ImageField(
        upload_to="venues/", null=True, blank=True, max_length=300
    )


# This model is no longer in use please don't use this. It was used by old checkout & scanning logic
class Ticket(models.Model):
    gig = models.ForeignKey("Gig", on_delete=models.CASCADE)
    user = models.ForeignKey("Client", on_delete=models.CASCADE, null=True)
    checkout_email = models.EmailField()
    checkout_name = models.TextField(max_length=256)
    checkout_postcode = models.TextField(max_length=256)
    checkout_country = models.TextField(max_length=256)
    purchase_price = models.DecimalField(max_digits=19, decimal_places=2)
    discount_used = models.TextField(max_length=256, blank=True)
    is_used = models.BooleanField(default=False)
    qr_code = models.ImageField(upload_to="ticket-qr-codes/", blank=True, null=True)
    qr_code_data = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(
        auto_now_add=True,
    )


class Address(models.Model):
    line_1 = models.TextField(max_length=256)
    line_2 = models.TextField(max_length=256)
    country = models.TextField(max_length=256)
    city = models.TextField(max_length=256)
    state_or_province = models.TextField(max_length=256)
    post_code = models.TextField(max_length=64)


# Mutable object
class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.BooleanField(default=True)
    pretix_reservation_token = models.CharField(max_length=255, blank=True, null=True)
    pretix_reservation_expires_at = models.DateTimeField(blank=True, null=True)

    def set_pretix_reservation(self, token, expires_at):
        self.pretix_reservation_token = token
        self.pretix_reservation_expires_at = expires_at
        self.save(
            update_fields=["pretix_reservation_token", "pretix_reservation_expires_at"]
        )

    def clear_pretix_reservation(self):
        self.pretix_reservation_token = None
        self.pretix_reservation_expires_at = None
        self.save(
            update_fields=["pretix_reservation_token", "pretix_reservation_expires_at"]
        )

    def reservation_expired(self):
        if not self.pretix_reservation_expires_at:
            return True
        return timezone.now() >= self.pretix_reservation_expires_at


class CartItem(models.Model):
    cart = models.ForeignKey("Cart", on_delete=models.CASCADE)
    gig = models.ForeignKey("Gig", on_delete=models.CASCADE)
    quantity = models.IntegerField()
    total_price = models.DecimalField(max_digits=19, decimal_places=2)


class Festival(models.Model):
    name = models.TextField(max_length=256)
    description = models.TextField(max_length=1024)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    artists = models.ManyToManyField("Artist", blank=True)
    youtube_video_url = models.URLField(blank=True)
    slug = models.SlugField(unique=True, default="")
    is_active = models.BooleanField(default=True)
    festival_photo_url = models.URLField(blank=True)

    def save(self, *args, **kwargs):
        # Generate slug from username
        self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class CMS(models.Model):
    just_announced_gigs = models.ManyToManyField(
        "Gig", blank=True, related_name="just_announced_in_cms"
    )
    featured_gigs = models.ManyToManyField(
        "Gig", blank=True, related_name="featured_in_cms"
    )
    artist_of_the_week = models.ForeignKey(
        "Artist", on_delete=models.CASCADE, null=True
    )


class ArtistCoupon(models.Model):
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    code = models.CharField(max_length=8, unique=True,)  # 8 digits, must be unique
    type = models.CharField(
        max_length=20,
        choices=[
            ("percentage", "Percentage"),
            ("value", "Value"),
        ],
        default="percentage",
    )
    # num used by both percentage type & value (5 = 5% discount / 5￡ discount)
    num = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(0)])
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)


# Immutable snapshot of a cart. created at the point of clicking checkout
class Order(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.BooleanField(default=False)

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    cart = models.ForeignKey(Cart, on_delete=models.PROTECT)

    total_amount = models.DecimalField(max_digits=19, decimal_places=2, default=0)

    stripe_payment_intent_id = models.CharField(max_length=255)

    checkout_email = models.EmailField(default="")

    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("paid", "Paid"),
            ("failed", "Failed"),
            ("refunded", "Refunded"),
        ],
        default="pending",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.TextField(blank=True, null=True)

    @property
    def pretix_reservation_token(self):
        return self.cart.pretix_reservation_token

    @pretix_reservation_token.setter
    def pretix_reservation_token(self, value):
        self.cart.pretix_reservation_token = value

    @property
    def pretix_reservation_expires_at(self):
        return self.cart.pretix_reservation_expires_at

    @pretix_reservation_expires_at.setter
    def pretix_reservation_expires_at(self, value):
        self.cart.pretix_reservation_expires_at = value

    def set_reservation(self, token, expires_at):
        self.cart.set_pretix_reservation(token, expires_at)

    def clear_reservation(self):
        self.cart.clear_pretix_reservation()

    def reservation_expired(self):
        return self.cart.reservation_expired()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    gig = models.ForeignKey("Gig", on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price_at_purchase = models.DecimalField(max_digits=19, decimal_places=2)
    subtotal = models.DecimalField(max_digits=19, decimal_places=2)
    # The above two are calculated without platform fee


class OrderArtistTotal(models.Model):  # a snapshot of payment
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=19, decimal_places=2)


class CartCoupon(models.Model):  # one per cart
    cart = models.OneToOneField(Cart, on_delete=models.CASCADE)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    coupon = models.ForeignKey(ArtistCoupon, on_delete=models.CASCADE)
    applied_at = models.DateTimeField(auto_now_add=True)


class OrderCoupon(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    coupon = models.ForeignKey(ArtistCoupon, on_delete=models.CASCADE)


class PendingTransfer(models.Model):  # payout logic
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    artist = models.ForeignKey(Artist, on_delete=models.CASCADE)
    amount = models.IntegerField()

    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("transferred", "Transferred"),
            ("failed", "Failed"),
        ],
        default="pending",
    )

    stripe_transfer_id = models.CharField(max_length=255, null=True, blank=True)
    payment_intent_id = models.CharField(max_length=255)
    transferred_at = models.DateTimeField(null=True, blank=True)
    available_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
