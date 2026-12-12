from typing import Optional
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.cache.cache import travel_cache
from app.clients.aviationstack import AviationstackError, aviationstack_client
from app.schemas.flight import AirportInfo, FlightSearchResponse, FlightStatus


class FlightLookupInput(BaseModel):
    flight_iata: Optional[str] = Field(
        default=None,
        description="IATA flight code such as 'AI864' or '6E204'.",
    )
    dep_iata: Optional[str] = Field(
        default=None,
        description="3-letter departure airport IATA code (e.g., 'BOM').",
    )
    arr_iata: Optional[str] = Field(
        default=None,
        description="3-letter arrival airport IATA code (e.g., 'DEL').",
    )


class AirportLookupInput(BaseModel):
    query: str = Field(
        min_length=2,
        description="City or airport name or IATA code to resolve (e.g., 'Mumbai', 'DEL').",
    )


@tool("get_flight_status", args_schema=FlightLookupInput)
async def get_flight_status(
    flight_iata: Optional[str] = None,
    dep_iata: Optional[str] = None,
    arr_iata: Optional[str] = None,
) -> FlightSearchResponse:
    """Fetch live flight status, delays, terminals, and gates using Aviationstack."""
    if not any([flight_iata, dep_iata, arr_iata]):
        return FlightSearchResponse(
            success=False,
            source="cache",
            error="Provide at least one of flight_iata, dep_iata, or arr_iata.",
        )

    cache_key = f"flight:{flight_iata or ''}:{dep_iata or ''}:{arr_iata or ''}".upper()
    cached = travel_cache.get(cache_key)
    if cached is not None:
        flights = [FlightStatus.model_validate(item) for item in cached]
        return FlightSearchResponse(success=True, source="cache", count=len(flights), flights=flights)

    try:
        flights = await aviationstack_client.get_flights(
            flight_iata=flight_iata, dep_iata=dep_iata, arr_iata=arr_iata
        )
    except AviationstackError as exc:
        return FlightSearchResponse(success=False, source="live_api", error=str(exc))

    source = "mock" if aviationstack_client.mock_mode else "live_api"
    if not aviationstack_client.mock_mode:
        travel_cache.set(cache_key, [f.model_dump() for f in flights], tier="aviation_live")

    return FlightSearchResponse(success=True, source=source, count=len(flights), flights=flights)


@tool("lookup_airport", args_schema=AirportLookupInput)
async def lookup_airport(query: str) -> list[dict]:
    """Resolve an airport or city name to its 3-letter IATA airport code."""
    cache_key = f"airport:{query.strip().lower()}"
    cached = travel_cache.get(cache_key)
    if cached is not None:
        return cached

    airports: list[AirportInfo] = await aviationstack_client.search_airports(query)
    serialized = [a.model_dump() for a in airports]

    if not aviationstack_client.mock_mode and serialized:
        travel_cache.set(cache_key, serialized, tier="low")

    return serialized


all_flight_tools = [get_flight_status, lookup_airport]