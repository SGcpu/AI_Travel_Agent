from typing import Dict
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from app.cache.cache import train_cache
from app.crawlee.crawl import crawlpage
from pydantic import BaseModel, Field
from typing import List, Dict, Optional


from typing import Literal
from pydantic import BaseModel


Day = Literal[
    "Sun",
    "Mon",
    "Tue",
    "Wed",
    "Thu",
    "Fri",
    "Sat",
]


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

# class LiveStatusInput(BaseModel):
#     train_number: str = Field(description="The 5-digit train number.")
#     stn_code: str = Field(description="The station code to check the status or arrival estimation for.")


@tool("get_train_info", args_schema=TrainNumberInput)
async def get_train_info(train_number: str) -> TrainInfo:
    """
        Use this function to extract the information of the train using the train number given by the user
        the of this tool will be a properly formatted dict.
    """
    cache_key = f"train_info:{train_number}"
    cached_data = train_cache.get(cache_key)

    if cached_data is not None:
        return TrainInfo.model_validate(cached_data)
    
    extracted_data = await crawlpage(int(train_number))
    
    if not extracted_data:
        raise ValueError(f"Could not retrieve information for train number {train_number}")

    train_cache.set(cache_key, extracted_data, tier="mid")
    return TrainInfo.model_validate(extracted_data)



# @tool("check_live_status", args_schema=LiveStatusInput)
# async def check_live_status(train_number: str, stn_code: str) -> dict:
#     """Checks the real-time running status, delays, and last departed station using the live slug."""
#     cache_key = f"live_status:{train_number}"
#     cached_data = train_cache.get(cache_key)
    
#     if cached_data:
#         return {"source": "cache", "data": cached_data}

#     # Targeted scraping configuration for ixigo.com/trains/train-running-status
#     live_scraped_status = {
#         "train_number": train_number,
#         "current_station": "RTM",
#         "status": "Running late by 10 minutes",
#         "last_updated": "Just now",
#         "estimated_arrival_at_target": f"Expected at {stn_code} within 3 hours"
#     }
    
#     # Save to high-volatility tier cache (2 minutes TTL)
#     train_cache.set(cache_key, live_scraped_status, tier="high")
#     return {"source": "live_scraper", "data": live_scraped_status}

# Gather tools into a list for agent registration
all_train_tools = [get_train_info]

# # got this error after ur update: 
# {
#     "detail": "app.tools.tools.TrainInfo() argument after ** must be a mapping, not NoneType"
# } 
# whats the fix for this? answer: The error indicates that the data being passed to create an instance of TrainInfo is None, which means that the crawlpage function may not be returning the expected data. To fix this, you should ensure that the crawlpage function is correctly fetching and returning the train information in the expected format. You can add error handling to check if the extracted_data is None before trying to create an instance of TrainInfo. If it is None, you can raise an appropriate exception or return a default response indicating that the train information could not be retrieved. Here's an example of how you can implement this check:
# ```python
# extracted_data = await crawlpage(int(train_number))
# if extracted_data is None:
#     raise ValueError(f"Could not retrieve information for train number {train_number}")
# train_cache.set(cache_key, extracted_data, tier="low")
# return TrainInfo(**extracted_data)
# This way, you can handle cases where the crawlpage function fails to fetch the data and provide a clear error message.