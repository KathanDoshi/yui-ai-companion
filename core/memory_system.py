"""
Memory System - Integrated Memory for Yui
Manages two types of memory:
1. Conversational Journal: Summarized conversation history
2. Key-Fact Database: Permanent facts about the user
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class MemorySystem:
    """
    Manages Yui's memory across sessions.
    Stores conversation history and extracts permanent facts.
    """
    
    def __init__(self, config: dict):
        self.config = config.get("memory", {})
        
        # Paths
        self.journal_path = Path(self.config.get("journal_path", "data/conversation_journal.json"))
        self.facts_path = Path(self.config.get("key_facts_path", "data/key_facts.json"))
        
        # Ensure data directory exists
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Settings
        self.max_context_conversations = self.config.get("max_context_conversations", 10)
        self.summarization_interval = self.config.get("summarization_interval", 5)
        
        # Load existing memory
        self.journal = self._load_journal()
        self.key_facts = self._load_key_facts()
        
        # Conversation buffer for current session
        self.current_session = []
        self.conversation_count = 0
        
        logger.info("MemorySystem initialized")
    
    def _load_journal(self) -> List[Dict]:
        """Load conversation journal from disk."""
        try:
            if self.journal_path.exists():
                with open(self.journal_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading journal: {e}")
        return []
    
    def _load_key_facts(self) -> Dict[str, Any]:
        """Load key facts database from disk."""
        try:
            if self.facts_path.exists():
                with open(self.facts_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error loading key facts: {e}")
        return {
            "preferences": {},
            "personal_info": {},
            "habits": [],
            "relationships": [],
            "goals": [],
            "dislikes": []
        }
    
    async def add_conversation(self, conversation_entry: Dict[str, Any]):
        """
        Add a conversation entry to memory.
        
        Args:
            conversation_entry: Dict with timestamp, user_input, response, emotion
        """
        self.current_session.append(conversation_entry)
        self.conversation_count += 1
        
        # Periodically summarize and save
        if self.conversation_count % self.summarization_interval == 0:
            await self._summarize_session()
    
    async def _summarize_session(self):
        """Summarize current session and add to journal."""
        if not self.current_session:
            return
        
        try:
            # Import here to avoid circular dependency
            from core.llm_brain import LLMBrain
            brain = LLMBrain({"llm": self.config.get("llm", {})})
            
            # Format conversation for summarization
            conversation_history = [
                {
                    "role": "user",
                    "content": entry["user_input"]
                }
                for entry in self.current_session
            ]
            
            summary = await brain.summarize_conversation(conversation_history)
            
            # Create journal entry
            journal_entry = {
                "date": datetime.now().isoformat(),
                "summary": summary,
                "conversation_count": len(self.current_session),
                "emotions_detected": [e.get("emotion", {}) for e in self.current_session]
            }
            
            self.journal.append(journal_entry)
            
            # Keep journal size manageable
            if len(self.journal) > 100:
                self.journal = self.journal[-100:]
            
            # Save to disk
            self._save_journal()
            
            # Clear session buffer
            self.current_session = []
            
            logger.info("Session summarized and added to journal")
            
        except Exception as e:
            logger.error(f"Error summarizing session: {e}")
    
    async def extract_key_facts(self, user_input: str, response: str):
        """
        Extract permanent facts from a conversation exchange.
        
        Args:
            user_input: What the user said
            response: What Yui responded
        """
        try:
            from core.llm_brain import LLMBrain
            brain = LLMBrain({"llm": self.config.get("llm", {})})
            
            facts = await brain.extract_facts(user_input, response)
            
            if facts:
                # Categorize and store facts
                for fact in facts:
                    await self._categorize_and_store_fact(fact)
                
                logger.info(f"Extracted {len(facts)} key facts")
                
        except Exception as e:
            logger.error(f"Error extracting key facts: {e}")
    
    async def _categorize_and_store_fact(self, fact: str):
        """Categorize a fact and store it in the appropriate section."""
        fact_lower = fact.lower()
        
        # Simple keyword-based categorization
        if any(word in fact_lower for word in ["like", "love", "favorite", "prefer"]):
            if "preferences" not in self.key_facts:
                self.key_facts["preferences"] = {}
            
            # Extract preference type and value (simple parsing)
            self.key_facts["preferences"][fact] = {
                "fact": fact,
                "added": datetime.now().isoformat()
            }
        
        elif any(word in fact_lower for word in ["name", "age", "live", "work", "job"]):
            if "personal_info" not in self.key_facts:
                self.key_facts["personal_info"] = {}
            
            self.key_facts["personal_info"][fact] = {
                "fact": fact,
                "added": datetime.now().isoformat()
            }
        
        elif any(word in fact_lower for word in ["usually", "always", "every", "habit"]):
            if "habits" not in self.key_facts:
                self.key_facts["habits"] = []
            
            self.key_facts["habits"].append({
                "fact": fact,
                "added": datetime.now().isoformat()
            })
        
        elif any(word in fact_lower for word in ["goal", "want to", "plan to", "hoping"]):
            if "goals" not in self.key_facts:
                self.key_facts["goals"] = []
            
            self.key_facts["goals"].append({
                "fact": fact,
                "added": datetime.now().isoformat()
            })
        
        elif any(word in fact_lower for word in ["hate", "dislike", "don't like"]):
            if "dislikes" not in self.key_facts:
                self.key_facts["dislikes"] = []
            
            self.key_facts["dislikes"].append({
                "fact": fact,
                "added": datetime.now().isoformat()
            })
        
        else:
            # Default to personal info
            if "other" not in self.key_facts:
                self.key_facts["other"] = []
            
            self.key_facts["other"].append({
                "fact": fact,
                "added": datetime.now().isoformat()
            })
        
        # Save after adding new facts
        self._save_key_facts()
    
    def get_recent_context(self, limit: int = None) -> str:
        """
        Get recent conversation context for LLM.
        
        Args:
            limit: Number of recent journal entries to include
        
        Returns:
            Formatted context string
        """
        if limit is None:
            limit = self.max_context_conversations
        
        context = ""
        
        # Add recent journal entries
        recent_journal = self.journal[-limit:] if len(self.journal) > limit else self.journal
        
        if recent_journal:
            context += "Recent conversation summaries:\n"
            for entry in recent_journal:
                context += f"- [{entry['date'][:10]}] {entry['summary']}\n"
        
        # Add key facts
        context += "\nKey facts about the user:\n"
        
        if self.key_facts.get("preferences"):
            context += "Preferences:\n"
            for pref in list(self.key_facts["preferences"].values())[:5]:
                context += f"  - {pref['fact']}\n"
        
        if self.key_facts.get("personal_info"):
            context += "Personal Info:\n"
            for info in list(self.key_facts["personal_info"].values())[:5]:
                context += f"  - {info['fact']}\n"
        
        if self.key_facts.get("goals"):
            context += "Goals:\n"
            for goal in self.key_facts["goals"][-3:]:
                context += f"  - {goal['fact']}\n"
        
        return context
    
    async def find_solution_for_problem(self, problem_text: str) -> Optional[str]:
        """
        Search memory for potential solutions to a problem.
        
        Args:
            problem_text: Description of the problem
        
        Returns:
            Suggested solution or None
        """
        try:
            # Search through journal for similar problems
            problem_keywords = set(problem_text.lower().split())
            
            for entry in reversed(self.journal[-20:]):  # Check recent 20 entries
                summary_keywords = set(entry['summary'].lower().split())
                
                # Check for keyword overlap
                overlap = problem_keywords.intersection(summary_keywords)
                
                if len(overlap) >= 2:  # At least 2 matching keywords
                    # Found a potentially related past conversation
                    return f"By the way, I remember we discussed something similar before on {entry['date'][:10]}. {entry['summary']}"
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding solution: {e}")
            return None
    
    def search_facts(self, query: str) -> List[str]:
        """
        Search key facts database.
        
        Args:
            query: Search query
        
        Returns:
            List of matching facts
        """
        query_lower = query.lower()
        results = []
        
        for category, facts in self.key_facts.items():
            if isinstance(facts, dict):
                for fact_data in facts.values():
                    if query_lower in fact_data['fact'].lower():
                        results.append(fact_data['fact'])
            elif isinstance(facts, list):
                for fact_data in facts:
                    if query_lower in fact_data['fact'].lower():
                        results.append(fact_data['fact'])
        
        return results
    
    def _save_journal(self):
        """Save conversation journal to disk."""
        try:
            with open(self.journal_path, 'w') as f:
                json.dump(self.journal, f, indent=2)
            logger.debug("Journal saved")
        except Exception as e:
            logger.error(f"Error saving journal: {e}")
    
    def _save_key_facts(self):
        """Save key facts database to disk."""
        try:
            with open(self.facts_path, 'w') as f:
                json.dump(self.key_facts, f, indent=2)
            logger.debug("Key facts saved")
        except Exception as e:
            logger.error(f"Error saving key facts: {e}")
    
    async def save(self):
        """Save all memory to disk."""
        # Summarize any remaining session data
        if self.current_session:
            await self._summarize_session()
        
        self._save_journal()
        self._save_key_facts()
        logger.info("All memory saved")
    
    def get_all_preferences(self) -> Dict[str, Any]:
        """Get all stored user preferences."""
        return self.key_facts.get("preferences", {})
    
    def get_user_info(self) -> Dict[str, Any]:
        """Get stored personal information."""
        return self.key_facts.get("personal_info", {})
    
    def clear_memory(self, category: Optional[str] = None):
        """
        Clear memory (with user permission).
        
        Args:
            category: Specific category to clear, or None for all
        """
        if category:
            if category in self.key_facts:
                self.key_facts[category] = {} if isinstance(self.key_facts[category], dict) else []
                logger.info(f"Cleared {category} from memory")
        else:
            self.journal = []
            self.key_facts = {
                "preferences": {},
                "personal_info": {},
                "habits": [],
                "relationships": [],
                "goals": [],
                "dislikes": []
            }
            logger.info("All memory cleared")
        
        self._save_journal()
        self._save_key_facts()