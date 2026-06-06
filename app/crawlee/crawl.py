import asyncio
import os
import re

from dotenv import load_dotenv
from crawlee.crawlers import (
    PlaywrightCrawler,
    PlaywrightCrawlingContext,
)

load_dotenv()


async def extract_route_table(page):
    rows = await page.locator(
        ".schedule-table tbody tr"
    ).all()

    route = []

    for row in rows:
        cols = await row.locator("td").all_inner_texts()

        if len(cols) < 10:
            continue

        
        distance_text = cols[5].replace(" km", "").strip()

        try:
            distance_km = int(distance_text)
        except ValueError:
            distance_km = None

        
        try:
            platform = int(cols[6])
        except ValueError:
            platform = None

        route.append({
            "station_code": cols[0],
            "station_name": cols[1],
            "arrival": None if cols[2].lower() == "starts" else cols[2],
            "departure": None if cols[3].lower() == "ends" else cols[3],
            "stop_time": cols[4],
            "distance_km": distance_km,
            "platform": platform,
            "route_number": cols[7],
            "day": cols[8],
            "avg_delay": cols[9]
        })

    return route


async def parse_running_days(page):
    day_elements = await page.locator(
        ".runs-on .day"
    ).all()

    day_map = {
        0: "Sun",
        1: "Mon",
        2: "Tue",
        3: "Wed",
        4: "Thu",
        5: "Fri",
        6: "Sat",
    }

    running_days = []

    for index, day in enumerate(day_elements):
        classes = await day.get_attribute("class") or ""

        if "fade" in classes:
            continue

        running_days.append(day_map[index])

    return running_days


async def parse_train_page(page):
    train_name_text = await page.locator(
        ".train-info .name"
    ).inner_text()

    train_number_match = re.search(
        r"\b(\d{5})\b",
        train_name_text
    )

    train_number = (
        train_number_match.group(1)
        if train_number_match
        else None
    )

    train_name = re.sub(
        r"\s+\d{5}\s+Train",
        "",
        train_name_text
    ).strip()

    rating = float(
        await page.locator(".rating-cntr").inner_text()
    )

    source_code = await page.locator(
        ".left-wing .station-code"
    ).inner_text()

    source_name = await page.locator(
        ".left-wing .stn-name"
    ).inner_text()

    source_departure_time = await page.locator(
        ".left-wing .time"
    ).inner_text()

    destination_code = await page.locator(
        ".right-wing .station-code"
    ).inner_text()

    destination_name = await page.locator(
        ".right-wing .stn-name"
    ).inner_text()

    destination_arrival_time = await page.locator(
        ".right-wing .time"
    ).inner_text()

    duration = await page.locator(
        ".timeline-widget .label.tl"
    ).nth(1).inner_text()

    stops_text = await page.locator(
        ".timeline-widget .label.br"
    ).nth(1).inner_text()

    stops_match = re.search(r"\d+", stops_text)
    stops = int(stops_match.group()) if stops_match else 0

    running_days = await parse_running_days(page)

    pantry = (
        await page.locator(".pantry").count()
    ) > 0

    superfast = (
        await page.locator(".superfast").count()
    ) > 0

    overnight = (
        await page.locator(".overnight").count()
    ) > 0

    catering = (
        await page.locator(".catering").count()
    ) > 0

    routes = await extract_route_table(page)

    return {
        "train_number": train_number,
        "train_name": train_name,
        "rating": rating,

        "source": {
            "code": source_code,
            "name": source_name,
            "departure_time": source_departure_time
        },

        "destination": {
            "code": destination_code,
            "name": destination_name,
            "arrival_time": destination_arrival_time
        },

        "duration": duration,
        "stops": stops,

        "running_days": running_days,

        "features": {
            "pantry": pantry,
            "superfast": superfast,
            "overnight": overnight,
            "catering": catering
        },

        "route": routes,

        "route_lookup": {
            stop["station_code"]: index
            for index, stop in enumerate(routes)
        }
    }


async def crawlpage(train_number: int):
    crawler = PlaywrightCrawler(
        max_requests_per_crawl=10,
        headless=True,
        browser_type="chromium"
    )

    @crawler.router.default_handler
    async def request_handler(
        context: PlaywrightCrawlingContext,
    ) -> None:

        context.log.info(
            f"Processing {context.request.url}"
        )

        result = await parse_train_page(
            context.page
        )

        await context.push_data(result)

    await crawler.run([
        f"{os.getenv('ScrapeURL')}{train_number}"
    ])

    data = await crawler.get_data()
    if not data.items:
        return None
    return data.items[0]
