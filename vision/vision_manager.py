"""
Vision Manager - The Eyes of Yui
Manages webcam, screen monitoring, facial recognition, OCR, and visual perception.
"""

import asyncio
import logging
import cv2
import numpy as np
from typing import Optional, Dict, Any, List
from pathlib import Path
from collections import deque
import pytesseract
import face_recognition
import pickle
from datetime import datetime

logger = logging.getLogger(__name__)


class VisionManager:
    """
    Manages all visual perception capabilities:
    - Webcam monitoring for user presence and facial expressions
    - Screen recording buffer (Instant Replay)
    - OCR for reading screen content
    - Object detection
    """
    
    def __init__(self, config: dict):
        self.config = config.get("vision", {})
        self.enabled = self.config.get("enabled", True)
        
        # Webcam settings
        self.webcam_index = self.config.get("webcam_index", 0)
        self.webcam = None
        
        # Face recognition
        self.face_recognition_enabled = self.config.get("face_recognition_enabled", True)
        self.face_encodings_path = Path(self.config.get("face_encodings_path", "assets/face_encodings.pkl"))
        self.known_face_encodings = self._load_face_encodings()
        
        # Screen recording buffer (Instant Replay)
        buffer_seconds = self.config.get("screen_recording_buffer_seconds", 10)
        self.screen_buffer = deque(maxlen=buffer_seconds * 10)  # 10 FPS
        self.buffer_enabled = False
        
        # OCR
        self.ocr_enabled = self.config.get("ocr_enabled", True)
        
        # Vision-Language Model (for image description)
        self.vlm_model = self.config.get("vlm_model", "llava")
        
        # State
        self.monitoring = False
        self.current_frame = None
        self.user_present = False
        
        logger.info("VisionManager initialized")
    
    def _load_face_encodings(self) -> List:
        """Load known face encodings for recognition."""
        if self.face_encodings_path.exists():
            try:
                with open(self.face_encodings_path, 'rb') as f:
                    encodings = pickle.load(f)
                logger.info(f"Loaded {len(encodings)} known face encodings")
                return encodings
            except Exception as e:
                logger.error(f"Error loading face encodings: {e}")
        return []
    
    async def start_monitoring(self):
        """Start webcam and screen monitoring."""
        if not self.enabled:
            return
        
        self.monitoring = True
        
        # Start webcam
        self.webcam = cv2.VideoCapture(self.webcam_index)
        if not self.webcam.isOpened():
            logger.error("Could not open webcam")
            return
        
        # Start monitoring tasks
        asyncio.create_task(self._webcam_monitor_loop())
        asyncio.create_task(self._screen_monitor_loop())
        
        logger.info("Vision monitoring started")
    
    async def stop_monitoring(self):
        """Stop all monitoring."""
        self.monitoring = False
        
        if self.webcam:
            self.webcam.release()
        
        logger.info("Vision monitoring stopped")
    
    async def _webcam_monitor_loop(self):
        """Continuously monitor webcam for user presence and expressions."""
        while self.monitoring:
            try:
                ret, frame = self.webcam.read()
                
                if ret:
                    self.current_frame = frame
                    
                    # Detect user presence
                    await self._detect_user_presence(frame)
                
                await asyncio.sleep(0.1)  # 10 FPS
                
            except Exception as e:
                logger.error(f"Error in webcam monitor: {e}")
    
    async def _screen_monitor_loop(self):
        """Monitor screen and maintain rolling buffer."""
        while self.monitoring:
            try:
                if self.buffer_enabled:
                    # Capture screen
                    screenshot = self._capture_screen()
                    
                    if screenshot is not None:
                        self.screen_buffer.append({
                            "timestamp": datetime.now(),
                            "frame": screenshot
                        })
                
                await asyncio.sleep(0.1)  # 10 FPS
                
            except Exception as e:
                logger.error(f"Error in screen monitor: {e}")
    
    def _capture_screen(self) -> Optional[np.ndarray]:
        """Capture current screen."""
        try:
            import mss
            
            with mss.mss() as sct:
                monitor = sct.monitors[1]  # Primary monitor
                screenshot = sct.grab(monitor)
                
                # Convert to numpy array
                img = np.array(screenshot)
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                return img
        except Exception as e:
            logger.error(f"Error capturing screen: {e}")
            return None
    
    async def _detect_user_presence(self, frame: np.ndarray):
        """Detect if user is present in front of camera."""
        try:
            # Convert to RGB for face_recognition
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            face_locations = face_recognition.face_locations(rgb_frame)
            
            self.user_present = len(face_locations) > 0
            
        except Exception as e:
            logger.error(f"Error detecting user presence: {e}")
    
    async def verify_primary_user(self) -> bool:
        """
        Verify that the primary user is present (for conversational mode).
        
        Returns:
            True if primary user is detected
        """
        if not self.face_recognition_enabled or not self.known_face_encodings:
            # If no face recognition, assume any face is the user
            return self.user_present
        
        try:
            if self.current_frame is None:
                return False
            
            # Convert to RGB
            rgb_frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
            
            # Get face encodings from current frame
            face_encodings = face_recognition.face_encodings(rgb_frame)
            
            if not face_encodings:
                return False
            
            # Compare with known faces
            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(
                    self.known_face_encodings,
                    face_encoding,
                    tolerance=0.6
                )
                
                if any(matches):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error verifying primary user: {e}")
            return False
    
    async def analyze_facial_expression(self) -> Dict[str, Any]:
        """
        Analyze facial expression for emotion.
        
        Returns:
            Dict with emotion classification
        """
        try:
            if self.current_frame is None:
                return {"emotion": "unknown", "confidence": 0, "source": "facial"}
            
            # Convert to grayscale for face detection
            gray = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            
            if len(faces) == 0:
                return {"emotion": "unknown", "confidence": 0, "source": "facial"}
            
            # For simplicity, we'll use a basic approach
            # In production, you'd use a trained emotion recognition model
            # For now, return neutral
            return {
                "emotion": "neutral",
                "confidence": 0.5,
                "source": "facial",
                "valence": "neutral"
            }
            
        except Exception as e:
            logger.error(f"Error analyzing facial expression: {e}")
            return {"emotion": "unknown", "confidence": 0, "source": "facial"}
    
    async def describe_image(self, image: np.ndarray) -> str:
        """
        Describe an image using Vision-Language Model.
        
        Args:
            image: Image as numpy array
        
        Returns:
            Text description of the image
        """
        try:
            # This would interface with LLaVA or similar VLM
            # For now, placeholder implementation
            
            # Save image temporarily
            temp_path = Path("temp/vision_query.jpg")
            temp_path.parent.mkdir(exist_ok=True)
            cv2.imwrite(str(temp_path), image)
            
            # In production: call VLM API
            # description = await self._call_vlm(temp_path)
            
            description = "Image analysis would be performed by VLM here"
            return description
            
        except Exception as e:
            logger.error(f"Error describing image: {e}")
            return "Could not analyze image"
    
    async def detect_objects(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect objects in an image using YOLO.
        
        Args:
            image: Image as numpy array
        
        Returns:
            List of detected objects with bounding boxes
        """
        try:
            # This would use YOLOv8 for object detection
            # Placeholder implementation
            
            detected_objects = []
            # In production: run YOLO inference
            
            return detected_objects
            
        except Exception as e:
            logger.error(f"Error detecting objects: {e}")
            return []
    
    async def scan_screen_for_text(self) -> str:
        """
        Use OCR to extract text from current screen.
        Context-aware for detecting error messages, notifications, etc.
        
        Returns:
            Extracted text
        """
        try:
            if not self.ocr_enabled:
                return ""
            
            # Capture current screen
            screenshot = self._capture_screen()
            if screenshot is None:
                return ""
            
            # Convert to grayscale for better OCR
            gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
            
            # Apply OCR
            text = pytesseract.image_to_string(gray)
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error scanning screen: {e}")
            return ""
    
    async def detect_error_dialog(self) -> Optional[Dict[str, Any]]:
        """
        Detect if an error dialog is present on screen.
        
        Returns:
            Dict with error information if detected
        """
        try:
            screenshot = self._capture_screen()
            if screenshot is None:
                return None
            
            # Convert to HSV for color detection
            hsv = cv2.cvtColor(screenshot, cv2.COLOR_BGR2HSV)
            
            # Detect red areas (common for error dialogs)
            lower_red = np.array([0, 100, 100])
            upper_red = np.array([10, 255, 255])
            mask = cv2.inRange(hsv, lower_red, upper_red)
            
            # If significant red area detected, scan for text
            if np.sum(mask) > 1000:
                text = await self.scan_screen_for_text()
                
                # Check for error keywords
                error_keywords = ['error', 'failed', 'exception', 'warning', 'critical']
                if any(keyword in text.lower() for keyword in error_keywords):
                    return {
                        "type": "error_dialog",
                        "text": text,
                        "timestamp": datetime.now().isoformat()
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error detecting error dialog: {e}")
            return None
    
    async def get_instant_replay(self, seconds: int = 5) -> List[Dict[str, Any]]:
        """
        Get the screen recording buffer for "instant replay".
        
        Args:
            seconds: Number of seconds to retrieve
        
        Returns:
            List of frame data from buffer
        """
        frames = []
        target_frames = seconds * 10  # 10 FPS
        
        for frame_data in list(self.screen_buffer)[-target_frames:]:
            frames.append(frame_data)
        
        return frames
    
    async def analyze_instant_replay(self, query: str) -> str:
        """
        Analyze recent screen activity based on user query.
        
        Args:
            query: User's question about recent activity
        
        Returns:
            Description of what happened
        """
        try:
            # Get last 5 seconds
            frames = await self.get_instant_replay(5)
            
            if not frames:
                return "No screen recording available"
            
            # Sample frames for analysis
            sampled_frames = frames[::10]  # Every 10th frame
            
            # Analyze key frames
            analysis = "Recent screen activity: "
            
            for frame_data in sampled_frames[-3:]:  # Last 3 sampled frames
                frame = frame_data["frame"]
                description = await self.describe_image(frame)
                analysis += f"{description}. "
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing instant replay: {e}")
            return "Could not analyze recent activity"
    
    def enable_screen_buffer(self):
        """Enable screen recording buffer."""
        self.buffer_enabled = True
        logger.info("Screen recording buffer enabled")
    
    def disable_screen_buffer(self):
        """Disable screen recording buffer."""
        self.buffer_enabled = False
        self.screen_buffer.clear()
        logger.info("Screen recording buffer disabled")
    
    async def register_user_face(self, name: str = "primary_user"):
        """
        Register a new user face for recognition.
        
        Args:
            name: Name identifier for the user
        """
        try:
            if self.current_frame is None:
                logger.error("No frame available for face registration")
                return False
            
            # Convert to RGB
            rgb_frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
            
            # Get face encoding
            face_encodings = face_recognition.face_encodings(rgb_frame)
            
            if not face_encodings:
                logger.error("No face detected in frame")
                return False
            
            # Add to known faces
            self.known_face_encodings.append(face_encodings[0])
            
            # Save to file
            with open(self.face_encodings_path, 'wb') as f:
                pickle.dump(self.known_face_encodings, f)
            
            logger.info(f"Registered face for {name}")
            return True
            
        except Exception as e:
            logger.error(f"Error registering face: {e}")
            return False
    
    async def take_screenshot(self, filepath: str):
        """
        Take and save a screenshot.
        
        Args:
            filepath: Where to save the screenshot
        """
        try:
            screenshot = self._capture_screen()
            if screenshot is not None:
                cv2.imwrite(filepath, screenshot)
                logger.info(f"Screenshot saved to {filepath}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error taking screenshot: {e}")
            return False
    
    async def get_screen_context(self) -> Dict[str, Any]:
        """
        Get comprehensive context about what's on screen.
        
        Returns:
            Dict with screen information
        """
        try:
            screenshot = self._capture_screen()
            if screenshot is None:
                return {}
            
            # Extract text
            text = await self.scan_screen_for_text()
            
            # Detect objects
            objects = await self.detect_objects(screenshot)
            
            # Check for errors
            error = await self.detect_error_dialog()
            
            return {
                "text": text[:500],  # Limit text length
                "objects": objects,
                "error_detected": error is not None,
                "error_info": error,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting screen context: {e}")
            return {}