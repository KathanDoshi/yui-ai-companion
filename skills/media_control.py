"""
Media Controller - The DJ and Curator
Controls media playback across different applications.
Integrates with Spotify, VLC, browser media, etc.
"""

import logging
from typing import Dict, Any, Optional
import subprocess
import platform

logger = logging.getLogger(__name__)


class MediaController:
    """
    Controls media playback:
    - Spotify integration (The DJ)
    - Universal media controls (The Media Center)
    - Recommendations (The Curator)
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.enabled = config.get("enabled", True)
        self.os = platform.system()
        
        # Spotify credentials
        self.spotify_client_id = config.get("spotify_client_id")
        self.spotify_client_secret = config.get("spotify_client_secret")
        self.spotify_token = None
        
        # Media state
        self.current_media = {
            "playing": False,
            "title": None,
            "artist": None,
            "source": None
        }
        
        logger.info("MediaController initialized")
    
    async def handle(self, command: str) -> str:
        """
        Handle media control commands.
        
        Args:
            command: User command
        
        Returns:
            Response message
        """
        command_lower = command.lower()
        
        try:
            if "play" in command_lower and ("song" in command_lower or "music" in command_lower):
                # Extract what to play
                query = self._extract_play_query(command_lower)
                return await self.play_music(query)
            
            elif "pause" in command_lower:
                await self.pause()
                return "Media paused."
            
            elif "resume" in command_lower or command_lower == "play":
                await self.play()
                return "Media resumed."
            
            elif "stop" in command_lower:
                await self.stop()
                return "Media stopped."
            
            elif "next" in command_lower or "skip" in command_lower:
                await self.next_track()
                return "Skipping to next track."
            
            elif "previous" in command_lower:
                await self.previous_track()
                return "Going to previous track."
            
            elif "what" in command_lower and "playing" in command_lower:
                return await self.get_current_media_info()
            
            else:
                return "I'm not sure what you want me to do with media playback."
                
        except Exception as e:
            logger.error(f"Error handling media command: {e}")
            return f"Sorry, I had trouble with that: {str(e)}"
    
    def _extract_play_query(self, command: str) -> str:
        """Extract search query from play command."""
        # Remove common phrases
        query = command.replace("play", "").replace("music", "").replace("song", "")
    def _extract_play_query(self, command: str) -> str:
        """Extract search query from play command."""
        # Remove common phrases
        query = command.replace("play", "").replace("music", "").replace("song", "")
        query = query.replace("by", "").replace("from", "").replace("the", "")
        return query.strip()
    
    async def play_music(self, query: str) -> str:
        """
        Play music based on query.
        
        Args:
            query: Search query (song name, artist, etc.)
        
        Returns:
            Status message
        """
        try:
            # Try Spotify first if configured
            if self.spotify_client_id and self.spotify_client_secret:
                result = await self._play_on_spotify(query)
                if result:
                    return f"Playing {query} on Spotify."
            
            # Fallback to system media player
            return await self._play_local(query)
            
        except Exception as e:
            logger.error(f"Error playing music: {e}")
            return f"Sorry, I couldn't play that: {str(e)}"
    
    async def _play_on_spotify(self, query: str) -> bool:
        """
        Play music on Spotify using API.
        
        Args:
            query: Search query
        
        Returns:
            True if successful
        """
        try:
            # This is a placeholder - you'd implement actual Spotify API calls
            # using spotipy library
            
            # Example flow:
            # 1. Get access token
            # 2. Search for track
            # 3. Play on active device
            
            logger.info(f"Spotify play request: {query}")
            return False  # Not implemented yet
            
        except Exception as e:
            logger.error(f"Spotify error: {e}")
            return False
    
    async def _play_local(self, query: str) -> str:
        """Play local media or use default media player."""
        try:
            if self.os == "Windows":
                # Open default media player
                subprocess.Popen(['start', 'music:', query], shell=True)
                return f"Opening media player to search for {query}."
            
            elif self.os == "Linux":
                subprocess.Popen(['xdg-open', f'music:{query}'])
                return f"Opening media player to search for {query}."
            
            else:
                return "I can't control local media playback on this system yet."
                
        except Exception as e:
            logger.error(f"Error with local playback: {e}")
            return "Sorry, I couldn't start playback."
    
    async def pause(self):
        """Pause media playback."""
        try:
            if self.os == "Windows":
                # Send media key
                import pyautogui
                pyautogui.press('playpause')
            
            elif self.os == "Linux":
                subprocess.run(['playerctl', 'pause'])
            
            self.current_media["playing"] = False
            logger.info("Media paused")
            
        except Exception as e:
            logger.error(f"Error pausing media: {e}")
    
    async def play(self):
        """Resume/play media."""
        try:
            if self.os == "Windows":
                import pyautogui
                pyautogui.press('playpause')
            
            elif self.os == "Linux":
                subprocess.run(['playerctl', 'play'])
            
            self.current_media["playing"] = True
            logger.info("Media playing")
            
        except Exception as e:
            logger.error(f"Error playing media: {e}")
    
    async def stop(self):
        """Stop media playback."""
        try:
            if self.os == "Windows":
                import pyautogui
                pyautogui.press('stop')
            
            elif self.os == "Linux":
                subprocess.run(['playerctl', 'stop'])
            
            self.current_media["playing"] = False
            logger.info("Media stopped")
            
        except Exception as e:
            logger.error(f"Error stopping media: {e}")
    
    async def next_track(self):
        """Skip to next track."""
        try:
            if self.os == "Windows":
                import pyautogui
                pyautogui.press('nexttrack')
            
            elif self.os == "Linux":
                subprocess.run(['playerctl', 'next'])
            
            logger.info("Skipped to next track")
            
        except Exception as e:
            logger.error(f"Error skipping track: {e}")
    
    async def previous_track(self):
        """Go to previous track."""
        try:
            if self.os == "Windows":
                import pyautogui
                pyautogui.press('prevtrack')
            
            elif self.os == "Linux":
                subprocess.run(['playerctl', 'previous'])
            
            logger.info("Went to previous track")
            
        except Exception as e:
            logger.error(f"Error going to previous track: {e}")
    
    async def get_current_media_info(self) -> str:
        """
        Get information about currently playing media.
        
        Returns:
            Description of current media
        """
        try:
            if self.os == "Linux":
                # Use playerctl to get current track info
                result = subprocess.run(
                    ['playerctl', 'metadata', '--format', '{{artist}} - {{title}}'],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0 and result.stdout.strip():
                    return f"Currently playing: {result.stdout.strip()}"
            
            # Fallback
            if self.current_media["title"]:
                return f"Currently playing: {self.current_media['title']} by {self.current_media['artist']}"
            else:
                return "No media is currently playing."
                
        except Exception as e:
            logger.error(f"Error getting media info: {e}")
            return "I couldn't get the current media information."
    
    async def set_volume(self, level: int):
        """
        Set media player volume.
        
        Args:
            level: Volume level 0-100
        """
        # This would control media player volume specifically
        # Implementation depends on which player is being used
        pass
    
    async def get_recommendations(self, based_on: str) -> list:
        """
        Get music recommendations (The Curator function).
        
        Args:
            based_on: What to base recommendations on
        
        Returns:
            List of recommendations
        """
        # This would use listening history and APIs to recommend music
        # Placeholder for now
        return []