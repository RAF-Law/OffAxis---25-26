from OffAxis.models import Ticket

class PretixCheckinError(Exception):
    """Raised when a Pretix-synced ticket is not able to be checked-in."""

def check_in_ticket(code, artist):
    """Validates and performs check-in for a Pretix-synced ticket for the given artist."""
    ticket = (
        Ticket.objects.filter(qr_code_data=code)
        .select_related("gig__artist")
        .first()
    )
    
    if not ticket:
        raise PretixCheckinError("Ticket Not Found.")
    
    if ticket.gig.artist_id != artist.id:
        raise PretixCheckinError("This ticket does not belong to this artist.")
    
    if ticket.is_used:
        raise PretixCheckinError("Ticket has already been checked in.")
    
    ticket.is_used = True
    ticket.save(update_fields=["is_used"])
    
    return ticket
