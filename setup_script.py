"""
Yui Setup Script
Helps with initial setup and configuration.
"""

import os
import json
import sys
from pathlib import Path
import subprocess


def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def check_python_version():
    """Check if Python version is adequate."""
    if sys.version_info < (3, 10):
        print("❌ Python 3.10 or higher is required!")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✓ Python version: {sys.version.split()[0]}")
    return True


def create_directories():
    """Create necessary directories."""
    print_header("Creating Directory Structure")
    
    directories = [
        "core",
        "vision",
        "skills",
        "assets/models/piper",
        "assets/models/emotion",
        "assets/models/wake_word",
        "assets",
        "sounds",
        "data",
        "logs",
        "screenshots",
        "temp"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created: {directory}/")
    
    # Create __init__.py files for packages
    for package in ["core", "vision", "skills"]:
        init_file = Path(package) / "__init__.py"
        init_file.touch()
    
    print("\n✓ All directories created successfully!")


def check_ollama():
    """Check if Ollama is installed and running."""
    print_header("Checking Ollama Installation")
    
    try:
        result = subprocess.run(
            ["ollama", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            print("✓ Ollama is installed")
            
            # Check if llama3 model is available
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if "llama3" in result.stdout:
                print("✓ Llama3 model is available")
            else:
                print("⚠ Llama3 model not found")
                print("  Run: ollama pull llama3")
            
            return True
        else:
            print("❌ Ollama not working properly")
            return False
            
    except FileNotFoundError:
        print("❌ Ollama is not installed")
        print("   Download from: https://ollama.ai")
        return False
    except subprocess.TimeoutExpired:
        print("⚠ Ollama check timed out")
        return False


def setup_config():
    """Create config.json from template if it doesn't exist."""
    print_header("Setting Up Configuration")
    
    config_path = Path("config.json")
    template_path = Path("config.template.json")
    
    if config_path.exists():
        print("⚠ config.json already exists")
        response = input("  Overwrite? (y/n): ").lower()
        if response != 'y':
            print("  Keeping existing config.json")
            return
    
    if not template_path.exists():
        print("❌ config.template.json not found!")
        return
    
    # Copy template to config
    with open(template_path, 'r') as f:
        config = json.load(f)
    
    # Interactive configuration
    print("\nLet's configure Yui...")
    
    user_name = input("Your name [Kathan]: ").strip() or "Kathan"
    config["user_name"] = user_name
    
    city = input("Your city [Ahmedabad]: ").strip() or "Ahmedabad"
    config["user_location"]["city"] = city
    
    print("\n⚠ API Keys (press Enter to skip):")
    
    weather_key = input("OpenWeatherMap API key: ").strip()
    if weather_key:
        config["skills"]["web_integration"]["weather_api_key"] = weather_key
    
    news_key = input("NewsAPI key: ").strip()
    if news_key:
        config["skills"]["web_integration"]["news_api_key"] = news_key
    
    # Save config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print("\n✓ Configuration saved to config.json")
    print("  You can edit this file later to add more settings.")


def check_dependencies():
    """Check if key dependencies are available."""
    print_header("Checking Dependencies")
    
    required = [
        ("whisper", "OpenAI Whisper"),
        ("cv2", "OpenCV"),
        ("sounddevice", "SoundDevice"),
        ("pyautogui", "PyAutoGUI"),
        ("face_recognition", "Face Recognition"),
        ("pytesseract", "Tesseract OCR binding")
    ]
    
    missing = []
    
    for module, name in required:
        try:
            __import__(module)
            print(f"✓ {name}")
        except ImportError:
            print(f"❌ {name} - not installed")
            missing.append(name)
    
    if missing:
        print(f"\n⚠ Missing {len(missing)} dependencies")
        print("  Install with: pip install -r requirements.txt")
        return False
    else:
        print("\n✓ All Python dependencies are installed!")
        return True


def download_instructions():
    """Print instructions for manual downloads."""
    print_header("Additional Setup Required")
    
    print("📥 Please download the following manually:\n")
    
    print("1. Piper TTS Voice Model:")
    print("   URL: https://github.com/rhasspy/piper/releases")
    print("   Download: en_US-lessac-medium.onnx + .json config")
    print("   Place in: assets/models/piper/\n")
    
    print("2. Tesseract OCR:")
    print("   Windows: https://github.com/UB-Mannheim/tesseract/wiki")
    print("   Linux: sudo apt install tesseract-ocr")
    print("   macOS: brew install tesseract\n")
    
    print("3. Optional - Wake Word Model:")
    print("   You can train a custom wake word model")
    print("   Place in: assets/models/wake_word/\n")


def main():
    """Main setup routine."""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║              Yui AI Companion Setup                      ║
    ║           Next-Generation Desktop Assistant              ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    # Run setup steps
    if not check_python_version():
        print("\n❌ Setup cannot continue. Please upgrade Python.")
        return
    
    create_directories()
    setup_config()
    check_ollama()
    check_dependencies()
    download_instructions()
    
    # Final message
    print_header("Setup Complete!")
    print("Next steps:")
    print("  1. Install missing dependencies (if any)")
    print("  2. Download Piper voice model")
    print("  3. Install Tesseract OCR")
    print("  4. Run: python main.py")
    print("\n🌸 Yui will be ready to assist you!")
    print("\nFor help, see README.md")
    print("\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user.")
    except Exception as e:
        print(f"\n❌ Setup error: {e}")
        import traceback
        traceback.print_exc()
