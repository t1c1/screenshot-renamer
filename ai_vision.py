#!/usr/bin/env python3
"""
AI Vision Module - Multimodal screenshot analysis
Supports: Ollama (local), OpenAI Vision, Anthropic Claude Vision
Author: t1c1 (Tom Ciszek)
"""

import os
import base64
import json
import requests
from pathlib import Path
from typing import Optional, Dict, Any
from PIL import Image
import io

class VisionAnalyzer:
    """Multimodal vision analysis for screenshots."""

    def __init__(self, provider: str = 'ollama', api_key: Optional[str] = None):
        """
        Initialize vision analyzer.

        Args:
            provider: 'ollama', 'openai', or 'anthropic'
            api_key: API key for OpenAI/Anthropic (not needed for Ollama)
        """
        self.provider = provider.lower()
        self.api_key = api_key

        # Configure endpoints
        self.endpoints = {
            'ollama': 'http://localhost:11434/api/generate',
            'openai': 'https://api.openai.com/v1/chat/completions',
            'anthropic': 'https://api.anthropic.com/v1/messages'
        }

        # Model selection
        self.models = {
            'ollama': 'llava',  # or 'bakllava' for better quality
            'openai': 'gpt-4-vision-preview',
            'anthropic': 'claude-3-opus-20240229'
        }

    def encode_image(self, image_path: Path) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def resize_image_if_needed(self, image_path: Path, max_size: int = 2048) -> bytes:
        """Resize image if it's too large."""
        img = Image.open(image_path)

        # Check if resize is needed
        if max(img.size) > max_size:
            # Calculate new size maintaining aspect ratio
            ratio = max_size / max(img.size)
            new_size = tuple(int(dim * ratio) for dim in img.size)
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        # Convert to bytes
        byte_io = io.BytesIO()
        img.save(byte_io, format='PNG')
        return byte_io.getvalue()

    def analyze_with_ollama(self, image_path: Path, prompt: str) -> Optional[str]:
        """Analyze image using Ollama (local)."""
        try:
            # First check if Ollama is running
            test_response = requests.get('http://localhost:11434/api/tags')
            if test_response.status_code != 200:
                print("⚠️  Ollama not running. Start with: ollama serve")
                return None

            # Encode image
            base64_image = self.encode_image(image_path)

            # Prepare request
            payload = {
                "model": self.models['ollama'],
                "prompt": prompt,
                "images": [base64_image],
                "stream": False
            }

            # Make request
            response = requests.post(
                self.endpoints['ollama'],
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return result.get('response', '').strip()
            else:
                print(f"❌ Ollama error: {response.status_code}")
                return None

        except requests.exceptions.ConnectionError:
            print("⚠️  Ollama not running. Install and start with:")
            print("    brew install ollama")
            print("    ollama pull llava")
            print("    ollama serve")
            return None
        except Exception as e:
            print(f"❌ Ollama error: {e}")
            return None

    def analyze_with_openai(self, image_path: Path, prompt: str) -> Optional[str]:
        """Analyze image using OpenAI Vision."""
        if not self.api_key:
            print("❌ OpenAI API key required. Set OPENAI_API_KEY or pass api_key")
            return None

        try:
            # Encode and potentially resize image
            base64_image = self.encode_image(image_path)

            # Prepare request
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }

            payload = {
                "model": self.models['openai'],
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}",
                                    "detail": "low"  # Use "high" for better quality
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 100
            }

            response = requests.post(
                self.endpoints['openai'],
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            else:
                print(f"❌ OpenAI error: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            print(f"❌ OpenAI error: {e}")
            return None

    def analyze_with_anthropic(self, image_path: Path, prompt: str) -> Optional[str]:
        """Analyze image using Anthropic Claude Vision."""
        if not self.api_key:
            print("❌ Anthropic API key required. Set ANTHROPIC_API_KEY or pass api_key")
            return None

        try:
            # Encode image
            base64_image = self.encode_image(image_path)

            # Prepare request
            headers = {
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01"
            }

            payload = {
                "model": self.models['anthropic'],
                "max_tokens": 100,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": base64_image
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ]
            }

            response = requests.post(
                self.endpoints['anthropic'],
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return result['content'][0]['text'].strip()
            else:
                print(f"❌ Anthropic error: {response.status_code} - {response.text}")
                return None

        except Exception as e:
            print(f"❌ Anthropic error: {e}")
            return None

    def analyze_screenshot(self, image_path: Path, custom_prompt: Optional[str] = None) -> Optional[str]:
        """
        Analyze a screenshot and return a descriptive filename.

        Args:
            image_path: Path to the screenshot
            custom_prompt: Optional custom prompt for analysis

        Returns:
            Suggested filename description or None if analysis fails
        """
        # Default prompt optimized for filename generation
        prompt = custom_prompt or """Analyze this screenshot and provide a brief, descriptive filename (2-4 words max).
Focus on the main content or application shown. Return ONLY the filename suggestion, no explanation.
Examples: 'slack-conversation', 'code-review', 'email-draft', 'meeting-notes', 'terminal-output'"""

        # Try the selected provider
        if self.provider == 'ollama':
            description = self.analyze_with_ollama(image_path, prompt)
        elif self.provider == 'openai':
            description = self.analyze_with_openai(image_path, prompt)
        elif self.provider == 'anthropic':
            description = self.analyze_with_anthropic(image_path, prompt)
        else:
            print(f"❌ Unknown provider: {self.provider}")
            return None

        # Clean up the description for filename use
        if description:
            # Remove quotes, periods, special chars
            description = description.strip('"\'.,!?')
            # Convert spaces to hyphens
            description = description.replace(' ', '-').replace('_', '-')
            # Lowercase and limit length
            description = description.lower()[:50]
            # Remove multiple hyphens
            description = '-'.join(filter(None, description.split('-')))

            return description

        return None

def load_api_config() -> Dict[str, Any]:
    """Load API configuration from ~/.screenshot-renamer/api_config.json."""
    config_path = Path.home() / '.screenshot-renamer' / 'api_config.json'

    default_config = {
        'provider': 'ollama',  # Default to local Ollama
        'openai_api_key': os.getenv('OPENAI_API_KEY', ''),
        'anthropic_api_key': os.getenv('ANTHROPIC_API_KEY', ''),
        'ollama_model': 'llava',
        'ai_enabled': False,
        'ai_fallback': True  # Fallback to non-AI naming if AI fails
    }

    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except:
            pass

    return default_config

def save_api_config(config: Dict[str, Any]):
    """Save API configuration."""
    config_dir = Path.home() / '.screenshot-renamer'
    config_dir.mkdir(exist_ok=True)

    config_path = config_dir / 'api_config.json'
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)

    print(f"💾 API config saved to {config_path}")

def test_vision_providers():
    """Test all available vision providers."""
    print("🔍 Testing Vision Providers...")
    print("=" * 40)

    config = load_api_config()
    test_image = Path(__file__).parent / 'test_screenshot.png'

    # Create a test image if it doesn't exist
    if not test_image.exists():
        print("📸 Creating test image...")
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)
        draw.text((50, 50), "Test Screenshot\nVision AI Test", fill='black')
        img.save(test_image)

    # Test each provider
    providers = ['ollama', 'openai', 'anthropic']

    for provider in providers:
        print(f"\n🧪 Testing {provider.upper()}...")

        # Get API key if needed
        api_key = None
        if provider == 'openai':
            api_key = config.get('openai_api_key')
        elif provider == 'anthropic':
            api_key = config.get('anthropic_api_key')

        # Create analyzer and test
        analyzer = VisionAnalyzer(provider=provider, api_key=api_key)
        result = analyzer.analyze_screenshot(test_image)

        if result:
            print(f"✅ {provider.upper()} works! Result: {result}")
        else:
            print(f"❌ {provider.upper()} not configured or failed")

    print("\n" + "=" * 40)
    print("💡 Configure API keys in ~/.screenshot-renamer/api_config.json")

if __name__ == '__main__':
    # Run tests if executed directly
    test_vision_providers()