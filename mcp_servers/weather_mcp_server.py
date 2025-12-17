from fastmcp import FastMCP
import os
import requests

mcp = FastMCP("weather")

@mcp.tool()
def get_weather(location: str) -> dict:
    # print("get_weather called with:", location, flush=True)
    """
    Get current weather for a city using OpenWeatherMap.
    """ 
    print("get_weather MCP CALLED with:", location, flush=True)
    
    api_key = os.getenv("API_KEY")
    if not api_key:
        raise RuntimeError("API_KEY env var not set")

    url = (
        "https://api.openweathermap.org/data/2.5/weather"
        f"?q={location}&appid={api_key}&units=metric"
    )
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    return {
        "source": "MCP_WEATHER_API",
        "location": location,
        "temp_c": data["main"]["temp"],
        "description": data["weather"][0]["description"],
    }

if __name__ == "__main__":
    # STDIO transport by default[web:7]
    mcp.run()



