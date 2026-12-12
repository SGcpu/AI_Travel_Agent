from typing import Literal, Optional, List
from pydantic import BaseModel, Field

FlightState = Literal[
    "scheduled", "active", "landed", "cancelled", "incident", "diverted", "unknown"
]

class FlightEndpoint(BaseModel):
    """Represent the dept or arrival details"""
    airport: Optional[str] = None
    iata: Optional[str] = None
    terminal: Optional[str] = None
    gate: Optional[str] = None
    delay_minutes: Optional[int] = None
    scheduled: Optional[str] = None
    estimated: Optional[str] = None
    actual: Optional[str] = None


class FlightStatus(BaseModel):
    """Represents the live status and flight details"""
    flight_iata: Optional[str] = None
    flight_number: Optional[str] = None
    airline_name: Optional[str] = None
    airline_iata: Optional[str] = None
    flight_date: Optional[str] = None
    flight_status: FlightState = "unknown"
    departure: FlightEndpoint
    arrival: FlightEndpoint
    
class AirportInfo(BaseModel):
    """Add fields for airport lookup"""
    airport_name: str
    iata_code: str
    icao_code: Optional[str] = None
    city_iata_code: Optional[str] = None
    country_name: Optional[str] = None
    timezone: Optional[str] = None
    

class FlightSearchResponse(BaseModel):
    """Add fields"""
    success: bool
    source: Literal["live_api", "cache", "mock"]
    count: int = 0
    flights: List[FlightStatus] = Field(default_factory=list)
    error: Optional[str] = None
    