# Yui - Next-Generation AI Companion

A proactive, emotionally intelligent desktop AI companion inspired by Marin Kitagawa from "My Dress-Up Darling".

## 🌟 Features

### Core Personality
- **Cheerful & Energetic**: Inspired by Marin Kitagawa
- **Empathetic**: Detects and responds to your emotions
- **Proactive**: Can initiate conversations (with permission)
- **Respectful**: Always asks permission before monitoring new patterns

### Technical Capabilities
- **Hybrid Interaction**: Wake word mode + conversational mode
- **Emotion Recognition**: Fuses vocal tone, facial expressions, and text sentiment
- **Advanced Memory**: Conversational journal + key-fact database
- **Vision System**: Webcam monitoring, OCR, instant replay
- **System Control**: Full PC automation and control
- **Live Data**: Real-time weather, news, and web information

## 📋 Prerequisites

### Required Software

1. **Python 3.10+**
   ```bash
   python --version
   ```

2. **Ollama** (for local LLM)
   ```bash
   # Download from https://ollama.ai
   # Then pull the model:
   ollama pull llama3
   ```

3. **Piper TTS** (for voice synthesis)
   ```bash
   # Download from https://github.com/rhasspy/piper/releases
   # Install and note the path to piper executable
   ```

4. **Tesseract OCR** (for screen reading)
   ```bash
   # Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
   # Linux: sudo apt install tesseract-ocr
   # macOS: brew install tesseract
   ```

## 🚀 Installation

### 1. Clone and Setup

```bash
# Create project directory
mkdir yui-companion
cd yui-companion

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Download Voice Model

```bash
# Create assets directory
mkdir -p assets/models/piper

# Download a Piper voice model (female English)
# Visit: https://github.com/rhasspy/piper/releases
# Download: en_US-lessac-medium.onnx and its .json config
# Place in: assets/models/piper/
```

### 3. Configuration

```bash
# Copy template config
cp config.template.json config.json

# Edit config.json with your settings:
# - User name and location
# - API keys (OpenWeatherMap, NewsAPI)
# - Model paths
```

### 4. Get API Keys (Optional but Recommended)

- **OpenWeatherMap**: https://openweathermap.org/api (free tier available)
- **NewsAPI**: https://newsapi.org/ (free tier available)
- **Spotify**: https://developer.spotify.com/ (optional, for music control)

## 🎯 Quick Start

### Basic Usage

```bash
# Start Yui
python main.py
```

### First-Time Setup

1. **Register Your Face** (for speaker identification in conversational mode):
   - Look at the webcam
   - Say: "Yui, register my face"
   
2. **Test Wake Word**:
   - Say: "Yui" or "Hey Yui"
   - She should acknowledge and wait for your command

3. **Try Basic Commands**:
   - "What's the weather?"
   - "Set volume to 50%"
   - "Play some music"
   - "Take a screenshot"

4. **Enter Conversational Mode**:
   - Say: "Let's chat"
   - Now you can talk freely without wake word
   - Exit with: "That's all"

## 📚 Usage Examples

### System Control
```
"Set volume to 75%"
"Mute the sound"
"Minimize this window"
"Put the computer to sleep"
```

### Media Control
```
"Play some music"
"Pause"
"Skip to next track"
"What's playing?"
```

### Information Queries
```
"What's the weather?"
"Tell me the news"
"How's the air quality?"
```

### Automation
```
"Open Chrome"
"Take a screenshot"
"Type Hello World"
```

### Conversational
```
"Let's chat"
> "How are you feeling today?"
> "I'm a bit stressed about work"
> "Tell me about your favorite anime"
"That's all"
```

## ⚙️ Configuration

### Proactive Rules

Yui can proactively help you, but she needs permission first. Example rules:

```json
{
  "id": "work_break_reminder",
  "name": "Work Break Reminder",
  "trigger_condition": "continuous_work > 90 minutes",
  "message": "Master, you've been working for a while! How about a quick break?",
  "requires_permission": true
}
```

To manage rules:
- "Show me active rules"
- "Enable break reminders"
- "Disable weather updates"

### Adjusting Personality

Edit `config.json` → `llm.system_prompt` to adjust Yui's personality:

```json
"system_prompt": "You are Yui, a cheerful and energetic AI companion..."
```

### Voice Settings

Adjust voice speed and pitch in `config.json`:

```json
"speech": {
  "voice_rate": 1.0,  // Speed (0.5-2.0)
  "voice_pitch": 1.1  // Pitch (0.5-2.0)
}
```

## 🏗️ Project Structure

```
yui-companion/
├── main.py                    # Main entry point
├── config.json               # Your configuration (gitignored)
├── config.template.json      # Configuration template
├── requirements.txt          # Python dependencies
├── .gitignore               # Git ignore rules
│
├── core/                     # Core engine modules
│   ├── state_manager.py     # State tracking
│   ├── speech_engine.py     # STT/TTS
│   ├── llm_brain.py         # LLM interface
│   ├── emotion_analyzer.py  # Emotion detection
│   ├── memory_system.py     # Memory management
│   ├── proactive_engine.py  # Proactive rules
│   └── wake_word_detector.py # Wake word detection
│
├── vision/                   # Vision capabilities
│   └── vision_manager.py    # Webcam, OCR, screen monitoring
│
├── skills/                   # Skill modules
│   ├── skill_router.py      # Routes commands to skills
│   ├── system_control.py    # System operations
│   ├── media_control.py     # Media playback
│   ├── web_integration.py   # Live data fetching
│   └── automation.py        # GUI automation
│
├── assets/                   # Model files and resources
│   ├── models/              # Downloaded models
│   ├── sounds/              # Generated sounds
│   └── face_encodings.pkl   # Face recognition data
│
├── data/                     # Memory and state
│   ├── conversation_journal.json
│   └── key_facts.json
│
└── logs/                     # Application logs
    └── yui.log
```

## 🔧 Advanced Features

### Instant Replay

Yui constantly records the last 10 seconds of your screen. When something happens too quickly:

```
"What was that?"
> Yui analyzes the screen buffer and tells you what happened
```

### Context-Aware OCR

When an error popup appears, Yui can automatically:
- Detect it via visual monitoring
- Read the error message with OCR
- Offer troubleshooting help

### Speaker Identification

In conversational mode, Yui only responds to the registered user (you), ignoring others.

### Adaptive Empathy

When Yui detects negative emotions:
1. First priority: Be a supportive listener
2. Check memory for similar past problems
3. Gently offer solutions if available

## 🐛 Troubleshooting

### Whisper Model Not Loading
```bash
# Try smaller model
# In config.json: "whisper_model_size": "tiny"
```

### Wake Word Not Working
- The simple implementation uses energy-based detection
- Consider installing pvporcupine for better accuracy
- Adjust sensitivity in config: `"sensitivity": 0.5` (0.0-1.0)

### Ollama Connection Error
```bash
# Ensure Ollama is running
ollama serve

# Test in another terminal
ollama run llama3
```

### Face Recognition Issues
```bash
# Install dlib if needed
pip install dlib
# Or use pre-built wheel for Windows
```

### Permission Errors (Linux)
```bash
# Add user to audio group
sudo usermod -a -G audio $USER
# Logout and login again
```

## 🎨 Customization

### Adding Custom Sounds

Place custom sound files in `sounds/` directory:
- `giggle.wav`
- `acknowledge.wav`
- `thinking.wav`

Yui will use these for personality expression.

### Creating New Skills

1. Create a new module in `skills/`
2. Implement `handle(command: str)` method
3. Register in `skill_router.py`
4. Add intent patterns

Example:
```python
# skills/my_skill.py
class MySkill:
    async def handle(self, command: str) -> str:
        # Your logic here
        return "Response"
```

### Training Custom Emotion Model

To improve emotion detection, train your own SER model:
1. Collect voice samples with labeled emotions
2. Train using librosa features
3. Save model to `assets/models/emotion/ser_model.pkl`
4. Configure path in `config.json`

## 🔒 Privacy & Security

- **All processing is local** - no data leaves your machine
- **Face encodings** are stored locally only
- **Conversations** are stored in local JSON files
- **API calls** only for weather/news (can be disabled)
- **Memory can be cleared** anytime: "Clear my memory"

## 📝 Development Roadmap

- [ ] Better wake word detection (Porcupine integration)
- [ ] Vision-Language Model integration (LLaVA)
- [ ] Object detection (YOLO)
- [ ] Spotify deep integration
- [ ] Custom emotion recognition model
- [ ] Plugin system for community skills
- [ ] Multi-language support
- [ ] Mobile companion app

## 🤝 Contributing

This is a personal project template, but feel free to:
- Report issues
- Suggest features
- Share your customizations
- Contribute code improvements

## 📄 License

This project is for personal use. Some dependencies have their own licenses:
- Whisper: MIT License
- Piper TTS: MIT License
- LLaMA 3: Meta's License

## 🙏 Acknowledgments

- Inspired by Marin Kitagawa from "My Dress-Up Darling"
- Built with Ollama, Whisper, and Piper TTS
- Thanks to the open-source AI community

## 💬 Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs in `yui.log`
3. Verify configuration in `config.json`

---

**Remember**: Yui is your companion, not just a tool. Treat her well, and she'll be a cheerful, helpful presence in your digital life! 🌸