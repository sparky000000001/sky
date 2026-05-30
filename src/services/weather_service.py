"""
天气与位置服务 —— 获取对话时的地理位置和天气信息

使用免费API（无需注册key）：
- 位置：ip-api.com (IP定位)
- 天气：wttr.in (全球天气，无需API key)
"""
from typing import Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger
import urllib.request
import urllib.error
import json


@dataclass
class WeatherData:
    condition: str = ""
    description: str = ""
    temperature: float = 0.0
    feels_like: float = 0.0
    humidity: int = 0
    wind_speed: float = 0.0
    city: str = ""
    region: str = ""
    country: str = ""
    fetched_at: float = field(default_factory=lambda: datetime.now().timestamp())
    success: bool = False
    error: str = ""


class WeatherService:
    """
    天气位置服务

    使用方法：
        svc = WeatherService()
        data = svc.fetch()  # 同步获取
        data = await svc.fetch_async()  # 异步获取
    """

    def __init__(self, cache_ttl: int = 300, language: str = "zh"):
        self.cache_ttl = cache_ttl
        self.language = language
        self._cached_weather: Optional[WeatherData] = None
        self._cached_location: Optional[Dict] = None

    def _is_cache_valid(self) -> bool:
        if self._cached_weather is None:
            return False
        age = datetime.now().timestamp() - self._cached_weather.fetched_at
        return age < self.cache_ttl

    def _get_location(self) -> Dict[str, str]:
        if self._cached_location:
            return self._cached_location
        try:
            req = urllib.request.Request(
                "http://ip-api.com/json/?fields=city,regionName,country,lat,lon",
                headers={"User-Agent": "VirtualCompanion/1.0"}
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode())
                if data.get("status") == "success" or data.get("city"):
                    self._cached_location = {
                        "city": data.get("city", "未知"),
                        "region": data.get("regionName", ""),
                        "country": data.get("country", ""),
                        "lat": data.get("lat", 0),
                        "lon": data.get("lon", 0),
                    }
                    logger.debug(f"Location resolved: {self._cached_location['city']}")
                    return self._cached_location
        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as e:
            logger.warning(f"Failed to get location via ip-api: {e}")

        return {"city": "未知", "region": "", "country": "", "lat": 0, "lon": 0}

    def _get_weather_by_location(self, location: Dict[str, str]) -> WeatherData:
        lat = location.get("lat", 0)
        lon = location.get("lon", 0)
        city = location.get("city", "未知")

        try:
            url = f"https://wttr.in/{lat},{lon}?format=j1&lang={self.language}"
            req = urllib.request.Request(url, headers={"User-Agent": "VirtualCompanion/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = json.loads(resp.read().decode())

            current = raw.get("current_condition", [{}])[0]

            condition_raw = current.get("weatherDesc", [{}])[0].get("value", "")
            temp_c = float(current.get("temp_C", 0))
            feels_like_c = float(current.get("FeelsLikeC", temp_c))
            humidity = int(current.get("humidity", 0))
            wind_speed = float(current.get("windspeedKmph", 0))

            weather = WeatherData(
                condition=condition_raw,
                description=f"{city} {condition_raw} {temp_c}°C",
                temperature=temp_c,
                feels_like=feels_like_c,
                humidity=humidity,
                wind_speed=wind_speed,
                city=city,
                region=location.get("region", ""),
                country=location.get("country", ""),
                success=True,
            )
            logger.info(f"Weather fetched: {weather.description}")
            return weather

        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError,
                ValueError, KeyError) as e:
            logger.warning(f"Failed to get weather via wttr.in: {e}")
            return WeatherData(
                city=city,
                success=False,
                error=str(e)[:200],
            )

    def _get_weather_by_city(self, city: str) -> WeatherData:
        try:
            url = f"https://wttr.in/{urllib.request.quote(city)}?format=j1&lang={self.language}"
            req = urllib.request.Request(url, headers={"User-Agent": "VirtualCompanion/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = json.loads(resp.read().decode())

            current = raw.get("current_condition", [{}])[0]
            condition_raw = current.get("weatherDesc", [{}])[0].get("value", "")
            temp_c = float(current.get("temp_C", 0))

            weather = WeatherData(
                condition=condition_raw,
                description=f"{city} {condition_raw} {temp_c}°C",
                temperature=temp_c,
                feels_like=float(current.get("FeelsLikeC", temp_c)),
                humidity=int(current.get("humidity", 0)),
                wind_speed=float(current.get("windspeedKmph", 0)),
                city=city,
                success=True,
            )
            logger.info(f"Weather fetched by city: {weather.description}")
            return weather

        except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError,
                ValueError, KeyError) as e:
            logger.warning(f"Failed to get weather for city '{city}': {e}")
            return WeatherData(city=city, success=False, error=str(e)[:200])

    def fetch(self, city: Optional[str] = None) -> WeatherData:
        if self._is_cache_valid():
            logger.debug("Using cached weather data")
            return self._cached_weather

        if city:
            weather = self._get_weather_by_city(city)
        else:
            location = self._get_location()
            weather = self._get_weather_by_location(location)

        if weather.success:
            self._cached_weather = weather

        return weather

    async def fetch_async(self, city: Optional[str] = None) -> WeatherData:
        import asyncio
        return await asyncio.to_thread(self.fetch, city)

    def get_location_only(self) -> Dict[str, str]:
        return self._get_location()

    def clear_cache(self):
        self._cached_weather = None
        self._cached_location = None