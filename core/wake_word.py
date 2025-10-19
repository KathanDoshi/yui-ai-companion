"""
Wake Word Detector - Always listening for "Yui"
Uses Porcupine or Snowboy for offline wake word detection.
"""

import asyncio
import logging
import numpy as np
import sounddevice as sd
from typing import Optional
import struct
from pathlib import Path

logger = logging.getLogger(__name__)


class WakeWordDetector:
    """
    Detects wake word to activate Yui.
    Uses local wake word detection for privacy.
    """
    
    def __init__(self, config: dict):
        self.config = config.get("wake_word", {})
        self.enabled = self.config.get("enabled", True)
        self.wake_words = self.config.get("wake_words", ["yui", "hey yui"])
        self.sensitivity = self.config.get("sensitivity", 0.5)
        self.model_path = self.config.get("model_path")
        
        # Audio settings
        self.sample_rate = 16000
        self.chunk_size = 512
        
        # Detection state
        self.is_listening = False
        self.detector = None
        
        # Try to initialize wake word engine
        self._initialize_detector()
        
        logger.info(f"WakeWordDetector initialized (enabled: {self.enabled})")
    
    def _initialize_detector(self):
        """
        Initialize wake word detection engine.
        Try Porcupine first, fall back to simple audio threshold.
        """
        try:
            # Try to use Porcupine (requires pvporcupine library)
            import pvporcupine
            
            # You'd need to get an API key from Picovoice
            # For now, we'll use a simple fallback
            self.detector = None
            logger.info("Using fallback wake word detection (install pvporcupine for better accuracy)")
            
        except ImportError:
            logger.info("Porcupine not available, using simple audio detection")
            self.detector = None
    
    async def detect(self) -> bool:
        """
        Listen for wake word.
        
        Returns:
            True if wake word detected
        """
        if not self.enabled:
            return False
        
        try:
            # Simple implementation: listen for audio and use basic detection
            # In production, you'd use Porcupine or Snowboy
            
            # Record a short audio chunk
            audio_chunk = await self._record_chunk()
            
            if audio_chunk is None:
                return False
            
            # Check for wake word (simplified)
            if self.detector:
                # Use sophisticated detector
                return self._detect_with_model(audio_chunk)
            else:
                # Use simple energy-based detection as fallback
                return self._simple_detection(audio_chunk)
            
        except Exception as e:
            logger.error(f"Error in wake word detection: {e}")
            return False
    
    async def _record_chunk(self) -> Optional[np.ndarray]:
        """Record a small audio chunk for processing."""
        try:
            audio = sd.rec(
                self.chunk_size,
                samplerate=self.sample_rate,
                channels=1,
                dtype='int16'
            )
            sd.wait()
            return audio.flatten()
        except Exception as e:
            logger.error(f"Error recording audio chunk: {e}")
            return None
    
    def _detect_with_model(self, audio_chunk: np.ndarray) -> bool:
        """
        Detect wake word using trained model.
        
        Args:
            audio_chunk: Audio data
        
        Returns:
            True if wake word detected
        """
        # Placeholder for actual model-based detection
        # Would use Porcupine, Snowboy, or custom model
        return False
    
    def _simple_detection(self, audio_chunk: np.ndarray) -> bool:
        """
        Simple fallback: detect based on audio energy.
        This is very basic and would trigger on any loud sound.
        
        In a real implementation, you'd want proper wake word detection.
        
        Args:
            audio_chunk: Audio data
        
        Returns:
            True if audio energy exceeds threshold
        """
        # Calculate energy
        energy = np.sqrt(np.mean(audio_chunk.astype(float) ** 2))
        
        # Normalize to 0-1 range
        normalized_energy = min(energy / 3000, 1.0)
        
        # Check if above sensitivity threshold
        return normalized_energy > self.sensitivity
    
    async def continuous_listen(self):
        """
        Continuously listen for wake word in background.
        This would be used in a production system.
        """
        self.is_listening = True
        logger.info("Started continuous wake word listening")
        
        while self.is_listening:
            try:
                detected = await self.detect()
                
                if detected:
                    logger.info("Wake word detected!")
                    # Signal to main application
                    yield True
                
                await asyncio.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error in continuous listening: {e}")
    
    def stop_listening(self):
        """Stop continuous listening."""
        self.is_listening = False
        logger.info("Stopped wake word listening")
    
    def set_sensitivity(self, sensitivity: float):
        """
        Adjust wake word detection sensitivity.
        
        Args:
            sensitivity: 0.0 (lenient) to 1.0 (strict)
        """
        self.sensitivity = max(0.0, min(1.0, sensitivity))
        logger.info(f"Wake word sensitivity set to {self.sensitivity}")
    
    def add_wake_word(self, wake_word: str):
        """
        Add a new wake word.
        
        Args:
            wake_word: New wake word to recognize
        """
        if wake_word not in self.wake_words:
            self.wake_words.append(wake_word)
            logger.info(f"Added wake word: {wake_word}")
    
    def remove_wake_word(self, wake_word: str):
        """
        Remove a wake word.
        
        Args:
            wake_word: Wake word to remove
        """
        if wake_word in self.wake_words:
            self.wake_words.remove(wake_word)
            logger.info(f"Removed wake word: {wake_word}")