#!/usr/bin/env python3
"""
AI Setup Script - Configure vision providers
Author: t1c1 (Tom Ciszek)
"""

import json
import sys
from pathlib import Path
from getpass import getpass

def setup_ai():
    """Interactive AI setup wizard."""
    print("🤖 Screenshot Renamer AI Setup")
    print("=" * 40)
    print("\nThis wizard will help you configure AI vision providers")
    print("for automatic screenshot description.\n")

    config_dir = Path.home() / '.screenshot-renamer'
    config_dir.mkdir(exist_ok=True)
    config_path = config_dir / 'api_config.json'

    # Load existing config or defaults
    config = {
        'provider': 'ollama',
        'openai_api_key': '',
        'anthropic_api_key': '',
        'ollama_model': 'llava',
        'ai_enabled': False,
        'ai_fallback': True
    }

    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                existing = json.load(f)
                config.update(existing)
        except:
            pass

    # Choose provider
    print("Available AI Providers:")
    print("1. Ollama (local, free, private)")
    print("2. OpenAI (cloud, paid, GPT-4 Vision)")
    print("3. Anthropic (cloud, paid, Claude Vision)")
    print()

    choice = input("Select provider [1-3] (default: 1): ").strip() or '1'

    if choice == '1':
        config['provider'] = 'ollama'
        print("\n🦙 Ollama selected (local inference)")
        print("\nTo use Ollama, you need to:")
        print("1. Install: brew install ollama")
        print("2. Pull model: ollama pull llava")
        print("3. Start server: ollama serve")

        model = input("\nOllama model [llava/bakllava] (default: llava): ").strip()
        config['ollama_model'] = model or 'llava'

    elif choice == '2':
        config['provider'] = 'openai'
        print("\n🎨 OpenAI selected (GPT-4 Vision)")
        print("\nYou need an OpenAI API key from: https://platform.openai.com/api-keys")

        if config.get('openai_api_key'):
            update = input(f"API key already set. Update? (y/N): ").lower() == 'y'
            if update:
                key = getpass("Enter OpenAI API key: ").strip()
                if key:
                    config['openai_api_key'] = key
        else:
            key = getpass("Enter OpenAI API key: ").strip()
            if key:
                config['openai_api_key'] = key
            else:
                print("⚠️  No API key provided, AI features won't work")

    elif choice == '3':
        config['provider'] = 'anthropic'
        print("\n🔮 Anthropic selected (Claude Vision)")
        print("\nYou need an Anthropic API key from: https://console.anthropic.com/")

        if config.get('anthropic_api_key'):
            update = input(f"API key already set. Update? (y/N): ").lower() == 'y'
            if update:
                key = getpass("Enter Anthropic API key: ").strip()
                if key:
                    config['anthropic_api_key'] = key
        else:
            key = getpass("Enter Anthropic API key: ").strip()
            if key:
                config['anthropic_api_key'] = key
            else:
                print("⚠️  No API key provided, AI features won't work")

    # Enable AI?
    enable = input("\nEnable AI vision analysis? (Y/n): ").strip().lower()
    config['ai_enabled'] = enable != 'n'

    # Fallback behavior
    fallback = input("Fallback to standard naming if AI fails? (Y/n): ").strip().lower()
    config['ai_fallback'] = fallback != 'n'

    # Save config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)

    print(f"\n✅ Configuration saved to: {config_path}")
    print("\n📊 Current Settings:")
    print(f"   Provider: {config['provider']}")
    print(f"   AI Enabled: {config['ai_enabled']}")
    print(f"   Fallback: {config['ai_fallback']}")

    if config['ai_enabled']:
        print("\n✨ AI vision is now enabled!")
        print("   Screenshots will be automatically analyzed for descriptions")
        print("\nTest with:")
        print("   ./screenshot_renamer.py screenshot.png --ai")

    # Test the configuration
    test = input("\n🧪 Test AI configuration now? (y/N): ").strip().lower()
    if test == 'y':
        print("\nTesting AI provider...")
        try:
            from ai_vision import test_vision_providers
            test_vision_providers()
        except Exception as e:
            print(f"❌ Test failed: {e}")
            print("Make sure you've installed requirements: pip install -r requirements.txt")

if __name__ == '__main__':
    setup_ai()