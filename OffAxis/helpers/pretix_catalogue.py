"""
Pretix ticket catalogue helpers (read-only)

purpose:
- fetch items and variations from Pretix via PretixClient
- normalize into simple struccture for Django views/templates

* Read-only listing for now (no cart positions, no order creation)
"""
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from django.conf import settings

from OffAxis.helpers.pretix_client import PretixClient, PretixAPIError

@dataclass
class TicketOption:
    item_id: int
    item_name: str
    variation_id: Optional[int]
    variation_name: Optional[str]
    price: Optional[str] # Pretix often returns money as a string
    active: bool
    
class PretixCatalogueError(Exception):
    """Raised when catalogue operations fail"""
    pass
    
class PretixCatalogue:
    def __init__(self, client: Optional[PretixClient] = None):
        try:
            self.client = client or PretixClient()
        except PretixAPIError as e:
            # Convert PretixClient config errors into a catalogue level error
            raise PretixCatalogueError(str(e)) from e
        
    def _org(self) -> str:
        if not getattr(settings, "PRETIX_ORGANIZER", ""):
            raise PretixCatalogueError("Missing PRETIX_ORGANIZER in settings.")
        return settings.PRETIX_ORGANIZER
        
    def _event(self) -> str:
        if not getattr(settings, "PRETIX_EVENT", ""):
            raise PretixCatalogueError("Missing PRETIX_EVENT in settings.")
        return settings.PRETIX_EVENT

    def list_items(self) -> List[Dict[str, Any]]:
        """ Return raw Pretix items for the configured organizer/event."""
        org = self._org()
        event = self._event()
        try:
            data = self.client.get(f"/api/v1/organizers/{org}/events/{event}/items/")
            return data.get("results", [])
        except PretixAPIError as e:
            raise PretixCatalogueError(str(e)) from e
            
    def list_variations(self, item_id: int) -> List[Dict[str, Any]]:
        """Return raw Pretix variations for a given item"""
        org = self._org()
        event = self._event()
        try:
            data = self.client.get(f"/api/v1/organizers/{org}/events/{event}/items/{item_id}/variations/")
            return data.get("results", [])
        except PretixAPIError as e:
            raise PretixCatalogueError(str(e)) from e
    
    def list_ticket_options(self) -> List[TicketOption]:
        """ Return flattened ticket options:
        - If an item has variations: one TicketOption per variation
        - Else, one TicketOption for the item itself
        """
        options: List[TicketOption] = []
        
        for item in self.list_items():
            item_id = int(item["id"])
            
            # Pretix returns multilingual fields; prefer English but fall back safely
            item_name = item.get("name", {}).get("en") or str(item.get("name"))
            item_active = bool(item.get("active", True))
            price = item.get("default_price")
            
            # Pretix items may or may not have variations
            variations = self.list_variations(item_id)
            
            if variations:
                for v in variations:
                    v_id = int(v["id"])
                    v_name = v.get("value", {}).get("en") or str(v.get("value"))
                    v_active = bool(v.get("active", True))
                    
                    options.append(
                        TicketOption(
                            item_id=item_id,
                            item_name=item_name,
                            variation_id=v_id,
                            variation_name=v_name,
                            price=price,
                            active=item_active and v_active,
                        )
                    )
            else:
                options.append(
                    TicketOption(
                        item_id=item_id,
                        item_name=item_name,
                        variation_id=None,
                        variation_name=None,
                        price=price,
                        active=item_active,
                    )
                )
                
        return options
            
