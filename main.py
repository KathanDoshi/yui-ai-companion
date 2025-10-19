"""
Yui - Next-Generation AI Companion
Main Entry Point

A proactive, emotionally intelligent desktop AI companion inspired by Marin Kitagawa.
This is the central "consciousness" that orchestrates all specialized models and systems.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

from core.state_manager import StateManager
from core.speech_engine import SpeechEngine
from core.llm_brain import LLMBrain
from core.emotion_analyzer import EmotionAnalyzer
from core.memory_system import MemorySystem
from core.proactive_engine import ProactiveEngine
from core.wake_word_detector import WakeWordDetector
from vision.vision_manager import VisionManager
from skills.skill_router import SkillRouter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('yui.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class YuiCompanion:
    """
    Central orchestrator for Yui AI Companion.
    Manages interaction modes, emotion detection, and delegates tasks to specialized systems.
    """
    
    def __init__(self, config_path: str = "config.json"):
        logger.info("Initializing Yui AI Companion...")
        
        # Load configuration
        self.config = self._load_config(config_path)
        self.user_name = self.config.get("user_name", "Kathan")
        
        # Initialize core systems
        self.state = StateManager()
        self.speech = SpeechEngine(self.config)
        self.brain = LLMBrain(self.config)
        self.emotion = EmotionAnalyzer(self.config)
        self.memory = MemorySystem(self.config)
        self.vision = VisionManager(self.config)
        self.proactive = ProactiveEngine(self.config, self.memory)
        self.wake_word = WakeWordDetector(self.config)
        self.skills = SkillRouter(self.config)
        
        # Interaction state
        self.conversational_mode = False
        self.conversation_buffer = []
        
        logger.info("Yui is ready!")
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Config file not found: {config_path}")
            logger.info("Please create config.json from config.template.json")
            raise
    
    async def start(self):
        """Main entry point - starts Yui's consciousness."""
        logger.info("Yui is awakening...")
        
        # Start background systems
        asyncio.create_task(self.proactive.run())
        asyncio.create_task(self.vision.start_monitoring())
        
        # Greeting
        await self._greet_user()
        
        # Main interaction loop
        await self._main_loop()
    
    async def _greet_user(self):
        """Generate and speak a contextual greeting."""
        current_hour = datetime.now().hour
        time_greeting = "Good morning" if current_hour < 12 else \
                       "Good afternoon" if current_hour < 18 else "Good evening"
        
        # Get weather for context
        weather_data = await self.skills.execute("get_weather", {})
        weather_context = ""
        if weather_data.get("success"):
            temp = weather_data.get("temperature", "")
            condition = weather_data.get("condition", "")
            weather_context = f" It's {temp} degrees and {condition} outside."
        
        greeting = f"{time_greeting}, {self.user_name}!{weather_context} How can I help you today?"
        await self.speech.speak(greeting)
    
    async def _main_loop(self):
        """
        Main interaction loop.
        Handles both Standard Mode (wake word) and Conversational Mode.
        """
        while True:
            try:
                if not self.conversational_mode:
                    # Standard Mode: Wait for wake word
                    if await self.wake_word.detect():
                        logger.info("Wake word detected!")
                        await self.speech.play_sound("assets/sounds/acknowledge.wav")
                        await self._process_command()
                else:
                    # Conversational Mode: Continuous listening with speaker ID
                    await self._conversational_interaction()
                
                # Check for proactive interventions
                await self._check_proactive_triggers()
                
                await asyncio.sleep(0.1)
                
            except KeyboardInterrupt:
                logger.info("Shutting down Yui...")
                await self._shutdown()
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}", exc_info=True)
    
    async def _process_command(self):
        """Process a single command in Standard Mode."""
        # Listen for user input
        audio_data = await self.speech.listen(duration=5)
        if not audio_data:
            return
        
        # Transcribe speech
        text = await self.speech.transcribe(audio_data)
        if not text:
            await self.speech.speak("I'm sorry, I didn't catch that.")
            return
        
        logger.info(f"User said: {text}")
        
        # Check for mode switch
        if "let's chat" in text.lower() or "let's talk" in text.lower():
            self.conversational_mode = True
            await self.speech.speak("Sure! I'm switching to conversational mode. We can chat freely now!")
            return
        
        # Analyze user emotion
        emotion_data = await self._analyze_emotion(audio_data, text)
        
        # Process the command
        await self._handle_user_input(text, emotion_data)
    
    async def _conversational_interaction(self):
        """Handle interaction in Conversational Mode."""
        audio_data = await self.speech.listen(duration=5, continuous=True)
        if not audio_data:
            return
        
        # Check if it's the primary user speaking (speaker identification)
        if not await self.vision.verify_primary_user():
            return
        
        text = await self.speech.transcribe(audio_data)
        if not text:
            return
        
        logger.info(f"[Conversational] User said: {text}")
        
        # Check for exit phrase
        if any(phrase in text.lower() for phrase in ["that's all", "stop chatting", "goodbye for now"]):
            self.conversational_mode = False
            self.conversation_buffer = []
            await self.speech.speak("Okay! I'm switching back to standard mode. Just say my name when you need me!")
            return
        
        # Analyze emotion
        emotion_data = await self._analyze_emotion(audio_data, text)
        
        # Add to conversation buffer
        self.conversation_buffer.append({
            "role": "user",
            "content": text,
            "emotion": emotion_data,
            "timestamp": datetime.now().isoformat()
        })
        
        # Handle the input
        await self._handle_user_input(text, emotion_data, conversational=True)
    
    async def _analyze_emotion(self, audio_data, text: str) -> dict:
        """
        Hybrid Emotional Core: Fuse data from three sources.
        Returns: dict with emotion classification and confidence.
        """
        # Vocal tone analysis
        vocal_emotion = await self.emotion.analyze_voice(audio_data)
        
        # Facial expression analysis
        facial_emotion = await self.vision.analyze_facial_expression()
        
        # Text sentiment analysis
        text_sentiment = await self.emotion.analyze_text(text)
        
        # Fuse the three sources
        fused_emotion = self.emotion.fuse_emotions(
            vocal_emotion,
            facial_emotion,
            text_sentiment
        )
        
        logger.info(f"Detected emotion: {fused_emotion}")
        return fused_emotion
    
    async def _handle_user_input(self, text: str, emotion_data: dict, conversational: bool = False):
        """
        Central handler for user input.
        Implements Adaptive Empathy model.
        """
        # Adaptive Empathy: Detect negative emotions
        if emotion_data.get("valence") == "negative" and emotion_data.get("confidence", 0) > 0.6:
            # Priority: Be a supportive listener
            response = await self.brain.generate_empathetic_response(
                text, 
                emotion_data,
                self.memory.get_recent_context()
            )
            
            # Check if we have a solvable problem in memory
            potential_solution = await self.memory.find_solution_for_problem(text)
            if potential_solution:
                response += f"\n\n{potential_solution}"
            
            await self.speech.speak(response, emotional_tone="supportive")
            
            # Store conversation
            await self._store_conversation(text, response, emotion_data)
            return
        
        # Normal flow: Check if it's a skill request
        skill_result = await self.skills.route_and_execute(text, self.brain)
        
        if skill_result.get("handled"):
            response = skill_result.get("response")
            await self.speech.speak(response)
        else:
            # General conversation with LLM
            context = self._build_conversation_context(conversational)
            response = await self.brain.generate_response(
                text,
                context,
                emotion_data,
                self.user_name
            )
            await self.speech.speak(response)
        
        # Store conversation
        await self._store_conversation(text, response, emotion_data)
    
    def _build_conversation_context(self, conversational: bool) -> str:
        """Build context for the LLM based on mode and memory."""
        context = f"User name: {self.user_name}\n"
        context += f"Mode: {'Conversational' if conversational else 'Standard'}\n\n"
        
        # Add relevant memories
        context += "Recent memories:\n"
        context += self.memory.get_recent_context(limit=5)
        
        # Add conversation buffer if in conversational mode
        if conversational and self.conversation_buffer:
            context += "\n\nCurrent conversation:\n"
            for msg in self.conversation_buffer[-5:]:
                context += f"- {msg['role']}: {msg['content']}\n"
        
        return context
    
    async def _store_conversation(self, user_input: str, response: str, emotion_data: dict):
        """Store conversation in memory system."""
        conversation_entry = {
            "timestamp": datetime.now().isoformat(),
            "user_input": user_input,
            "response": response,
            "emotion": emotion_data
        }
        
        await self.memory.add_conversation(conversation_entry)
        
        # Extract key facts for permanent storage
        await self.memory.extract_key_facts(user_input, response)
    
    async def _check_proactive_triggers(self):
        """Check if any proactive rules should trigger."""
        triggers = await self.proactive.check_triggers(self.state.get_current_context())
        
        for trigger in triggers:
            if trigger.get("requires_permission") and not trigger.get("permission_granted"):
                # Ask for permission
                await self._request_proactive_permission(trigger)
            elif trigger.get("should_fire"):
                # Execute proactive action
                await self._execute_proactive_action(trigger)
    
    async def _request_proactive_permission(self, trigger: dict):
        """Ask user for permission to enable a proactive rule."""
        question = trigger.get("permission_question", "")
        await self.speech.speak(question)
        
        # Wait for response
        audio = await self.speech.listen(duration=5)
        response = await self.speech.transcribe(audio)
        
        if any(word in response.lower() for word in ["yes", "sure", "okay", "go ahead"]):
            await self.proactive.grant_permission(trigger["id"])
            await self.speech.speak("Great! I'll keep an eye on that for you.")
        else:
            await self.speech.speak("No problem! Just let me know if you change your mind.")
    
    async def _execute_proactive_action(self, trigger: dict):
        """Execute a proactive intervention."""
        action = trigger.get("action")
        message = trigger.get("message")
        
        logger.info(f"Executing proactive action: {action}")
        
        if message:
            await self.speech.speak(message)
        
        # Execute associated action
        if action:
            await self.skills.execute(action, trigger.get("params", {}))
    
    async def _shutdown(self):
        """Clean shutdown of all systems."""
        logger.info("Shutting down Yui...")
        
        await self.speech.speak("Goodbye, master! See you soon!")
        
        # Stop all background tasks
        await self.vision.stop_monitoring()
        await self.proactive.stop()
        
        # Save memory state
        await self.memory.save()
        
        logger.info("Yui has shut down successfully.")


async def main():
    """Application entry point."""
    try:
        yui = YuiCompanion()
        await yui.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
