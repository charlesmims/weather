#!/usr/bin/env python3
"""
Weather Display Application
Shows current temperature and forecast in a 6-box grid layout.
Uses free government APIs: Census Geocoder and National Weather Service.
"""

import argparse
import urllib.request
import urllib.parse
import json
import sys


def geocode_zip(zip_code: str) -> tuple[float, float]:
    """Convert ZIP code to lat/lon using Zippopotam.us API."""
    url = f"http://api.zippopotam.us/us/{zip_code}"

    with urllib.request.urlopen(url, timeout=10) as response:
        data = json.loads(response.read().decode())

    places = data.get("places", [])
    if not places:
        raise ValueError(f"Could not find ZIP code: {zip_code}")

    lat = float(places[0]["latitude"])
    lon = float(places[0]["longitude"])
    return lat, lon


def geocode_address(street: str, zip_code: str) -> tuple[float, float]:
    """Convert street address and ZIP to lat/lon using Census Geocoder API."""
    base_url = "https://geocoding.geo.census.gov/geocoder/locations/address"
    params = {
        "street": street,
        "zip": zip_code,
        "benchmark": "Public_AR_Current",
        "format": "json"
    }
    url = f"{base_url}?{urllib.parse.urlencode(params)}"

    with urllib.request.urlopen(url, timeout=10) as response:
        data = json.loads(response.read().decode())

    matches = data.get("result", {}).get("addressMatches", [])
    if not matches:
        raise ValueError(f"Could not geocode address: {street}, {zip_code}")

    coords = matches[0]["coordinates"]
    return coords["y"], coords["x"]  # lat, lon


def get_nws_gridpoint(lat: float, lon: float) -> dict:
    """Get NWS grid point info for coordinates."""
    url = f"https://api.weather.gov/points/{lat},{lon}"
    req = urllib.request.Request(url, headers={"User-Agent": "WeatherApp/1.0"})

    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode())

    return data["properties"]


def get_forecast(forecast_url: str) -> dict:
    """Get forecast data from NWS."""
    req = urllib.request.Request(forecast_url, headers={"User-Agent": "WeatherApp/1.0"})

    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode())

    return data["properties"]["periods"]


def get_current_conditions(observation_stations_url: str) -> dict:
    """Get current conditions from nearest observation station."""
    req = urllib.request.Request(observation_stations_url, headers={"User-Agent": "WeatherApp/1.0"})

    with urllib.request.urlopen(req, timeout=10) as response:
        stations = json.loads(response.read().decode())

    if not stations.get("features"):
        raise ValueError("No observation stations found")

    station_id = stations["features"][0]["properties"]["stationIdentifier"]
    obs_url = f"https://api.weather.gov/stations/{station_id}/observations/latest"
    req = urllib.request.Request(obs_url, headers={"User-Agent": "WeatherApp/1.0"})

    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode())

    return data["properties"]


def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert Celsius to Fahrenheit."""
    return (celsius * 9/5) + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    """Convert Fahrenheit to Celsius."""
    return (fahrenheit - 32) * 5/9


def get_weather_icon(short_forecast: str) -> str:
    """Return an emoji icon based on weather description."""
    desc = short_forecast.lower()

    if "thunder" in desc or "storm" in desc:
        return "\u26c8"  # Thunder cloud
    elif "rain" in desc or "shower" in desc or "drizzle" in desc:
        return "\U0001f327"  # Rain cloud
    elif "snow" in desc or "flurr" in desc:
        return "\U0001f328"  # Snow cloud
    elif "cloud" in desc or "overcast" in desc:
        if "partly" in desc or "mostly sunny" in desc:
            return "\u26c5"  # Sun behind cloud
        return "\u2601"  # Cloud
    elif "wind" in desc:
        return "\U0001f32c"  # Wind face
    elif "fog" in desc or "mist" in desc or "haze" in desc:
        return "\U0001f32b"  # Fog
    elif "sunny" in desc or "clear" in desc:
        return "\u2600"  # Sun
    else:
        return "\U0001f321"  # Thermometer


def fetch_weather_data(zip_code: str, street: str = None) -> dict:
    """Fetch all weather data for given address."""
    if street:
        print(f"Geocoding address: {street}, {zip_code}...")
        lat, lon = geocode_address(street, zip_code)
    else:
        print(f"Geocoding ZIP code: {zip_code}...")
        lat, lon = geocode_zip(zip_code)
    print(f"Location: {lat}, {lon}")

    print("Fetching NWS grid point...")
    gridpoint = get_nws_gridpoint(lat, lon)

    print("Fetching forecast...")
    forecast_periods = get_forecast(gridpoint["forecast"])

    print("Fetching current conditions...")
    current = get_current_conditions(gridpoint["observationStations"])

    # Extract current temperature (in Celsius from NWS)
    current_temp_c = current.get("temperature", {}).get("value")
    if current_temp_c is None:
        # Fallback to forecast if no current reading
        current_temp_c = fahrenheit_to_celsius(forecast_periods[0]["temperature"])

    # Get short forecast description for icon
    short_forecast = current.get("textDescription") or forecast_periods[0].get("shortForecast", "")

    # Find today's high and low from forecast
    # NWS forecast alternates between day/night periods
    high_f = None
    low_f = None

    for period in forecast_periods[:4]:  # Check first 4 periods
        temp = period["temperature"]
        if period["isDaytime"]:
            if high_f is None:
                high_f = temp
        else:
            if low_f is None:
                low_f = temp

    # Fallback if we didn't find both
    if high_f is None:
        high_f = forecast_periods[0]["temperature"]
    if low_f is None:
        low_f = forecast_periods[1]["temperature"] if len(forecast_periods) > 1 else high_f - 10

    high_c = fahrenheit_to_celsius(high_f)
    low_c = fahrenheit_to_celsius(low_f)
    current_f = celsius_to_fahrenheit(current_temp_c)

    return {
        "high_c": high_c,
        "high_f": high_f,
        "current_c": current_temp_c,
        "current_f": current_f,
        "low_c": low_c,
        "low_f": low_f,
        "icon": get_weather_icon(short_forecast),
        "description": short_forecast,
        "location": gridpoint.get("relativeLocation", {}).get("properties", {}).get("city", "")
    }


def create_box(label: str, temp: float, unit: str, icon: str = None) -> list[str]:
    """Create a single box with temperature display."""
    width = 20
    lines = []

    # Top border
    lines.append("+" + "-" * width + "+")

    # Label line
    label_text = label.center(width)
    lines.append("|" + label_text + "|")

    # Icon line (only for current)
    if icon:
        icon_text = icon.center(width)
        lines.append("|" + icon_text + "|")
    else:
        lines.append("|" + " " * width + "|")

    # Temperature line
    temp_text = f"{temp:.1f}{unit}".center(width)
    lines.append("|" + temp_text + "|")

    # Bottom border
    lines.append("+" + "-" * width + "+")

    return lines


def display_weather(data: dict):
    """Display weather in a 6-box terminal grid."""
    print("\n")

    # Header
    location = data.get("location", "Weather")
    description = data.get("description", "")
    header = f" {location} - {description} "
    print(header.center(45))
    print("=" * 45)
    print()

    # Column headers
    print("       CELSIUS             FAHRENHEIT")
    print()

    # Create all boxes
    high_c_box = create_box("HIGH", data["high_c"], "\u00b0C")
    high_f_box = create_box("HIGH", data["high_f"], "\u00b0F")

    curr_c_box = create_box("CURRENT", data["current_c"], "\u00b0C", data["icon"])
    curr_f_box = create_box("CURRENT", data["current_f"], "\u00b0F", data["icon"])

    low_c_box = create_box("LOW", data["low_c"], "\u00b0C")
    low_f_box = create_box("LOW", data["low_f"], "\u00b0F")

    # Print boxes side by side
    for row in [(high_c_box, high_f_box), (curr_c_box, curr_f_box), (low_c_box, low_f_box)]:
        for i in range(len(row[0])):
            print(f" {row[0][i]}  {row[1][i]}")
        print()


def main():
    parser = argparse.ArgumentParser(description="Weather Display Application")
    parser.add_argument("--street", help="Street address (optional)")
    parser.add_argument("--zip", required=True, help="ZIP code")
    args = parser.parse_args()

    try:
        weather_data = fetch_weather_data(args.zip, args.street)
        display_weather(weather_data)

    except urllib.error.URLError as e:
        print(f"Network error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
