"""Function tools the agent can call."""
import asyncio
import logging
import os
import smtplib
from email.message import EmailMessage

import requests
from livekit.agents import RunContext, function_tool

log = logging.getLogger("jarvis.tools")

_WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain", 71: "light snow", 73: "snow",
    75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "violent rain showers",
    95: "a thunderstorm", 96: "a thunderstorm with hail", 99: "a thunderstorm with hail",
}


def _weather_sync(city: str) -> str:
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1}, timeout=10,
    ).json()
    if not geo.get("results"):
        return f"I couldn't find a place called {city}."
    place = geo["results"][0]
    wx = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        }, timeout=10,
    ).json()["current"]
    desc = _WEATHER_CODES.get(wx["weather_code"], "unsettled")
    return (
        f"In {place['name']}, {place.get('country', '')}: {desc}, "
        f"{wx['temperature_2m']} degrees Celsius (feels like {wx['apparent_temperature']}), "
        f"wind {wx['wind_speed_10m']} km/h."
    )


@function_tool()
async def get_weather(context: RunContext, city: str) -> str:
    """Get the current weather for a city.

    Args:
        city: The city name, e.g. "Chennai".
    """
    try:
        return await asyncio.to_thread(_weather_sync, city)
    except Exception as e:  # noqa: BLE001
        log.exception("weather failed")
        return f"Weather lookup failed: {e}"


def _search_sync(query: str) -> str:
    try:
        from ddgs import DDGS
    except ImportError:  # older package name
        from duckduckgo_search import DDGS
    results = list(DDGS().text(query, max_results=5))
    if not results:
        return "No results found."
    return "\n".join(f"- {r['title']}: {r['body']}" for r in results)


@function_tool()
async def search_web(context: RunContext, query: str) -> str:
    """Search the web for current information.

    Args:
        query: What to search for.
    """
    try:
        return await asyncio.to_thread(_search_sync, query)
    except Exception as e:  # noqa: BLE001
        log.exception("search failed")
        return f"Web search failed: {e}"


def _email_sync(to: str, subject: str, message: str) -> str:
    user = os.getenv("GMAIL_USER")
    password = os.getenv("GMAIL_APP_PASSWORD")
    if not user or not password:
        return "Email is not configured. Set GMAIL_USER and GMAIL_APP_PASSWORD."
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, to, subject
    msg.set_content(message)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)
    return f"Email sent to {to}."


@function_tool()
async def send_email(context: RunContext, to: str, subject: str, message: str) -> str:
    """Send an email through the configured Gmail account. Use only with a test address.

    Args:
        to: Recipient email address.
        subject: Short subject line.
        message: Body of the email.
    """
    try:
        return await asyncio.to_thread(_email_sync, to, subject, message)
    except Exception as e:  # noqa: BLE001
        log.exception("email failed")
        return f"Sending email failed: {e}"
