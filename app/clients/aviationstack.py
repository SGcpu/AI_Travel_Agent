import asyncio
import json
import os
from typing import Any, Optional
import httpx

from app.core.config import settings
from app.schemas.flight import AirportInfo, FlightEndpoint, FlightStatus


class AviationstackError(Exception):
    """Raised when Aviationstack returns an API-level or HTTP error."""


class AviationstackClient:
    def __init__(self) -> None:
        self.base_url = settings.AVIATIONSTACK_BASE_URL.rstrip("/")
        self.api_key = settings.AVIATIONSTACK_API_KEY
        self.mock_mode = settings.MOCK_AVIATIONSTACK
        self.fixtures_dir = os.path.join(
            os.path.dirname(settings.BASE_DIR), "tests", "fixtures"
        )

    def _load_fixture(self, filename: str) -> dict[str, Any]:
        path = os.path.join(self.fixtures_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)


    async def _request(
        self, endpoint: str, params: dict[str, Any], max_retries: int = 2
    ) -> dict[str, Any]:
        if not self.api_key:
            raise AviationstackError("AVIATIONSTACK_API_KEY is not set.")

        query = {"access_key": self.api_key, **{k: v for k, v in params.items() if v is not None}}
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            for attempt in range(max_retries + 1):
                try:
                    resp = await client.get(url, params=query)

                    # Do NOT retry client/auth/quota errors (4xx)
                    if 400 <= resp.status_code < 500:
                        raise AviationstackError(
                            f"Aviationstack client error {resp.status_code}: {resp.text}"
                        )

                    resp.raise_for_status()
                    payload = resp.json()

                    # Aviationstack sometimes returns HTTP 200 with an {"error": {...}} body
                    if "error" in payload:
                        raise AviationstackError(
                            f"Aviationstack API error: {payload['error']}"
                        )
                    return payload

                except (httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                    if attempt == max_retries:
                        raise AviationstackError(f"Request failed after retries: {exc}") from exc
                    await asyncio.sleep(0.5 * (2 ** attempt))  # Exponential backoff: 0.5s, 1.0s

        raise AviationstackError("Unexpected retry loop exit.")

    @staticmethod
    def _normalize_flight(raw: dict[str, Any]) -> FlightStatus:
        dep = raw.get("departure") or {}
        arr = raw.get("arrival") or {}
        airline = raw.get("airline") or {}
        flight = raw.get("flight") or {}

        allowed_states = {"scheduled", "active", "landed", "cancelled", "incident", "diverted"}
        raw_status = (raw.get("flight_status") or "unknown").lower()
        status = raw_status if raw_status in allowed_states else "unknown"

        return FlightStatus(
            flight_iata=flight.get("iata"),
            flight_number=flight.get("number"),
            airline_name=airline.get("name"),
            airline_iata=airline.get("iata"),
            flight_date=raw.get("flight_date"),
            flight_status=status,
            departure=FlightEndpoint(
                airport=dep.get("airport"),
                iata=dep.get("iata"),
                terminal=dep.get("terminal"),
                gate=dep.get("gate"),
                delay_minutes=dep.get("delay"),
                scheduled=dep.get("scheduled"),
                estimated=dep.get("estimated"),
                actual=dep.get("actual"),
            ),
            arrival=FlightEndpoint(
                airport=arr.get("airport"),
                iata=arr.get("iata"),
                terminal=arr.get("terminal"),
                gate=arr.get("gate"),
                delay_minutes=arr.get("delay"),
                scheduled=arr.get("scheduled"),
                estimated=arr.get("estimated"),
                actual=arr.get("actual"),
            ),
        )

    async def get_flights(
        self,
        flight_iata: Optional[str] = None,
        dep_iata: Optional[str] = None,
        arr_iata: Optional[str] = None,
        airline_iata: Optional[str] = None,
    ) -> list[FlightStatus]:
        if self.mock_mode:
            payload = self._load_fixture("flights_sample.json")
            rows = payload.get("data", [])
            if flight_iata:
                rows = [
                    r for r in rows
                    if (r.get("flight") or {}).get("iata", "").upper() == flight_iata.upper()
                ]
            return [self._normalize_flight(r) for r in rows]

        payload = await self._request(
            "flights",
            {
                "flight_iata": flight_iata,
                "dep_iata": dep_iata,
                "arr_iata": arr_iata,
                "airline_iata": airline_iata,
                "limit": 10,
            },
        )
        return [self._normalize_flight(r) for r in payload.get("data", [])]

    async def search_airports(self, search: str) -> list[AirportInfo]:
        if self.mock_mode:
            payload = self._load_fixture("airports_sample.json")
            q = search.lower()
            rows = [
                r for r in payload.get("data", [])
                if q in r.get("airport_name", "").lower() or q in r.get("iata_code", "").lower()
            ]
        else:
            payload = await self._request("airports", {"search": search, "limit": 5})
            rows = payload.get("data", [])

        return [
            AirportInfo(
                airport_name=r.get("airport_name", "Unknown"),
                iata_code=r.get("iata_code", ""),
                icao_code=r.get("icao_code"),
                city_iata_code=r.get("city_iata_code"),
                country_name=r.get("country_name"),
                timezone=r.get("timezone"),
            )
            for r in rows
            if r.get("iata_code")
        ]


aviationstack_client = AviationstackClient()