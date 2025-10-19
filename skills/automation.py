"""
Automation Controller - GUI Automation and Advanced PC Control
Uses PyAutoGUI for physical UI interaction.
Enables autonomous software installation, form filling, etc.
"""

import logging
import pyautogui
import subprocess
import time
import platform
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class AutomationController:
    """
    Handles GUI automation and advanced system control.
    - Application launching
    - Mouse and keyboard control
    - Screenshot capture
    - Autonomous UI navigation
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.enabled = config.get("enabled", True)
        self.delay = config.get("gui_automation_delay", 0.5)
        self.os = platform.system()
        
        # Configure PyAutoGUI
        pyautogui.PAUSE = self.delay
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        
        logger.info("AutomationController initialized")
    
    async def handle(self, command: str) -> str:
        """
        Handle automation commands.
        
        Args:
            command: User command
        
        Returns:
            Response message
        """
        command_lower = command.lower()
        
        try:
            if "open" in command_lower or "launch" in command_lower:
                app_name = self._extract_app_name(command_lower)
                return await self.open_application(app_name)
            
            elif "screenshot" in command_lower:
                filepath = "screenshots/screenshot.png"
                result = await self.take_screenshot(filepath)
                if result.get("success"):
                    return f"Screenshot saved to {filepath}."
                else:
                    return "Sorry, I couldn't take a screenshot."
            
            elif "type" in command_lower:
                text = self._extract_text_to_type(command_lower)
                await self.type_text(text)
                return f"Typed: {text}"
            
            elif "click" in command_lower:
                await self.click_at_current()
                return "Clicked at current position."
            
            else:
                return "I'm not sure what automation you want me to perform."
                
        except Exception as e:
            logger.error(f"Error handling automation: {e}")
            return f"Sorry, I encountered an error: {str(e)}"
    
    async def open_application(self, app_name: str) -> str:
        """
        Open/launch an application.
        
        Args:
            app_name: Name of application
        
        Returns:
            Status message
        """
        try:
            logger.info(f"Opening application: {app_name}")
            
            if self.os == "Windows":
                # Try to launch using start command
                subprocess.Popen(['start', app_name], shell=True)
                return f"Opening {app_name}..."
            
            elif self.os == "Linux":
                # Try common launch methods
                try:
                    subprocess.Popen([app_name])
                except FileNotFoundError:
                    subprocess.Popen(['xdg-open', app_name])
                return f"Opening {app_name}..."
            
            elif self.os == "Darwin":  # macOS
                subprocess.Popen(['open', '-a', app_name])
                return f"Opening {app_name}..."
            
            else:
                return "I can't open applications on this system."
                
        except Exception as e:
            logger.error(f"Error opening application: {e}")
            return f"Sorry, I couldn't open {app_name}: {str(e)}"
    
    async def take_screenshot(self, filepath: str) -> Dict[str, Any]:
        """
        Take a screenshot and save it.
        
        Args:
            filepath: Where to save the screenshot
        
        Returns:
            Dict with success status
        """
        try:
            # Ensure directory exists
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            
            # Take screenshot
            screenshot = pyautogui.screenshot()
            screenshot.save(filepath)
            
            logger.info(f"Screenshot saved to {filepath}")
            return {"success": True, "filepath": filepath}
            
        except Exception as e:
            logger.error(f"Error taking screenshot: {e}")
            return {"success": False, "error": str(e)}
    
    async def type_text(self, text: str, interval: float = 0.05):
        """
        Type text using keyboard automation.
        
        Args:
            text: Text to type
            interval: Delay between keystrokes
        """
        try:
            pyautogui.write(text, interval=interval)
            logger.info(f"Typed text: {text[:50]}...")
        except Exception as e:
            logger.error(f"Error typing text: {e}")
    
    async def press_key(self, key: str):
        """
        Press a specific key.
        
        Args:
            key: Key name (e.g., 'enter', 'tab', 'esc')
        """
        try:
            pyautogui.press(key)
            logger.info(f"Pressed key: {key}")
        except Exception as e:
            logger.error(f"Error pressing key: {e}")
    
    async def click_at(self, x: int, y: int, clicks: int = 1):
        """
        Click at specific coordinates.
        
        Args:
            x: X coordinate
            y: Y coordinate
            clicks: Number of clicks (1 for single, 2 for double)
        """
        try:
            pyautogui.click(x, y, clicks=clicks)
            logger.info(f"Clicked at ({x}, {y})")
        except Exception as e:
            logger.error(f"Error clicking: {e}")
    
    async def click_at_current(self):
        """Click at current mouse position."""
        try:
            pyautogui.click()
            logger.info("Clicked at current position")
        except Exception as e:
            logger.error(f"Error clicking: {e}")
    
    async def move_mouse(self, x: int, y: int, duration: float = 0.5):
        """
        Move mouse to coordinates.
        
        Args:
            x: X coordinate
            y: Y coordinate
            duration: Movement duration in seconds
        """
        try:
            pyautogui.moveTo(x, y, duration=duration)
            logger.info(f"Moved mouse to ({x}, {y})")
        except Exception as e:
            logger.error(f"Error moving mouse: {e}")
    
    async def find_on_screen(self, image_path: str) -> Optional[Tuple[int, int]]:
        """
        Find an image on screen and return its location.
        
        Args:
            image_path: Path to reference image
        
        Returns:
            (x, y) coordinates or None
        """
        try:
            location = pyautogui.locateOnScreen(image_path, confidence=0.8)
            if location:
                center = pyautogui.center(location)
                return (center.x, center.y)
            return None
        except Exception as e:
            logger.error(f"Error finding image on screen: {e}")
            return None
    
    async def click_image(self, image_path: str) -> bool:
        """
        Find and click an image on screen.
        
        Args:
            image_path: Path to reference image
        
        Returns:
            True if successful
        """
        try:
            location = await self.find_on_screen(image_path)
            if location:
                await self.click_at(location[0], location[1])
                return True
            return False
        except Exception as e:
            logger.error(f"Error clicking image: {e}")
            return False
    
    async def autonomous_install(self, installer_path: str):
        """
        Autonomously install software (ADVANCED).
        Navigates installation wizard automatically.
        
        Args:
            installer_path: Path to installer executable
        """
        try:
            logger.info(f"Starting autonomous installation: {installer_path}")
            
            # Launch installer
            subprocess.Popen([installer_path])
            time.sleep(2)
            
            # This is a simplified example
            # In production, you'd have sophisticated logic to:
            # 1. Detect installer type
            # 2. Navigate through wizard steps
            # 3. Handle different UI layouts
            # 4. Make intelligent choices
            
            # For now, just click through common patterns
            await self._click_through_wizard()
            
            logger.info("Installation process initiated")
            
        except Exception as e:
            logger.error(f"Error in autonomous installation: {e}")
    
    async def _click_through_wizard(self):
        """Helper to click through a standard installation wizard."""
        # Look for common button texts/images
        common_buttons = ["Next", "Install", "Accept", "Finish"]
        
        for _ in range(10):  # Max 10 steps
            await asyncio.sleep(1)
            
            # Try to find and click common buttons
            # This is simplified - production would use OCR or image recognition
            pyautogui.press('enter')  # Often works for "Next" buttons
    
    def _extract_app_name(self, command: str) -> str:
        """Extract application name from command."""
        words_to_remove = ["open", "launch", "start", "run", "the", "app", "application"]
        
        words = command.split()
        app_words = [w for w in words if w not in words_to_remove]
        
        return " ".join(app_words).strip()
    
    def _extract_text_to_type(self, command: str) -> str:
        """Extract text to type from command."""
        # Remove the "type" command part
        text = command.replace("type", "").strip()
        return text
    
    async def fill_form(self, form_data: Dict[str, str]):
        """
        Fill out a form using automation.
        
        Args:
            form_data: Dict mapping field names to values
        """
        try:
            for field, value in form_data.items():
                # Tab to next field
                await self.press_key('tab')
                await asyncio.sleep(0.2)
                
                # Type value
                await self.type_text(value)
                
            logger.info("Form filled")
            
        except Exception as e:
            logger.error(f"Error filling form: {e}")


# Add asyncio import at top
import asyncio