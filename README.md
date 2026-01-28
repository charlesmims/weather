# Weather Display Application

A terminal-based weather display application that shows current conditions and forecasts with color-coded temperature comfort indicators.

![Weather Display](https://api.weather.gov/icons/land/day/few?size=large)

## Features

- **Current temperature, daily high, and low** displayed in both Celsius and Fahrenheit
- **Color-coded boxes** based on temperature comfort levels:
  - Deep blue: Freezing (< 0°C)
  - Blue: Very Cold (0-5°C)
  - Light blue: Cold (5-10°C)
  - Cyan: Cool (10-15°C)
  - Green: Comfortable (15-21°C)
  - Yellow: Warm (21-27°C)
  - Orange: Hot (27-32°C)
  - Red: Very Hot (> 32°C)
- **ASCII art weather icons** with colors (sunny, cloudy, rain, snow, storm, fog, wind)
- **Inline image support** for terminals that support the Kitty graphics protocol (Ghostty, Kitty)
- **Auto-refresh** with configurable interval
- **Live clock** that updates every second
- **Weather Underground link** for detailed forecasts

## Requirements

- Python 3.9+
- No additional packages required (uses only standard library)
- US locations only (uses National Weather Service API)

## Installation

```bash
git clone <repository-url>
cd weather
```

## Usage

### Basic Usage

```bash
# Using ZIP code only
python3 weather_app.py --zip 78676

# Using street address and ZIP code for more precise location
python3 weather_app.py --zip 78676 --street "100 Main St"
```

### With Inline Images

For terminals that support the Kitty graphics protocol (Ghostty, Kitty, etc.):

```bash
python3 weather_app.py --zip 78676 --images
```

### Auto-Refresh

```bash
# Refresh every 15 minutes (default)
python3 weather_app.py --zip 78676 --refresh

# Refresh every 5 minutes
python3 weather_app.py --zip 78676 --refresh 5

# With images, refresh every 30 minutes
python3 weather_app.py --zip 78676 --images --refresh 30
```

Press `Ctrl+C` to exit when running with auto-refresh.

### Command Line Options

| Option | Description |
|--------|-------------|
| `--zip ZIP` | ZIP code (required) |
| `--street STREET` | Street address (optional, for more precise location) |
| `--images` | Use inline images (requires Kitty/Ghostty terminal) |
| `--refresh [MINUTES]` | Auto-refresh interval in minutes (default: 15) |

## APIs Used

This application uses free, open government APIs that require no API keys:

- **[Census Geocoder API](https://geocoding.geo.census.gov/geocoder/)** - Converts street addresses to coordinates
- **[Zippopotam.us](http://api.zippopotam.us/)** - Converts ZIP codes to coordinates
- **[National Weather Service API](https://www.weather.gov/documentation/services-web-api)** - Provides weather forecasts and current conditions

## Display Layout

```
      City, ST
 ══════════════════════════
 ──────────────────────────
 │         ▲ HIGH         │
 │                        │
 │      12°C / 54°F       │
 ──────────────────────────

 ──────────────────────────
 │       ● CURRENT        │
 │         \   /          │
 │          .-.           │
 │       ‒ (   ) ‒        │
 │          `-'           │
 │         /   \          │
 │      14°C / 57°F       │
 ──────────────────────────

 ──────────────────────────
 │         ▼ LOW          │
 │                        │
 │      -1°C / 31°F       │
 ──────────────────────────

https://www.wunderground.com/weather/us/st/city/zip
Updated: 14:20:06
Wednesday, January 28, 2026  14:20:06
```

## License

MIT License
