"""
LLM Brain - The Reasoning Engine
Interfaces with Ollama to run local LLMs (Llama 3, etc.)
Handles all natural language understanding and generation.
"""

import asyncio
import logging
import aiohttp
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class LLMBrain:
    """
    Manages interaction with local LLM via Ollama.
    Handles context building, prompt engineering, and response generation.
    """
    
    def __init__(self, config: dict):
        self.config = config.get("llm", {})
        self.base_url = self.config.get("base_url", "http://localhost:11434")
        self.model = self.config.get("model", "llama3")
        self.temperature = self.config.get("temperature", 0.7)
        self.max_tokens = self.config.get("max_tokens", 2000)
        self.system_prompt = self.config.get("system_prompt", "")
        
        logger.info(f"LLMBrain initialized with model: {self.model}")
    
    async def generate_response(
        self,
        user_input: str,
        context: str,
        emotion_data: Dict[str, Any],
        user_name: str
    ) -> str:
        """
        Generate a response using the LLM.
        
        Args:
            user_input: User's message
            context: Conversation context and memories
            emotion_data: Detected emotional state
            user_name: User's name
        
        Returns:
            Generated response text
        """
        try:
            # Build the complete prompt
            prompt = self._build_prompt(user_input, context, emotion_data, user_name)
            
            # Call Ollama API
            response = await self._call_ollama(prompt)
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I'm sorry, I had trouble thinking of a response. Could you say that again?"
    
    async def generate_empathetic_response(
        self,
        user_input: str,
        emotion_data: Dict[str, Any],
        context: str
    ) -> str:
        """
        Generate a supportive, empathetic response for negative emotions.
        
        Args:
            user_input: User's message
            emotion_data: Detected emotional state
            context: Recent conversation context
        
        Returns:
            Empathetic response
        """
        try:
            emotion = emotion_data.get("emotion", "upset")
            intensity = emotion_data.get("intensity", "moderate")
            
            empathy_prompt = f"""
Context: {context}

The user just said: "{user_input}"

Their emotional state: {emotion} (intensity: {intensity})

You are Yui, a caring and empathetic AI companion. The user seems to be going through a difficult moment. Your priority is to:
1. Acknowledge their feelings with genuine empathy
2. Be a supportive listener
3. Avoid trying to "fix" things immediately unless they ask for help
4. Use warm, comforting language
5. Keep your response natural and conversational

Generate a supportive response:
"""
            
            response = await self._call_ollama(empathy_prompt, temperature=0.8)
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error generating empathetic response: {e}")
            return "I can tell something's bothering you. I'm here if you want to talk about it, master."
    
    def _build_prompt(
        self,
        user_input: str,
        context: str,
        emotion_data: Dict[str, Any],
        user_name: str
    ) -> str:
        """Build a comprehensive prompt for the LLM."""
        
        emotion_context = ""
        if emotion_data:
            emotion = emotion_data.get("emotion", "neutral")
            emotion_context = f"\nUser's current emotion: {emotion}"
        
        prompt = f"""
{self.system_prompt}

{context}
{emotion_context}

User ({user_name}): {user_input}

Yui:"""
        
        return prompt
    
    async def _call_ollama(self, prompt: str, temperature: Optional[float] = None) -> str:
        """
        Call Ollama API to generate text.
        
        Args:
            prompt: The prompt to send
            temperature: Override default temperature
        
        Returns:
            Generated text
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.temperature,
                "num_predict": self.max_tokens
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get("response", "")
                    else:
                        error_text = await response.text()
                        logger.error(f"Ollama API error: {response.status} - {error_text}")
                        raise Exception(f"Ollama API returned {response.status}")
                        
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            raise
    
    async def summarize_conversation(self, conversation_history: List[Dict]) -> str:
        """
        Summarize a conversation for the journal.
        
        Args:
            conversation_history: List of conversation turns
        
        Returns:
            Summary text
        """
        try:
            # Format conversation
            conv_text = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in conversation_history
            ])
            
            prompt = f"""
Summarize the following conversation concisely, capturing the key topics discussed and any important information:

{conv_text}

Summary:"""
            
            summary = await self._call_ollama(prompt, temperature=0.3)
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Error summarizing conversation: {e}")
            return "Conversation about various topics."
    
    async def extract_facts(self, user_input: str, assistant_response: str) -> List[str]:
        """
        Extract key facts about the user from conversation.
        
        Args:
            user_input: What the user said
            assistant_response: What Yui responded
        
        Returns:
            List of extracted facts
        """
        try:
            prompt = f"""
Analyze this conversation and extract any permanent facts about the user (preferences, habits, personal information, etc.):

User: {user_input}
Assistant: {assistant_response}

Extract ONLY concrete, permanent facts. Format as a JSON list of strings.
If no facts, return an empty list.

Facts:"""
            
            response = await self._call_ollama(prompt, temperature=0.2)
            
            # Parse response (basic parsing, could be improved)
            import json
            try:
                facts = json.loads(response.strip())
                if isinstance(facts, list):
                    return facts
            except json.JSONDecodeError:
                # If JSON parsing fails, try to extract facts manually
                lines = response.strip().split('\n')
                facts = [line.strip(' -•*[]"') for line in lines if line.strip()]
                return facts[:5]  # Limit to 5 facts per exchange
            
            return []
            
        except Exception as e:
            logger.error(f"Error extracting facts: {e}")
            return []
    
    async def check_skill_intent(self, user_input: str) -> Dict[str, Any]:
        """
        Determine if user input requires a specific skill/action.
        
        Args:
            user_input: User's message
        
        Returns:
            Dict with skill intent information
        """
        try:
            prompt = f"""
Analyze this user request and determine if it requires a specific action/skill:

User: "{user_input}"

Determine:
1. Is this a command/request for action? (yes/no)
2. If yes, what category? (system_control, media_control, web_search, automation, information, other)
3. What is the specific action requested?

Respond in JSON format:
{{"requires_action": true/false, "category": "...", "action": "...", "parameters": {{}}}}

Response:"""
            
            response = await self._call_ollama(prompt, temperature=0.2)
            
            import json
            try:
                intent = json.loads(response.strip())
                return intent
            except json.JSONDecodeError:
                return {"requires_action": False}
                
        except Exception as e:
            logger.error(f"Error checking skill intent: {e}")
            return {"requires_action": False}