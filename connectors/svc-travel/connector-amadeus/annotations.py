"""Effect annotations for the Amadeus capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "amadeus.airline_lookup": {"effect": "read", "unscoped": True},
    "amadeus.airport_search": {"effect": "read"},
    "amadeus.flight_cheapest_date_search": {"effect": "read"},
    "amadeus.flight_delay_prediction": {"effect": "read"},
    "amadeus.flight_inspiration_search": {"effect": "read"},
    "amadeus.flight_offers_price": {"effect": "read"},
    "amadeus.flight_offers_search": {"effect": "read"},
    "amadeus.flight_status": {"effect": "read"},
    "amadeus.hotel_offers_search": {"effect": "read"},
    "amadeus.hotel_search": {"effect": "read"},
    "amadeus.points_of_interest": {"effect": "read"},
    "amadeus.transfer_offers_search": {"effect": "read"},
    "amadeus.trip_purpose_prediction": {"effect": "read"},
}
