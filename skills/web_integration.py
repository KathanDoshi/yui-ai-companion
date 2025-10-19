"""
Web Integration - Live Data Access
Fetches real-time data from the internet: weather, news, etc.
CRITICAL: Does not rely on LLM's outdated knowledge.
"""

import logging
import aiohttp
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class WebIntegration:
    """
    Provides live data from web APIs.
    All information is fetched in real-time, not from LLM knowledge.
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.enabled = config.get("enabled", True)
        
        # API keys
        self.weather_api_key = config.get("weather_api_key")
        self.news_api_key = config.get("news_api_key")
        
        # Default location (Ahmedabad, India)
        self.default_location = {
            "city": "Ahmedabad",
            "country": "IN",
            "lat": 23.0225,
            "lon": 72.5714
        }
        
        logger.info("WebIntegration initialized")
    
    async def handle(self, command: str) -> str:
        """
        Handle web-based queries.
        
        Args:
            command: User command
        
        Returns:
            Response with live data
        """
        command_lower = command.lower()
        
        try:
            if "weather" in command_lower:
                weather = await self.get_weather()
                if weather.get("success"):
                    return self._format_weather_response(weather)
                else:
                    return "Sorry, I couldn't fetch the weather data."
            
            elif "news" in command_lower:
                news = await self.get_news()
                if news.get("success"):
                    return self._format_news_response(news)
                else:
                    return "Sorry, I couldn't fetch the news."
            
            elif any(word in command_lower for word in ["search", "look up", "find"]):
                # Web search functionality
                query = self._extract_search_query(command_lower)
                return f"I would search for '{query}' on the web, but web search is not fully implemented yet."
            
            else:
                return "I'm not sure what information you're looking for."
                
        except Exception as e:
            logger.error(f"Error handling web request: {e}")
            return f"Sorry, I had trouble with that: {str(e)}"
    
    async def get_weather(self, location: Optional[str] = None) -> Dict[str, Any]:
        """
        Get current weather data from OpenWeatherMap.
        
        Args:
            location: Location name or None for default
        
        Returns:
            Dict with weather data
        """
        if not self.weather_api_key:
            logger.warning("No weather API key configured")
            return {"success": False, "error": "No API key"}
        
        try:
            # Use default location if none specified
            lat = self.default_location["lat"]
            lon = self.default_location["lon"]
            
            # API endpoint
            url = f"https://api.openweathermap.org/data/2.5/weather"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.weather_api_key,
                "units": "metric"  # Celsius
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        return {
                            "success": True,
                            "location": f"{data['name']}, {data['sys']['country']}",
                            "temperature": data['main']['temp'],
                            "feels_like": data['main']['feels_like'],
                            "condition": data['weather'][0]['description'],
                            "humidity": data['main']['humidity'],
                            "wind_speed": data['wind']['speed'],
                            "timestamp": datetime.now().isoformat()
                        }
                    else:
                        logger.error(f"Weather API error: {response.status}")
                        return {"success": False, "error": f"API returned {response.status}"}
                        
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_air_quality(self, location: Optional[str] = None) -> Dict[str, Any]:
        """
        Get air quality data.
        
        Args:
            location: Location or None for default
        
        Returns:
            Dict with air quality data
        """
        if not self.weather_api_key:
            return {"success": False, "error": "No API key"}
        
        try:
            lat = self.default_location["lat"]
            lon = self.default_location["lon"]
            
            url = f"http://api.openweathermap.org/data/2.5/air_pollution"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.weather_api_key
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        aqi = data['list'][0]['main']['aqi']
                        
                        aqi_labels = {
                            1: "Good",
                            2: "Fair",
                            3: "Moderate",
                            4: "Poor",
                            5: "Very Poor"
                        }
                        
                        return {
                            "success": True,
                            "aqi": aqi,
                            "quality": aqi_labels.get(aqi, "Unknown"),
                            "components": data['list'][0]['components']
                        }
                    else:
                        return {"success": False, "error": f"API returned {response.status}"}
                        
        except Exception as e:
            logger.error(f"Error fetching air quality: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_news(self, category: str = "general", country: str = "in") -> Dict[str, Any]:
        """
        Get latest news headlines.
        
        Args:
            category: News category
            country: Country code
        
        Returns:
            Dict with news articles
        """
        if not self.news_api_key:
            logger.warning("No news API key configured")
            return {"success": False, "error": "No API key"}
        
        try:
            url = "https://newsapi.org/v2/top-headlines"
            params = {
                "country": country,
                "category": category,
                "apiKey": self.news_api_key,
                "pageSize": 5
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        articles = []
                        for article in data.get("articles", [])[:5]:
                            articles.append({
                                "title": article.get("title"),
                                "source": article.get("source", {}).get("name"),
                                "url": article.get("url"),
                                "publishedAt": article.get("publishedAt")
                            })
                        
                        return {
                            "success": True,
                            "articles": articles,
                            "count": len(articles)
                        }
                    else:
                        return {"success": False, "error": f"API returned {response.status}"}
                        
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return {"success": False, "error": str(e)}
    
    def _format_weather_response(self, weather: Dict[str, Any]) -> str:
        """Format weather data into natural response."""
        temp = weather["temperature"]
        feels = weather["feels_like"]
        condition = weather["condition"]
        humidity = weather["humidity"]
        location = weather["location"]
        
        response = f"The weather in {location}: It's {temp}°C and {condition}. "
        response += f"It feels like {feels}°C with {humidity}% humidity."
        
        return response
    
    def _format_news_response(self, news: Dict[str, Any]) -> str:
        """Format news data into natural response."""
        articles = news["articles"]
        
        if not articles:
            return "I couldn't find any news articles right now."
        
        response = "Here are the top news headlines:\n\n"
        
        for i, article in enumerate(articles, 1):
            response += f"{i}. {article['title']} ({article['source']})\n"
        
        return response.strip()
    
    def _extract_search_query(self, command: str) -> str:
        """Extract search query from command."""
        # Remove common phrases
        query = command.replace("search for", "").replace("look up", "")
        query = query.replace("find", "").replace("google", "")
        return query.strip()
    
    async def search_web(self, query: str) -> List[Dict[str, Any]]:
        """
        Perform web search (placeholder).
        
        Args:
            query: Search query
        
        Returns:
            List of search results
        """
        # This would integrate with a search API
        # Placeholder for now
        logger.info(f"Web search: {query}")
        return []