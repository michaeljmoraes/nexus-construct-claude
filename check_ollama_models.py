#!/usr/bin/env python
"""Check available Ollama models."""
import requests
import json

try:
    resp = requests.get("http://localhost:11434/api/tags", timeout=5)
    data = resp.json()
    print("Available Ollama models:")
    for model in data.get("models", []):
        print(f"  - {model['name']}")
except Exception as e:
    print(f"Error: {e}")
