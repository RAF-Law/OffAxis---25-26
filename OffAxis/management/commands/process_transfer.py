# payments/management/commands/process_transfers.py
import stripe
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.conf import settings

from OffAxis.models import PendingTransfer

stripe.api_key = settings.STRIPE_SECRET_KEY

"""
This is a command that will be running weekly. Configured on server only.
Making payouts to artists from PendingTransfer.
This design is for avoiding insufficient balances when doing transfers
& prevent cases where the payout occurs too early and then customer requests for a refund.
"""


class Command(BaseCommand):
    help = "Process eligible pending transfers"

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of transfers to process per run",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        now = timezone.now()

        self.stdout.write(self.style.SUCCESS("Starting transfer processing..."))

        with transaction.atomic():
            transfers = (
                PendingTransfer.objects
                .select_for_update(skip_locked=True)
                .filter(
                    status__in=["pending", "failed"],
                    available_at__lte=now,
                )
                .order_by("available_at")[:limit]
            )

            if not transfers:
                self.stdout.write("No eligible transfers found.")
                return

            for pt in transfers:
                self.process_single_transfer(pt)

        self.stdout.write(self.style.SUCCESS("Transfer processing finished."))

    def process_single_transfer(self, pt):
        if pt.stripe_transfer_id:
            self.stdout.write(
                f"Skipping {pt.id}, already transferred: {pt.stripe_transfer_id}"
            )
            return

        try:
            transfer = stripe.Transfer.create(
                amount=pt.amount,
                currency="gbp",
                destination=pt.artist.stripe_account_id,
                transfer_group=f"order_{pt.order_id}",
                metadata={
                    "pending_transfer_id": pt.id,
                    "order_id": pt.order_id,
                },
                idempotency_key=f"pending_transfer_{pt.id}",
            )

            pt.status = "transferred"
            pt.stripe_transfer_id = transfer.id
            pt.transferred_at = timezone.now()
            pt.save(update_fields=["status", "stripe_transfer_id", "transferred_at"])

            self.stdout.write(
                self.style.SUCCESS(f"Transfer success: {pt.id} -> {transfer.id}")
            )

        except stripe.error.StripeError as e:
            pt.status = "failed"
            pt.save(update_fields=["status"])

            self.stdout.write(
                self.style.ERROR(f"Stripe error for {pt.id}: {str(e)}")
            )

        except Exception as e:
            pt.status = "failed"
            pt.save(update_fields=["status"])

            self.stdout.write(
                self.style.ERROR(f"Unexpected error for {pt.id}: {str(e)}")
            )
