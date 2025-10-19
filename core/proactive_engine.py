"""
Proactive Engine - Permission-Based Rules Manager
Monitors system state and triggers proactive interventions based on user-approved rules.
"""

import asyncio
import logging
from datetime import datetime, time
from typing import Dict, Any, List, Optional
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class ProactiveEngine:
    """
    Manages proactive behavior based on permission-based rules.
    Users must approve rules before they become active.
    """
    
    def __init__(self, config: dict, memory_system):
        self.config = config
        self.proactive_config = config.get("proactive_rules", {})
        self.enabled = self.proactive_config.get("enabled", True)
        self.rules = self.proactive_config.get("rules", [])
        self.memory = memory_system
        
        # Runtime state
        self.running = False
        self.last_trigger_times = {}
        
        logger.info(f"ProactiveEngine initialized with {len(self.rules)} rules")
    
    async def run(self):
        """Main proactive monitoring loop."""
        self.running = True
        logger.info("Proactive engine started")
        
        while self.running:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                if not self.enabled:
                    continue
                
                # Monitoring happens through check_triggers called from main loop
                
            except Exception as e:
                logger.error(f"Error in proactive engine: {e}")
    
    async def check_triggers(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Check if any rules should trigger based on current context.
        
        Args:
            context: Current system and user context
        
        Returns:
            List of triggered rules
        """
        triggered = []
        
        for rule in self.rules:
            if not rule.get("enabled", False):
                continue
            
            if self._should_trigger(rule, context):
                triggered.append(rule)
        
        return triggered
    
    def _should_trigger(self, rule: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """
        Evaluate if a specific rule should trigger.
        
        Args:
            rule: Rule configuration
            context: Current context
        
        Returns:
            True if rule should trigger
        """
        rule_id = rule.get("id")
        trigger_type = rule.get("trigger_type")
        trigger_condition = rule.get("trigger_condition")
        
        # Check cooldown (don't trigger same rule too frequently)
        last_trigger = self.last_trigger_times.get(rule_id)
        if last_trigger:
            cooldown_minutes = rule.get("cooldown_minutes", 60)
            time_since_trigger = (datetime.now() - last_trigger).total_seconds() / 60
            if time_since_trigger < cooldown_minutes:
                return False
        
        # Evaluate trigger based on type
        if trigger_type == "time_based":
            return self._evaluate_time_trigger(trigger_condition, context)
        
        elif trigger_type == "visual":
            return self._evaluate_visual_trigger(trigger_condition, context)
        
        elif trigger_type == "activity_based":
            return self._evaluate_activity_trigger(trigger_condition, context)
        
        elif trigger_type == "system_based":
            return self._evaluate_system_trigger(trigger_condition, context)
        
        return False
    
    def _evaluate_time_trigger(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate time-based triggers."""
        try:
            if "daily at" in condition:
                # Format: "daily at HH:MM"
                time_str = condition.split("daily at")[1].strip()
                target_time = datetime.strptime(time_str, "%H:%M").time()
                current_time = datetime.now().time()
                
                # Trigger if current time matches (within 1 minute)
                diff = abs((datetime.combine(datetime.today(), current_time) - 
                          datetime.combine(datetime.today(), target_time)).total_seconds())
                return diff < 60
            
            elif "continuous_work >" in condition:
                # Format: "continuous_work > X minutes"
                threshold = int(condition.split(">")[1].strip().split()[0])
                work_duration = context.get("work_duration_minutes", 0)
                return work_duration > threshold
            
        except Exception as e:
            logger.error(f"Error evaluating time trigger: {e}")
        
        return False
    
    def _evaluate_visual_trigger(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate visual triggers (from screen/camera analysis)."""
        # This would be populated by vision system
        visual_events = context.get("visual_events", [])
        
        if condition == "error_dialog_detected":
            return "error_dialog" in visual_events
        
        elif condition == "user_away":
            return not context.get("user_present", True)
        
        return False
    
    def _evaluate_activity_trigger(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate activity-based triggers."""
        current_activity = context.get("current_activity")
        
        if condition == "idle_detected":
            return current_activity == "idle"
        
        elif "activity_change" in condition:
            # Trigger on significant activity changes
            return True  # Would need activity history
        
        return False
    
    def _evaluate_system_trigger(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate system-based triggers."""
        system_metrics = context.get("system_metrics", {})
        
        if "battery_low" in condition:
            battery = system_metrics.get("battery")
            if battery and not battery.get("plugged", True):
                return battery.get("percent", 100) < 20
        
        elif "high_cpu" in condition:
            return system_metrics.get("cpu_percent", 0) > 90
        
        return False
    
    async def grant_permission(self, rule_id: str):
        """
        Grant permission for a proactive rule.
        
        Args:
            rule_id: ID of the rule to enable
        """
        for rule in self.rules:
            if rule.get("id") == rule_id:
                rule["permission_granted"] = True
                rule["enabled"] = True
                logger.info(f"Permission granted for rule: {rule_id}")
                
                # Save updated config
                self._save_rules()
                break
    
    async def revoke_permission(self, rule_id: str):
        """
        Revoke permission for a proactive rule.
        
        Args:
            rule_id: ID of the rule to disable
        """
        for rule in self.rules:
            if rule.get("id") == rule_id:
                rule["permission_granted"] = False
                rule["enabled"] = False
                logger.info(f"Permission revoked for rule: {rule_id}")
                
                self._save_rules()
                break
    
    def get_active_rules(self) -> List[Dict[str, Any]]:
        """Get list of currently active rules."""
        return [rule for rule in self.rules if rule.get("enabled", False)]
    
    def get_pending_rules(self) -> List[Dict[str, Any]]:
        """Get list of rules awaiting permission."""
        return [
            rule for rule in self.rules 
            if rule.get("requires_permission", False) and not rule.get("permission_granted", False)
        ]
    
    async def add_rule(self, rule: Dict[str, Any]):
        """
        Add a new proactive rule (user-requested).
        
        Args:
            rule: Rule configuration dictionary
        """
        rule["id"] = rule.get("id", f"custom_{len(self.rules)}")
        rule["enabled"] = False  # Disabled by default
        rule["permission_granted"] = False
        rule["requires_permission"] = True
        
        self.rules.append(rule)
        logger.info(f"New rule added: {rule['id']}")
        
        self._save_rules()
    
    async def remove_rule(self, rule_id: str):
        """Remove a proactive rule."""
        self.rules = [r for r in self.rules if r.get("id") != rule_id]
        logger.info(f"Rule removed: {rule_id}")
        self._save_rules()
    
    def mark_triggered(self, rule_id: str):
        """Mark that a rule has been triggered (for cooldown tracking)."""
        self.last_trigger_times[rule_id] = datetime.now()
    
    def _save_rules(self):
        """Save rules back to config file."""
        try:
            config_path = Path("config.json")
            if config_path.exists():
                with open(config_path, 'r') as f:
                    config = json.load(f)
                
                config["proactive_rules"]["rules"] = self.rules
                
                with open(config_path, 'w') as f:
                    json.dump(config, f, indent=2)
                
                logger.debug("Rules saved to config")
        except Exception as e:
            logger.error(f"Error saving rules: {e}")
    
    async def stop(self):
        """Stop the proactive engine."""
        self.running = False
        logger.info("Proactive engine stopped")