"""
Skill Router - Delegates tasks to specialized skill modules
Routes user commands to appropriate handlers.
"""

import logging
from typing import Dict, Any, Optional
import re

from skills.system_control import SystemController
from skills.media_control import MediaController
from skills.web_integration import WebIntegration
from skills.automation import AutomationController

logger = logging.getLogger(__name__)


class SkillRouter:
    """
    Routes user requests to appropriate skill handlers.
    Determines intent and executes relevant actions.
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.skills_config = config.get("skills", {})
        
        # Initialize skill modules
        self.system = SystemController(self.skills_config.get("system_control", {}))
        self.media = MediaController(self.skills_config.get("media_control", {}))
        self.web = WebIntegration(self.skills_config.get("web_integration", {}))
        self.automation = AutomationController(self.skills_config.get("automation", {}))
        
        # Intent patterns for quick routing
        self.intent_patterns = self._build_intent_patterns()
        
        logger.info("SkillRouter initialized")
    
    def _build_intent_patterns(self) -> Dict[str, list]:
        """Build regex patterns for intent detection."""
        return {
            "system_control": [
                r"(set|change|adjust).*volume",
                r"(increase|decrease|raise|lower).*volume",
                r"(mute|unmute)",
                r"(minimize|maximize|close).*window",
                r"(shutdown|restart|sleep)",
                r"(set|change|adjust).*brightness"
            ],
            "media_control": [
                r"play.*music",
                r"(play|pause|stop|skip|next|previous)",
                r"play.*(song|track|album|artist)",
                r"(spotify|youtube|vlc)",
                r"what('s| is) playing"
            ],
            "web_search": [
                r"(search|look up|find|google)",
                r"what (is|are|was|were)",
                r"tell me about",
                r"weather",
                r"news"
            ],
            "automation": [
                r"(open|launch|start).*app",
                r"install",
                r"type",
                r"click",
                r"screenshot"
            ]
        }
    
    async def route_and_execute(self, user_input: str, llm_brain) -> Dict[str, Any]:
        """
        Route user input and execute appropriate skill.
        
        Args:
            user_input: User's command/request
            llm_brain: LLM brain for advanced intent detection
        
        Returns:
            Dict with execution result
        """
        try:
            # First, try pattern matching for quick routing
            intent = self._detect_intent_pattern(user_input)
            
            if not intent:
                # Use LLM for intent detection
                intent_data = await llm_brain.check_skill_intent(user_input)
                
                if not intent_data.get("requires_action"):
                    return {"handled": False}
                
                intent = intent_data.get("category")
            
            # Route to appropriate handler
            if intent == "system_control":
                result = await self.system.handle(user_input)
                return {"handled": True, "response": result}
            
            elif intent == "media_control":
                result = await self.media.handle(user_input)
                return {"handled": True, "response": result}
            
            elif intent == "web_search" or intent == "information":
                result = await self.web.handle(user_input)
                return {"handled": True, "response": result}
            
            elif intent == "automation":
                result = await self.automation.handle(user_input)
                return {"handled": True, "response": result}
            
            return {"handled": False}
            
        except Exception as e:
            logger.error(f"Error routing skill: {e}")
            return {"handled": False, "error": str(e)}
    
    def _detect_intent_pattern(self, text: str) -> Optional[str]:
        """
        Detect intent using regex patterns.
        
        Args:
            text: User input
        
        Returns:
            Intent category or None
        """
        text_lower = text.lower()
        
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return intent
        
        return None
    
    async def execute(self, skill_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Directly execute a specific skill with parameters.
        
        Args:
            skill_name: Name of the skill to execute
            params: Parameters for the skill
        
        Returns:
            Execution result
        """
        try:
            if skill_name == "get_weather":
                return await self.web.get_weather(params.get("location"))
            
            elif skill_name == "play_music":
                return await self.media.play_music(params.get("query"))
            
            elif skill_name == "set_volume":
                return await self.system.set_volume(params.get("level"))
            
            elif skill_name == "take_screenshot":
                return await self.automation.take_screenshot(params.get("filepath"))
            
            elif skill_name == "open_app":
                return await self.automation.open_application(params.get("app_name"))
            
            else:
                return {"success": False, "error": f"Unknown skill: {skill_name}"}
                
        except Exception as e:
            logger.error(f"Error executing skill {skill_name}: {e}")
            return {"success": False, "error": str(e)}
    
    def get_available_skills(self) -> Dict[str, list]:
        """Get list of all available skills."""
        return {
            "system_control": [
                "volume_control",
                "brightness_control",
                "window_management",
                "power_management"
            ],
            "media_control": [
                "play_pause",
                "skip_track",
                "spotify_control",
                "media_info"
            ],
            "web_integration": [
                "weather",
                "news",
                "web_search",
                "live_data"
            ],
            "automation": [
                "open_application",
                "gui_automation",
                "screenshot",
                "typing"
            ]
        }