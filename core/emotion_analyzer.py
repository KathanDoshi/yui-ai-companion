"""
Emotion Analyzer - The Heart
Hybrid Emotional Core that fuses three sources:
1. Vocal tone (Speech Emotion Recognition)
2. Facial expressions (Vision model)
3. Text sentiment (NLP)
"""

import logging
import numpy as np
from typing import Dict, Any, Optional
import librosa
from textblob import TextBlob
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class EmotionAnalyzer:
    """
    Analyzes user emotion from multiple sources and fuses them.
    Implements the Hybrid Emotional Core.
    """
    
    def __init__(self, config: dict):
        self.config = config.get("emotion", {})
        self.fusion_weights = self.config.get("fusion_weights", {
            "vocal": 0.4,
            "facial": 0.3,
            "text": 0.3
        })
        
        # Load SER model if available
        ser_model_path = self.config.get("ser_model_path")
        self.ser_model = self._load_ser_model(ser_model_path)
        
        # Emotion mappings
        self.emotion_map = {
            "angry": {"valence": "negative", "arousal": "high"},
            "sad": {"valence": "negative", "arousal": "low"},
            "happy": {"valence": "positive", "arousal": "high"},
            "neutral": {"valence": "neutral", "arousal": "medium"},
            "fear": {"valence": "negative", "arousal": "high"},
            "disgust": {"valence": "negative", "arousal": "medium"},
            "surprise": {"valence": "neutral", "arousal": "high"}
        }
        
        logger.info("EmotionAnalyzer initialized")
    
    def _load_ser_model(self, model_path: Optional[str]):
        """Load pre-trained Speech Emotion Recognition model."""
        if model_path and Path(model_path).exists():
            try:
                with open(model_path, 'rb') as f:
                    model = pickle.load(f)
                logger.info("SER model loaded successfully")
                return model
            except Exception as e:
                logger.warning(f"Could not load SER model: {e}")
        return None
    
    async def analyze_voice(self, audio_data: np.ndarray) -> Dict[str, Any]:
        """
        Analyze emotional tone from voice using SER.
        
        Args:
            audio_data: Audio signal as numpy array
        
        Returns:
            Dict with emotion classification and confidence
        """
        try:
            # Extract audio features for emotion recognition
            features = self._extract_audio_features(audio_data)
            
            if self.ser_model:
                # Use trained model
                emotion_probs = self.ser_model.predict_proba([features])[0]
                emotion_idx = np.argmax(emotion_probs)
                emotions = ["neutral", "happy", "sad", "angry", "fear"]
                
                emotion = emotions[emotion_idx]
                confidence = emotion_probs[emotion_idx]
            else:
                # Fallback: Rule-based emotion detection from audio features
                emotion, confidence = self._rule_based_emotion_from_audio(features)
            
            return {
                "source": "vocal",
                "emotion": emotion,
                "confidence": float(confidence),
                "valence": self.emotion_map.get(emotion, {}).get("valence", "neutral"),
                "arousal": self.emotion_map.get(emotion, {}).get("arousal", "medium")
            }
            
        except Exception as e:
            logger.error(f"Error analyzing voice emotion: {e}")
            return self._default_emotion_result("vocal")
    
    def _extract_audio_features(self, audio_data: np.ndarray, sr: int = 16000) -> np.ndarray:
        """Extract relevant features from audio for emotion recognition."""
        try:
            # Extract MFCC features
            mfcc = librosa.feature.mfcc(y=audio_data, sr=sr, n_mfcc=13)
            mfcc_mean = np.mean(mfcc, axis=1)
            
            # Extract pitch features
            pitches, magnitudes = librosa.piptrack(y=audio_data, sr=sr)
            pitch_mean = np.mean(pitches[pitches > 0]) if np.any(pitches > 0) else 0
            
            # Extract energy
            energy = np.sum(audio_data ** 2) / len(audio_data)
            
            # Zero crossing rate
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio_data))
            
            # Combine features
            features = np.concatenate([
                mfcc_mean,
                [pitch_mean, energy, zcr]
            ])
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            return np.zeros(16)
    
    def _rule_based_emotion_from_audio(self, features: np.ndarray) -> tuple:
        """
        Simple rule-based emotion detection from audio features.
        Used when no trained model is available.
        """
        # Extract key features
        energy = features[-2] if len(features) > 2 else 0
        zcr = features[-1] if len(features) > 1 else 0
        pitch = features[-3] if len(features) > 3 else 0
        
        # Simple heuristics
        if energy > 0.1 and zcr > 0.1:
            return "angry", 0.6
        elif energy < 0.01:
            return "sad", 0.5
        elif pitch > 200:
            return "happy", 0.55
        else:
            return "neutral", 0.7
    
    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment from text using NLP.
        
        Args:
            text: Transcribed user text
        
        Returns:
            Dict with emotion classification
        """
        try:
            # Use TextBlob for sentiment analysis
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 to 1
            subjectivity = blob.sentiment.subjectivity  # 0 to 1
            
            # Map polarity to emotion
            if polarity > 0.3:
                emotion = "happy"
                confidence = min(polarity * 1.5, 1.0)
            elif polarity < -0.3:
                emotion = "sad"
                confidence = min(abs(polarity) * 1.5, 1.0)
            elif subjectivity > 0.7:
                # High subjectivity might indicate strong emotion
                emotion = "angry" if polarity < 0 else "excited"
                confidence = 0.6
            else:
                emotion = "neutral"
                confidence = 0.8
            
            # Determine valence
            valence = "positive" if polarity > 0 else "negative" if polarity < 0 else "neutral"
            
            return {
                "source": "text",
                "emotion": emotion,
                "confidence": confidence,
                "valence": valence,
                "polarity": polarity,
                "subjectivity": subjectivity
            }
            
        except Exception as e:
            logger.error(f"Error analyzing text sentiment: {e}")
            return self._default_emotion_result("text")
    
    def fuse_emotions(
        self,
        vocal_emotion: Dict[str, Any],
        facial_emotion: Dict[str, Any],
        text_emotion: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Fuse emotion data from three sources using weighted averaging.
        
        Args:
            vocal_emotion: Emotion from voice analysis
            facial_emotion: Emotion from facial expression
            text_emotion: Emotion from text sentiment
        
        Returns:
            Fused emotion result
        """
        try:
            sources = [
                (vocal_emotion, self.fusion_weights["vocal"]),
                (facial_emotion, self.fusion_weights["facial"]),
                (text_emotion, self.fusion_weights["text"])
            ]
            
            # Collect weighted emotion votes
            emotion_scores = {}
            valence_scores = {"positive": 0, "negative": 0, "neutral": 0}
            
            for emotion_data, weight in sources:
                if not emotion_data or emotion_data.get("emotion") == "unknown":
                    continue
                
                emotion = emotion_data.get("emotion", "neutral")
                confidence = emotion_data.get("confidence", 0.5)
                valence = emotion_data.get("valence", "neutral")
                
                # Weight by both source weight and confidence
                score = weight * confidence
                
                emotion_scores[emotion] = emotion_scores.get(emotion, 0) + score
                valence_scores[valence] = valence_scores.get(valence, 0) + score
            
            # Determine final emotion
            if emotion_scores:
                final_emotion = max(emotion_scores, key=emotion_scores.get)
                final_confidence = emotion_scores[final_emotion]
            else:
                final_emotion = "neutral"
                final_confidence = 0.5
            
            # Determine final valence
            final_valence = max(valence_scores, key=valence_scores.get)
            
            # Determine intensity based on confidence
            if final_confidence > 0.7:
                intensity = "high"
            elif final_confidence > 0.4:
                intensity = "moderate"
            else:
                intensity = "low"
            
            result = {
                "emotion": final_emotion,
                "valence": final_valence,
                "confidence": final_confidence,
                "intensity": intensity,
                "sources": {
                    "vocal": vocal_emotion.get("emotion", "unknown"),
                    "facial": facial_emotion.get("emotion", "unknown"),
                    "text": text_emotion.get("emotion", "unknown")
                }
            }
            
            logger.info(f"Fused emotion: {final_emotion} ({final_valence}, {intensity})")
            return result
            
        except Exception as e:
            logger.error(f"Error fusing emotions: {e}")
            return self._default_emotion_result("fused")
    
    def _default_emotion_result(self, source: str) -> Dict[str, Any]:
        """Return default emotion result for error cases."""
        return {
            "source": source,
            "emotion": "neutral",
            "confidence": 0.5,
            "valence": "neutral",
            "arousal": "medium"
        }