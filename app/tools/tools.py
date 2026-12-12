import os
from typing import Dict
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from app.cache.cache import train_cache
from app.crawlee.crawl import crawlpage
from app.crawlee.live_train import live_train_status
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from typing import Literal
from pydantic import BaseModel
from tavily import TavilyClient
from datetime import datetime

tavily = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)



Day = Literal[
    "Sun",
    "Mon",
    "Tue",
    "Wed",
    "Thu",
    "Fri",
    "Sat",
]

class FlightSearchInput(BaseModel):
    origin: str = Field(description="3-letter airport code for departure city (e.g., 'BOM', 'DEL', 'NMI').")
    destination: str = Field(description="3-letter airport code for destination city (e.g., 'BHO', 'MAA').")
    travel_date: str = Field(description="Date of travel in DDMMYYYY format. Example: 17th June 2026 becomes '17062026'.")

class SourceStation(BaseModel):
    code: str
    name: str
    departure_time: str


class DestinationStation(BaseModel):
    code: str
    name: str
    arrival_time: str


class Features(BaseModel):
    pantry: bool
    superfast: bool
    overnight: bool
    catering: bool


class RouteStop(BaseModel):
    station_code: str
    station_name: str

    arrival: str | None = None
    departure: str | None = None

    stop_time: str

    distance_km: int | None = None
    platform: int | None = None

    route_number: str
    day: str
    avg_delay: str


class TrainInfo(BaseModel):
    train_number: str | None = None
    train_name: str

    rating: float

    source: SourceStation
    destination: DestinationStation

    duration: str
    stops: int

    running_days: list[Day]

    features: Features

    route: list[RouteStop]

    route_lookup: dict[str, int]


class TrainNumberInput(BaseModel):
    train_number: str = Field(
        description="The 5-digit Indian Railways train number (e.g., '12952', '12010')."
    )

class CurrentStation(BaseModel):
    name: str
    delay_minutes: Optional[int]
    state: str


class LiveStationStatus(BaseModel):
    station_name: str

    distance_km: Optional[int]

    actual_arrival: Optional[str]
    scheduled_arrival: Optional[str]

    actual_departure: Optional[str]
    scheduled_departure: Optional[str]

    delay_minutes: Optional[int]

    platform: Optional[int]

    halt_time: Optional[str]

    status: str
    # passed
    # current
    # upcoming
    # destination


class LiveTrainStatus(BaseModel):
    overall_delay_minutes: int

    last_crossed_station: Optional[str]
    last_crossed_time: Optional[str]

    status_updated: str

    journey_date: str

    current_station: Optional[CurrentStation]

    stations: List[LiveStationStatus]

class TrainInfoToolResponse(BaseModel):
    success: bool
    train: TrainInfo


class LiveStatusToolResponse(BaseModel):
    success: bool
    status: LiveTrainStatus

# will use this in the future if required.
class LiveStatusSummary(BaseModel):
    train_number: str

    current_station: str

    overall_delay_minutes: int

    last_crossed_station: Optional[str]

    next_station: Optional[str]

    destination_station: Optional[str]

    expected_delay_at_destination: Optional[int]


@tool("get_train_info", args_schema=TrainNumberInput)
async def get_train_info(train_number: str) -> TrainInfoToolResponse:
    """
        Use this function to extract the information of the train using the train number given by the user
        the of this tool will be a properly formatted dict.
    """
    cache_key = f"train_info:{train_number}"
    cached_data = train_cache.get(cache_key)

    if cached_data is not None:
        return TrainInfoToolResponse(success=True, train=TrainInfo.model_validate(cached_data))
    
    extracted_data = await crawlpage(int(train_number))
    
    if not extracted_data:
        raise ValueError(f"Could not retrieve information for train number {train_number}")

    train_cache.set(cache_key, extracted_data, tier="low")
    return TrainInfoToolResponse(success=True, train=TrainInfo.model_validate(extracted_data))



@tool("check_live_status", args_schema=TrainNumberInput)
async def check_live_status(train_number: str) -> LiveStatusToolResponse:
    """Checks the real-time running status, delays, and last departed station"""
    cache_key = f"live_status:{train_number}"
    cached_data = train_cache.get(cache_key)
    
    if cached_data:
        return LiveStatusToolResponse(success=True, status=LiveTrainStatus.model_validate(cached_data))

    
    live_scraped_status = await live_train_status(int(train_number))
    if not live_scraped_status:
        raise ValueError(f"Could not retrieve live status for train number {train_number}")
 
    train_cache.set(cache_key, live_scraped_status, tier="high")
    return LiveStatusToolResponse(success=True, status=LiveTrainStatus.model_validate(live_scraped_status))


@tool
def web_search(query: str)->str:
    """
        Search the Web for the train number if the user hasn't given it and has given the train name.
    """
    print("Web search tool starting...")
    search_results = tavily.search(
        query=query,
        max_results=5
    )
    final_results = []
    
    for r in search_results['results']:
        final_results.append(
            f"Title: {r['title']}\nURL:{r['url']}\nSnippet:{r['content'][:300]}\n"
        )
    print("Web search tool task done! shutting down....")
    print("Final search results:", final_results)
    return "\n-----\n".join(final_results)

@tool
def get_current_time() -> str:
    """Use this tool to get the current time and date."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# @tool("search_flights", args_schema=FlightSearchInput)
# async def search_flights(origin: str, destination: str, travel_date: str) -> FlightSearchResponse:
#     """Search for available flights between the specified origin and destination on the given date."""
#     # Implementation for flight search would go here
#     pass


# Gather tools into a list for agent registration
all_train_tools = [get_train_info, check_live_status, web_search, get_current_time]
