"""
State Manager - Maintains Yui's current state and context.
Tracks system status, user activity, and application state.
"""

import time
from datetime import datetime
from typing import Dict, Any, Optional
import psutil
import logging

logger = logging.getLogger(__name__)


class StateManager:
    """
    Manages the global state of Yui's consciousness.
    Tracks system metrics, user activity, and current context.
    """
    
    def __init__(self):
        self.state = {
            "is_awake": True,
            "mode": "standard",  # standard or conversational
            "last_interaction": None,
            "current_activity": None,
            "user_present": False,
            "system_metrics": {},
            "active_applications": [],
            "work_session_start": None,
            "work_session_duration": 0
        }
        
        logger.info("StateManager initialized")
    
    def update_mode(self, mode: str):
        """Update interaction mode (standard/conversational)."""
        self.state["mode"] = mode
        logger.info(f"Mode updated to: {mode}")
    
    def update_interaction(self):
        """Record timestamp of last interaction."""
        self.state["last_interaction"] = datetime.now()
    
    def set_user_present(self, present: bool):
        """Update user presence status."""
        self.state["user_present"] = present
    
    def set_current_activity(self, activity: str):
        """
        Update current user activity.
        Examples: 'coding', 'browsing', 'gaming', 'idle'
        """
        self.state["current_activity"] = activity
        
        # Track work sessions
        if activity in ["coding", "working", "writing"]:
            if not self.state["work_session_start"]:
                self.state["work_session_start"] = time.time()
        else:
            if self.state["work_session_start"]:
                duration = time.time() - self.state["work_session_start"]
                self.state["work_session_duration"] += duration
                self.state["work_session_start"] = None
    
    def get_work_session_duration(self) -> float:
        """Get current work session duration in minutes."""
        duration = self.state["work_session_duration"]
        if self.state["work_session_start"]:
            duration += time.time() - self.state["work_session_start"]
        return duration / 60  # Convert to minutes
    
    def reset_work_session(self):
        """Reset work session tracking after a break."""
        self.state["work_session_start"] = None
        self.state["work_session_duration"] = 0
    
    def update_system_metrics(self):
        """Update system performance metrics."""
        try:
            self.state["system_metrics"] = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage": psutil.disk_usage('/').percent,
                "battery": self._get_battery_status()
            }
        except Exception as e:
            logger.error(f"Error updating system metrics: {e}")
    
    def _get_battery_status(self) -> Optional[Dict[str, Any]]:
        """Get battery status if available."""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "plugged": battery.power_plugged,
                    "time_left": battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None
                }
        except Exception:
            pass
        return None
    
    def update_active_applications(self):
        """Track currently running applications."""
        try:
            processes = []
            for proc in psutil.process_iter(['name', 'cpu_percent']):
                try:
                    pinfo = proc.info
                    if pinfo['cpu_percent'] and pinfo['cpu_percent'] > 1.0:
                        processes.append(pinfo['name'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            self.state["active_applications"] = processes[:10]  # Top 10
        except Exception as e:
            logger.error(f"Error updating active applications: {e}")
    
    def get_current_context(self) -> Dict[str, Any]:
        """
        Get comprehensive current context for proactive triggers.
        Returns a snapshot of all relevant state information.
        """
        # Update dynamic metrics
        self.update_system_metrics()
        self.update_active_applications()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "mode": self.state["mode"],
            "user_present": self.state["user_present"],
            "current_activity": self.state["current_activity"],
            "work_duration_minutes": self.get_work_session_duration(),
            "system_metrics": self.state["system_metrics"],
            "active_apps": self.state["active_applications"],
            "last_interaction": self.state["last_interaction"].isoformat() if self.state["last_interaction"] else None
        }
    
    def get_state(self, key: str = None) -> Any:
        """Get specific state value or entire state dict."""
        if key:
            return self.state.get(key)
        return self.state.copy()
    
    def set_state(self, key: str, value: Any):
        """Set a specific state value."""
        self.state[key] = value
        logger.debug(f"State updated: {key} = {value}")
