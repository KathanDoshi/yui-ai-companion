"""
System Controller - The Automator
Full control over system: windows, volumes, power states, etc.
"""

import logging
import platform
import subprocess
import re
from typing import Dict, Any, Optional
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import ctypes

logger = logging.getLogger(__name__)


class SystemController:
    """
    Controls system-level operations:
    - Volume control (system and per-application)
    - Window management
    - Power states
    - System information
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.enabled = config.get("enabled", True)
        self.allowed_operations = config.get("allowed_operations", [])
        self.os = platform.system()
        
        # Initialize audio control (Windows)
        if self.os == "Windows":
            self._init_windows_audio()
        
        logger.info(f"SystemController initialized for {self.os}")
    
    def _init_windows_audio(self):
        """Initialize Windows audio control."""
        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self.volume_control = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
        except Exception as e:
            logger.error(f"Error initializing audio control: {e}")
            self.volume_control = None
    
    async def handle(self, command: str) -> str:
        """
        Handle system control commands.
        
        Args:
            command: User command
        
        Returns:
            Response message
        """
        command_lower = command.lower()
        
        try:
            # Volume control
            if "volume" in command_lower:
                return await self._handle_volume(command_lower)
            
            # Window management
            elif any(word in command_lower for word in ["window", "minimize", "maximize", "close"]):
                return await self._handle_window(command_lower)
            
            # Power management
            elif any(word in command_lower for word in ["shutdown", "restart", "sleep", "hibernate"]):
                return await self._handle_power(command_lower)
            
            # Brightness
            elif "brightness" in command_lower:
                return await self._handle_brightness(command_lower)
            
            else:
                return "I'm not sure what system operation you want me to perform."
                
        except Exception as e:
            logger.error(f"Error handling system command: {e}")
            return f"Sorry, I encountered an error: {str(e)}"
    
    async def _handle_volume(self, command: str) -> str:
        """Handle volume control commands."""
        try:
            # Extract volume level if specified
            match = re.search(r'(\d+)%?', command)
            
            if "mute" in command:
                await self.set_mute(True)
                return "Volume muted."
            
            elif "unmute" in command:
                await self.set_mute(False)
                return "Volume unmuted."
            
            elif match:
                level = int(match.group(1))
                await self.set_volume(level)
                return f"Volume set to {level}%."
            
            elif "increase" in command or "raise" in command or "up" in command:
                current = await self.get_volume()
                new_level = min(100, current + 10)
                await self.set_volume(new_level)
                return f"Volume increased to {new_level}%."
            
            elif "decrease" in command or "lower" in command or "down" in command:
                current = await self.get_volume()
                new_level = max(0, current - 10)
                await self.set_volume(new_level)
                return f"Volume decreased to {new_level}%."
            
            else:
                current = await self.get_volume()
                return f"Current volume is {current}%."
                
        except Exception as e:
            logger.error(f"Error in volume control: {e}")
            return "Sorry, I couldn't control the volume."
    
    async def set_volume(self, level: int) -> Dict[str, Any]:
        """
        Set system volume.
        
        Args:
            level: Volume level 0-100
        
        Returns:
            Dict with success status
        """
        try:
            level = max(0, min(100, level))
            
            if self.os == "Windows" and self.volume_control:
                # Convert 0-100 to 0.0-1.0
                volume_scalar = level / 100.0
                self.volume_control.SetMasterVolumeLevelScalar(volume_scalar, None)
                logger.info(f"Volume set to {level}%")
                return {"success": True, "level": level}
            
            elif self.os == "Linux":
                subprocess.run(['amixer', 'set', 'Master', f'{level}%'], check=True)
                return {"success": True, "level": level}
            
            elif self.os == "Darwin":  # macOS
                subprocess.run(['osascript', '-e', f'set volume output volume {level}'], check=True)
                return {"success": True, "level": level}
            
            else:
                return {"success": False, "error": "Unsupported OS"}
                
        except Exception as e:
            logger.error(f"Error setting volume: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_volume(self) -> int:
        """Get current system volume level."""
        try:
            if self.os == "Windows" and self.volume_control:
                current = self.volume_control.GetMasterVolumeLevelScalar()
                return int(current * 100)
            
            elif self.os == "Linux":
                result = subprocess.run(
                    ['amixer', 'get', 'Master'],
                    capture_output=True,
                    text=True
                )
                match = re.search(r'\[(\d+)%\]', result.stdout)
                if match:
                    return int(match.group(1))
            
            return 50  # Default
            
        except Exception as e:
            logger.error(f"Error getting volume: {e}")
            return 50
    
    async def set_mute(self, muted: bool):
        """Mute or unmute system audio."""
        try:
            if self.os == "Windows" and self.volume_control:
                self.volume_control.SetMute(1 if muted else 0, None)
            
            elif self.os == "Linux":
                state = "mute" if muted else "unmute"
                subprocess.run(['amixer', 'set', 'Master', state], check=True)
            
            logger.info(f"Audio {'muted' if muted else 'unmuted'}")
            
        except Exception as e:
            logger.error(f"Error setting mute: {e}")
    
    async def set_app_volume(self, app_name: str, level: int):
        """
        Set volume for a specific application.
        
        Args:
            app_name: Name of the application
            level: Volume level 0-100
        """
        try:
            if self.os == "Windows":
                sessions = AudioUtilities.GetAllSessions()
                
                for session in sessions:
                    if session.Process and app_name.lower() in session.Process.name().lower():
                        volume = session._ctl.QueryInterface(IAudioEndpointVolume)
                        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
                        logger.info(f"Set {app_name} volume to {level}%")
                        return
            
        except Exception as e:
            logger.error(f"Error setting app volume: {e}")
    
    async def _handle_window(self, command: str) -> str:
        """Handle window management commands."""
        try:
            if "minimize" in command:
                # Minimize current window
                if self.os == "Windows":
                    import pygetwindow as gw
                    active_window = gw.getActiveWindow()
                    if active_window:
                        active_window.minimize()
                        return f"Minimized {active_window.title}."
            
            elif "maximize" in command:
                if self.os == "Windows":
                    import pygetwindow as gw
                    active_window = gw.getActiveWindow()
                    if active_window:
                        active_window.maximize()
                        return f"Maximized {active_window.title}."
            
            elif "close" in command:
                if self.os == "Windows":
                    import pygetwindow as gw
                    active_window = gw.getActiveWindow()
                    if active_window:
                        active_window.close()
                        return f"Closed {active_window.title}."
            
            return "Window operation completed."
            
        except Exception as e:
            logger.error(f"Error in window management: {e}")
            return "Sorry, I couldn't manage the window."
    
    async def _handle_power(self, command: str) -> str:
        """Handle power management commands."""
        if "shutdown" in command:
            return "I can shut down the system, but I need you to confirm this command explicitly."
        
        elif "restart" in command:
            return "I can restart the system, but I need you to confirm this command explicitly."
        
        elif "sleep" in command:
            try:
                if self.os == "Windows":
                    subprocess.run(['rundll32.exe', 'powrprof.dll,SetSuspendState', '0,1,0'])
                    return "Putting the system to sleep."
                elif self.os == "Linux":
                    subprocess.run(['systemctl', 'suspend'])
                    return "Putting the system to sleep."
            except Exception as e:
                logger.error(f"Error putting system to sleep: {e}")
                return "Sorry, I couldn't put the system to sleep."
        
        return "Please specify a power operation."
    
    async def _handle_brightness(self, command: str) -> str:
        """Handle brightness control."""
        return "Brightness control is not yet implemented for your system."