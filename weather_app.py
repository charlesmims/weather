#!/usr/bin/env python3
"""
Weather Display Application
Shows current temperature and forecast in a 6-box grid layout.
Uses free government APIs: Census Geocoder and National Weather Service.
Supports inline images via Kitty graphics protocol (Ghostty, Kitty, etc.)
"""

import argparse
import urllib.request
import urllib.parse
import json
import sys
import base64
import re
import time
from datetime import datetime, timedelta


# ANSI color codes
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CLEAR_EOL = "\033[K"  # Clear to end of line

    # Temperature comfort colors (background)
    BG_FREEZING = "\033[48;5;21m"    # Deep blue - below 0°C
    BG_VERY_COLD = "\033[48;5;27m"   # Blue - 0-5°C
    BG_COLD = "\033[48;5;39m"        # Light blue - 5-10°C
    BG_COOL = "\033[48;5;43m"        # Cyan - 10-15°C
    BG_COMFORTABLE = "\033[48;5;46m" # Green - 15-21°C
    BG_WARM = "\033[48;5;226m"       # Yellow - 21-27°C
    BG_HOT = "\033[48;5;208m"        # Orange - 27-32°C
    BG_VERY_HOT = "\033[48;5;196m"   # Red - above 32°C

    # Foreground colors
    FG_WHITE = "\033[97m"
    FG_BLACK = "\033[30m"
    FG_YELLOW = "\033[93m"
    FG_CYAN = "\033[96m"
    FG_BLUE = "\033[94m"
    FG_GRAY = "\033[90m"

    # Weather icon colors (bright/bold variants)
    SUN = "\033[38;5;220m"           # Bright yellow
    SUN_RAYS = "\033[38;5;214m"      # Orange-yellow
    MOON = "\033[38;5;230m"          # Pale yellow
    STAR = "\033[38;5;229m"          # Light yellow
    CLOUD = "\033[38;5;255m"         # Bright white
    CLOUD_DARK = "\033[38;5;250m"    # Light gray
    RAIN = "\033[38;5;39m"           # Bright blue
    SNOW = "\033[38;5;231m"          # Pure white
    LIGHTNING = "\033[38;5;226m"     # Bright yellow
    FOG = "\033[38;5;249m"           # Gray
    WIND = "\033[38;5;159m"          # Pale cyan


def get_colored_weather_icon(icon_key: str, bg_color: str) -> list[str]:
    """Return colored ASCII art weather icon lines with background color preserved."""
    C = Colors
    # Use a reset that restores the background
    R = f"{C.RESET}{bg_color}"

    icons = {
        "sunny": [
            f"   {C.SUN_RAYS}\\   /{R}    ",
            f"    {C.SUN}.-.{R}     ",
            f" {C.SUN_RAYS}‒{R} {C.SUN}(   ){R} {C.SUN_RAYS}‒{R}  ",
            f"    {C.SUN}`-᾿{R}     ",
            f"   {C.SUN_RAYS}/   \\{R}    ",
        ],
        "clear_night": [
            f"     {C.STAR}*{R}       ",
            f"   {C.MOON}.--.{R}      ",
            f"  {C.MOON}(    ){R}     ",
            f"   {C.MOON}`--᾿{R} {C.STAR}*{R}   ",
            f" {C.STAR}*{R}           ",
        ],
        "cloudy": [
            f"             ",
            f"   {C.CLOUD}.--. {R}    ",
            f" {C.CLOUD}.-(    ).{R}  ",
            f"{C.CLOUD_DARK}(___.__)__){R}  ",
            f"             ",
        ],
        "partly_cloudy": [
            f"  {C.SUN_RAYS}\\  /{R}      ",
            f" {C.SUN_RAYS}_{R} {C.SUN}/\"\"{R}{C.CLOUD}.-.{R}   ",
            f"  {C.SUN_RAYS}\\_{R}{C.CLOUD}(   ).{R}  ",
            f"  {C.SUN_RAYS}/{R}{C.CLOUD_DARK}(___(__){R}  ",
            f"             ",
        ],
        "rain": [
            f"   {C.CLOUD}.-.{R}      ",
            f"  {C.CLOUD}(   ).{R}    ",
            f" {C.CLOUD_DARK}(___(__)  {R} ",
            f"  {C.RAIN}‚ʻ‚ʻ‚ʻ‚ʻ{R}   ",
            f"  {C.RAIN}‚ʻ‚ʻ‚ʻ‚ʻ{R}   ",
        ],
        "heavy_rain": [
            f"   {C.CLOUD_DARK}.-.{R}      ",
            f"  {C.CLOUD_DARK}(   ).{R}    ",
            f" {C.CLOUD_DARK}(___(__)  {R} ",
            f" {C.RAIN}‚ʻ‚ʻ‚ʻ‚ʻ‚ʻ{R}  ",
            f" {C.RAIN}‚ʻ‚ʻ‚ʻ‚ʻ‚ʻ{R}  ",
        ],
        "storm": [
            f"   {C.CLOUD_DARK}.-.{R}      ",
            f"  {C.CLOUD_DARK}(   ).{R}    ",
            f" {C.CLOUD_DARK}(___(__)  {R} ",
            f"  {C.LIGHTNING}⚡{R}{C.RAIN}‚ʻ{R}{C.LIGHTNING}⚡{R}{C.RAIN}‚ʻ{R}    ",
            f"  {C.RAIN}‚ʻ‚ʻ‚ʻ{R}     ",
        ],
        "snow": [
            f"   {C.CLOUD}.-.{R}      ",
            f"  {C.CLOUD}(   ).{R}    ",
            f" {C.CLOUD_DARK}(___(__)  {R} ",
            f"  {C.SNOW}* * * *{R}   ",
            f" {C.SNOW}* * * *{R}    ",
        ],
        "fog": [
            f"             ",
            f" {C.FOG}_ - _ - _ -{R} ",
            f"  {C.FOG}_ - _ - _{R}  ",
            f" {C.FOG}_ - _ - _ -{R} ",
            f"             ",
        ],
        "wind": [
            f"             ",
            f"  {C.WIND}~~~>{R}      ",
            f"    {C.WIND}~~~>{R}    ",
            f"  {C.WIND}~~~>{R}      ",
            f"             ",
        ],
        "unknown": [
            f"             ",
            f"     {C.FG_WHITE}?{R}       ",
            f"    {C.FG_WHITE}(?){R}      ",
            f"     {C.FG_WHITE}?{R}       ",
            f"             ",
        ],
    }

    return icons.get(icon_key, icons["unknown"])


def get_temp_color(temp_c: float) -> tuple[str, str]:
    """Return background color and appropriate foreground color for temperature."""
    if temp_c < 0:
        return Colors.BG_FREEZING, Colors.FG_WHITE
    elif temp_c < 5:
        return Colors.BG_VERY_COLD, Colors.FG_WHITE
    elif temp_c < 10:
        return Colors.BG_COLD, Colors.FG_WHITE
    elif temp_c < 15:
        return Colors.BG_COOL, Colors.FG_BLACK
    elif temp_c < 21:
        return Colors.BG_COMFORTABLE, Colors.FG_BLACK
    elif temp_c < 27:
        return Colors.BG_WARM, Colors.FG_BLACK
    elif temp_c < 32:
        return Colors.BG_HOT, Colors.FG_BLACK
    else:
        return Colors.BG_VERY_HOT, Colors.FG_WHITE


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


def get_forecast(forecast_url: str) -> list:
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


def get_weather_icon_key(short_forecast: str, is_day: bool = True) -> str:
    """Return the icon key based on weather description."""
    desc = short_forecast.lower()

    if "thunder" in desc or "storm" in desc:
        return "storm"
    elif "heavy rain" in desc or "showers" in desc:
        return "heavy_rain"
    elif "rain" in desc or "drizzle" in desc:
        return "rain"
    elif "snow" in desc or "flurr" in desc:
        return "snow"
    elif "fog" in desc or "mist" in desc or "haze" in desc:
        return "fog"
    elif "wind" in desc:
        return "wind"
    elif "cloud" in desc or "overcast" in desc:
        if "partly" in desc or "mostly sunny" in desc or "mostly clear" in desc:
            return "partly_cloudy"
        return "cloudy"
    elif "sunny" in desc or "clear" in desc:
        return "sunny" if is_day else "clear_night"
    else:
        return "unknown"


def _format_location(props: dict) -> str:
    """Format location as 'City, ST' from NWS relativeLocation properties."""
    city = props.get("city", "")
    state = props.get("state", "")
    if city and state:
        return f"{city}, {state}"
    return city or "Unknown"


def fetch_image(url: str) -> bytes:
    """Fetch an image from URL and return raw bytes."""
    req = urllib.request.Request(url, headers={"User-Agent": "WeatherApp/1.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.read()


def display_kitty_image(image_data: bytes, rows: int = 5, cols: int = 10) -> str:
    """
    Return escape sequence to display image using Kitty graphics protocol.
    rows/cols specify the cell size for the image.
    """
    b64_data = base64.b64encode(image_data).decode('ascii')

    # Kitty graphics protocol:
    # a=T - transmit and display
    # f=100 - PNG format
    # r=rows, c=cols - size in cells
    # We send in chunks if data is large
    chunks = []
    chunk_size = 4096

    for i in range(0, len(b64_data), chunk_size):
        chunk = b64_data[i:i + chunk_size]
        is_last = (i + chunk_size >= len(b64_data))

        if i == 0:
            # First chunk with full params
            m = 0 if is_last else 1
            chunks.append(f"\033_Ga=T,f=100,r={rows},c={cols},m={m};{chunk}\033\\")
        else:
            # Continuation chunks
            m = 0 if is_last else 1
            chunks.append(f"\033_Gm={m};{chunk}\033\\")

    return "".join(chunks)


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
    is_day = forecast_periods[0].get("isDaytime", True)

    # Get the icon URL from forecast (NWS provides these)
    icon_url = forecast_periods[0].get("icon", "")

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
        "icon_key": get_weather_icon_key(short_forecast, is_day),
        "icon_url": icon_url,
        "description": short_forecast,
        "location": _format_location(gridpoint.get("relativeLocation", {}).get("properties", {}))
    }


def pad_colored_string(s: str, width: int) -> str:
    """Center a string that may contain ANSI codes to a given visible width."""
    visible_len = len(re.sub(r'\033\[[0-9;]*m', '', s))
    total_padding = width - visible_len
    left_pad = total_padding // 2
    right_pad = total_padding - left_pad
    return " " * left_pad + s + " " * right_pad


def create_box(label: str, temp_c: float, temp_display: float, unit: str,
               icon_key: str = None) -> list[str]:
    """Create a single box with temperature display and color coding (ASCII mode)."""
    width = 22
    bg_color, fg_color = get_temp_color(temp_c)
    # End each line with reset + clear-to-EOL to prevent background bleed
    EOL = f"{Colors.RESET}{Colors.CLEAR_EOL}"

    lines = []

    # Top border
    lines.append(f"{bg_color}{fg_color}{'─' * (width + 2)}{EOL}")

    # Label line
    label_text = f" {label} ".center(width)
    lines.append(f"{bg_color}{fg_color}│{Colors.BOLD}{label_text}{Colors.RESET}{bg_color}{fg_color}│{EOL}")

    # Icon lines (only for current)
    if icon_key:
        icon_lines = get_colored_weather_icon(icon_key, bg_color)
        for icon_line in icon_lines:
            padded = pad_colored_string(icon_line, width)
            lines.append(f"{bg_color}{fg_color}│{bg_color}{padded}{fg_color}│{EOL}")
    else:
        # Empty space for non-current boxes
        lines.append(f"{bg_color}{fg_color}│{' ' * width}│{EOL}")

    # Temperature line
    temp_text = f"{round(temp_display)}{unit}".center(width)
    lines.append(f"{bg_color}{fg_color}│{Colors.BOLD}{temp_text}{Colors.RESET}{bg_color}{fg_color}│{EOL}")

    # Bottom border
    lines.append(f"{bg_color}{fg_color}{'─' * (width + 2)}{EOL}")

    return lines


def display_weather_image(image_data: bytes):
    """Display weather image centered on its own lines."""
    img_display = display_kitty_image(image_data, rows=6, cols=12)
    # Print image centered over the boxes
    print(f"                   {img_display}")
    # Minimal blank lines to account for image height
    print()


def display_weather(data: dict, use_images: bool = False):
    """Display weather in a 6-box terminal grid."""
    print("\n")

    # Header - center over the boxes
    location = data.get("location", "Weather")
    header = f"{Colors.BOLD}{location}{Colors.RESET}"

    print(f"  {header}")
    print(" " + "═" * 50)

    # Fetch and display image if using image mode (shown separately at top)
    image_data = None
    if use_images and data.get("icon_url"):
        try:
            # NWS icons are PNG, get larger size
            icon_url = data["icon_url"].replace("medium", "large")
            image_data = fetch_image(icon_url)
            display_weather_image(image_data)
        except Exception as e:
            print(f"Could not fetch icon: {e}, falling back to ASCII")


    # Create all boxes - use ASCII icons for current if no image mode
    icon_key = data["icon_key"]

    high_c_box = create_box("▲ HIGH", data["high_c"], data["high_c"], "°C")
    high_f_box = create_box("▲ HIGH", data["high_c"], data["high_f"], "°F")

    # In image mode, current boxes don't need the ASCII icon since image is shown above
    if use_images and image_data:
        curr_c_box = create_box("● CURRENT", data["current_c"], data["current_c"], "°C")
        curr_f_box = create_box("● CURRENT", data["current_c"], data["current_f"], "°F")
    else:
        curr_c_box = create_box("● CURRENT", data["current_c"], data["current_c"], "°C", icon_key)
        curr_f_box = create_box("● CURRENT", data["current_c"], data["current_f"], "°F", icon_key)

    low_c_box = create_box("▼ LOW", data["low_c"], data["low_c"], "°C")
    low_f_box = create_box("▼ LOW", data["low_c"], data["low_f"], "°F")

    # Print boxes side by side
    for row in [(high_c_box, high_f_box), (curr_c_box, curr_f_box), (low_c_box, low_f_box)]:
        max_lines = max(len(row[0]), len(row[1]))
        for i in range(max_lines):
            left = row[0][i] if i < len(row[0]) else " " * 24
            right = row[1][i] if i < len(row[1]) else " " * 24
            print(f" {left}  {right}")
        print()


def clear_screen():
    """Clear the terminal screen."""
    print("\033[2J\033[H", end="")


def main():
    parser = argparse.ArgumentParser(description="Weather Display Application")
    parser.add_argument("--street", help="Street address (optional)")
    parser.add_argument("--zip", required=True, help="ZIP code")
    parser.add_argument("--images", action="store_true",
                        help="Use inline images (requires Kitty/Ghostty terminal)")
    parser.add_argument("--refresh", type=int, nargs="?", const=15, default=None,
                        metavar="MINUTES",
                        help="Auto-refresh interval in minutes (default: 15)")
    args = parser.parse_args()

    try:
        next_weather_refresh = datetime.min
        last_updated = None

        while True:
            now = datetime.now()

            # Refresh weather data if needed
            if now >= next_weather_refresh:
                clear_screen()
                weather_data = fetch_weather_data(args.zip, args.street)
                display_weather(weather_data, use_images=args.images)
                last_updated = datetime.now()

                # Print the "Updated" line (stays fixed)
                print(f"\n{Colors.FG_GRAY}Updated: {last_updated.strftime('%H:%M:%S')}{Colors.RESET}")

                if args.refresh is not None:
                    next_weather_refresh = now + timedelta(minutes=args.refresh)
                else:
                    next_weather_refresh = datetime.max  # Never refresh again

            # Update time display (move cursor to time line and overwrite)
            # \033[2K clears the current line, \r moves to start of line
            now = datetime.now()
            time_str = now.strftime('%A, %B %d, %Y  %H:%M:%S')
            print(f"\033[2K\r{Colors.FG_GRAY}{time_str}{Colors.RESET}", end="", flush=True)

            if args.refresh is None:
                print()  # Final newline
                break

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n")
        sys.exit(0)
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
