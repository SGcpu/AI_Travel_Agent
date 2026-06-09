import asyncio
import os
import re

from dotenv import load_dotenv
from crawlee.crawlers import (
    PlaywrightCrawler,
    PlaywrightCrawlingContext,
)

load_dotenv()

import re

def extract_number(text: str) -> int | None:
    """
    23min -> 23
    455 km -> 455
    Platform 14 -> 14
    """

    if not text:
        return None

    match = re.search(r"\d+", text)

    return int(match.group()) if match else None

async def extract_live_status(page):
    result = {}

    # --------------------
    # OVERALL DELAY
    # --------------------

    try:
        overall_delay_text = await page.locator(".overall-delay").inner_text(timeout=3000)
        overall_delay_match = re.search(r"Overall delay:\s*(\d+)min", overall_delay_text)
        result["overall_delay_minutes"] = int(overall_delay_match.group(1)) if overall_delay_match else 0
    except Exception:
        result["overall_delay_minutes"] = 0

    # --------------------
    # LAST CROSSED STATION
    # --------------------

    try:
        crossed_text = await page.locator(".overall-delay .sec-text").inner_text(timeout=3000)
        crossed_match = re.search(r"Crossed\s+(.*?)\s+at\s+(\d+:\d+)", crossed_text)
        result["last_crossed_station"] = crossed_match.group(1) if crossed_match else None
        result["last_crossed_time"] = crossed_match.group(2) if crossed_match else None
    except Exception:
        result["last_crossed_station"] = None
        result["last_crossed_time"] = None

    # --------------------
    # LAST UPDATE
    # --------------------

    try:
        result["status_updated"] = await page.locator(".sync-text").inner_text(timeout=3000)
    except Exception:
        result["status_updated"] = "Unknown"

    # --------------------
    # JOURNEY DATE
    # --------------------

    try:
        result["journey_date"] = await page.locator(".date-item.selected .date-str").inner_text(timeout=3000)
    except Exception:
        result["journey_date"] = "Unknown"

    # --------------------
    # STATION ROWS
    # --------------------

    rows = await page.locator(
        ".running-status-rows tr"
    ).all()

    stations = []

    current_station = None

    for row in rows:

        classes = (
            await row.get_attribute("class")
        ) or ""

        station_name = await row.locator(
            ".station .stn-name"
        ).inner_text()

        distance_text = await row.locator(
            ".station .sub-text"
        ).inner_text()

        distance_match = re.search(
            r"(\d+)",
            distance_text
        )

        distance_km = (
            int(distance_match.group(1))
            if distance_match
            else None
        )

        # --------------------
        # ARRIVAL
        # --------------------

        arrival_cell = row.locator(
            "td.timing"
        ).nth(0)

        arrival_lines = await arrival_cell.locator(
            "span.list-time"
        ).all_inner_texts()

        scheduled_arrival = None
        actual_arrival = None

        if len(arrival_lines) >= 2:
            actual_arrival = arrival_lines[0]
            scheduled_arrival = arrival_lines[1]

        # --------------------
        # DEPARTURE
        # --------------------

        departure_cell = row.locator(
            "td.timing"
        ).nth(1)

        departure_lines = await departure_cell.locator(
            "span.list-time"
        ).all_inner_texts()

        scheduled_departure = None
        actual_departure = None

        if len(departure_lines) >= 2:
            actual_departure = departure_lines[0]
            scheduled_departure = departure_lines[1]

        # --------------------
        # DELAY
        # --------------------

        delay_text = await row.locator(
            ".delay"
        ).inner_text()

        delay_minutes = extract_number(delay_text)

        # --------------------
        # PLATFORM + HALT
        # --------------------

        platform_cell = row.locator(
            ".platform"
        )

        platform_lines = await platform_cell.locator(
            "div"
        ).all_inner_texts()

        platform = None
        halt_time = None

        if len(platform_lines) >= 1:
            try:
                platform = int(platform_lines[0])
            except:
                platform = platform_lines[0]

        if len(platform_lines) >= 2:
            halt_time = platform_lines[1]

        # --------------------
        # STATUS
        # --------------------

        if "current" in classes:
            status = "current"

            current_station = {
                "name": station_name,
                "delay_minutes": delay_minutes,
                "state": (
                    "departed"
                    if "departed" in classes
                    else "arrived"
                )
            }

        elif "stn-passed" in classes:
            status = "passed"

        elif "last-stn" in classes:
            status = "destination"

        else:
            status = "upcoming"

        stations.append({
            "station_name": station_name,
            "distance_km": distance_km,

            "actual_arrival": actual_arrival,
            "scheduled_arrival": scheduled_arrival,

            "actual_departure": actual_departure,
            "scheduled_departure": scheduled_departure,

            "delay_minutes": delay_minutes,

            "platform": platform,
            "halt_time": halt_time,

            "status": status
        })

    result["current_station"] = current_station
    result["stations"] = stations

    return result


async def live_train_status(train_number: str):
    crawler = PlaywrightCrawler()
    scraped_result = None
    
    @crawler.router.default_handler
    async def handle_page(context: PlaywrightCrawlingContext):
        nonlocal scraped_result
        context.log.info(
            f"Processing {context.request.url}"
        )

        scraped_result = await extract_live_status(
            context.page
        )

    await crawler.run([
        f"{os.getenv('SCRAPE_INFO_URL')}{train_number}/running-status"
    ])

    return scraped_result

if __name__ == "__main__":
    train_number = "11301"
    status = asyncio.run(
        live_train_status(train_number)
    )
    print(status)

