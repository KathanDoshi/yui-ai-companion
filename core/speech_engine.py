"""
Speech Engine - The Ears and Voice of Yui
Handles Speech-to-Text (Whisper) and Text-to-Speech (Piper TTS)
"""

import asyncio
import logging
import numpy as np
import sounddevice as sd
import soundfile as sf
import wave
import io
from pathlib import Path
from typing import Optional
import whisper
import subprocess
import tempfile

logger = logging.getLogger(__name__)


class SpeechEngine:
    """
    Manages speech input and output.
    - STT: OpenAI Whisper for high-accuracy transcription
    - TTS: Piper TTS for natural offline voice
    """
    
    def __init__(self, config: dict):
        self.config = config
        self.stt_config = config.get("speech", {})
        
        # Initialize Whisper
        model_size = self.stt_config.get("whisper_model_size", "base")
        device = self.stt_config.get("whisper_device", "cpu")
        logger.info(f"Loading Whisper model: {model_size}")
        self.whisper_model = whisper.load_model(model_size, device=device)
        
        # Piper TTS configuration
        self.piper_model = self.stt_config.get("piper_model_path")
        self.piper_config = self.stt_config.get("piper_config_path")
        self.voice_rate = self.stt_config.get("voice_rate", 1.0)
        
        # Audio settings
        self.sample_rate = 16000
        self.channels = 1
        
        # Custom sounds for personality
        self.sounds_dir = Path(config.get("paths", {}).get("sounds_dir", "sounds"))
        self.sounds_dir.mkdir(exist_ok=True)
        
        logger.info("SpeechEngine initialized")
    
    async def listen(self, duration: int = 5, continuous: bool = False) -> Optional[np.ndarray]:
        """
        Record audio from microphone.
        
        Args:
            duration: Recording duration in seconds
            continuous: If True, use VAD for automatic stop detection
        
        Returns:
            Audio data as numpy array
        """
        try:
            logger.info(f"Listening for {duration} seconds...")
            
            # Record audio
            audio = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float32'
            )
            sd.wait()
            
            # Check if audio has content (not just silence)
            if np.abs(audio).mean() < 0.01:
                logger.warning("Audio too quiet, might be silence")
                return None
            
            return audio.flatten()
            
        except Exception as e:
            logger.error(f"Error recording audio: {e}")
            return None
    
    async def transcribe(self, audio_data: np.ndarray) -> Optional[str]:
        """
        Transcribe audio using Whisper.
        
        Args:
            audio_data: Audio as numpy array
        
        Returns:
            Transcribed text or None
        """
        try:
            logger.info("Transcribing audio...")
            
            # Whisper expects audio in specific format
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.whisper_model.transcribe(
                    audio_data,
                    fp16=False,
                    language='en'
                )
            )
            
            text = result.get("text", "").strip()
            
            if text:
                logger.info(f"Transcribed: {text}")
                return text
            else:
                logger.warning("No text transcribed")
                return None
                
        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            return None
    
    async def speak(self, text: str, emotional_tone: Optional[str] = None):
        """
        Speak text using Piper TTS.
        
        Args:
            text: Text to speak
            emotional_tone: Optional tone modifier (supportive, excited, neutral)
        """
        try:
            logger.info(f"Speaking: {text[:50]}...")
            
            # Adjust text based on emotional tone
            if emotional_tone == "supportive":
                # Slightly slower, warmer delivery
                rate = self.voice_rate * 0.9
            elif emotional_tone == "excited":
                # Faster, more energetic
                rate = self.voice_rate * 1.1
            else:
                rate = self.voice_rate
            
            # Generate speech with Piper
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                temp_path = temp_audio.name
            
            # Run Piper TTS command
            cmd = [
                'piper',
                '--model', self.piper_model,
                '--config', self.piper_config,
                '--output_file', temp_path
            ]
            
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = process.communicate(input=text.encode())
            
            if process.returncode != 0:
                logger.error(f"Piper TTS error: {stderr.decode()}")
                return
            
            # Play the generated audio
            await self.play_audio_file(temp_path)
            
            # Cleanup
            Path(temp_path).unlink()
            
        except Exception as e:
            logger.error(f"Error in TTS: {e}")
    
    async def play_audio_file(self, filepath: str):
        """Play an audio file."""
        try:
            data, samplerate = sf.read(filepath)
            sd.play(data, samplerate)
            sd.wait()
        except Exception as e:
            logger.error(f"Error playing audio file: {e}")
    
    async def play_sound(self, sound_path: str):
        """Play a short sound effect (acknowledgment, chuckle, etc.)."""
        if Path(sound_path).exists():
            await self.play_audio_file(sound_path)
        else:
            logger.warning(f"Sound file not found: {sound_path}")
    
    async def generate_emotional_sound(self, emotion: str) -> str:
        """
        Generate custom emotional sounds (giggles, sighs, etc.)
        These add personality to Yui's responses.
        
        Args:
            emotion: Type of sound (giggle, sigh, acknowledge)
        
        Returns:
            Path to generated sound file
        """
        sound_map = {
            "giggle": "Hehe!",
            "sigh": "*sigh*",
            "acknowledge": "Mm-hmm!",
            "thinking": "Hmm...",
            "excited": "Wow!"
        }
        
        text = sound_map.get(emotion, "")
        if not text:
            return ""
        
        sound_file = self.sounds_dir / f"{emotion}.wav"
        
        # Generate if doesn't exist
        if not sound_file.exists():
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                temp_path = temp_audio.name
            
            cmd = [
                'piper',
                '--model', self.piper_model,
                '--config', self.piper_config,
                '--output_file', str(sound_file)
            ]
            
            process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            process.communicate(input=text.encode())
        
        return str(sound_file)
    
    def save_audio(self, audio_data: np.ndarray, filepath: str):
        """Save audio data to file."""
        try:
            sf.write(filepath, audio_data, self.sample_rate)
            logger.info(f"Audio saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving audio: {e}")