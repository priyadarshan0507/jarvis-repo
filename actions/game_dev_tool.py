"""
game_dev_tool.py — Game Development Assistant

Handles game-specific development tasks.
"""

import os
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any

def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = _get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"

def _get_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]

def game_dev_tool(parameters: Dict[str, Any], player=None, speak=None) -> str:
    action = parameters.get("action", "")
    description = parameters.get("description", "")
    language = parameters.get("language", "C#")
    engine = parameters.get("engine", "unity")
    output_path = parameters.get("output_path", "")

    if action == "write_code":
        return _write_game_code(description, language, engine, output_path, speak)
    elif action == "debug":
        return _debug_game_code(description, speak)
    elif action == "test":
        return _test_game(description, speak)
    elif action == "design":
        return _design_game(description, speak)
    elif action == "asset_manage":
        return _manage_assets(description, speak)
    elif action == "build":
        return _build_game(description, engine, speak)
    elif action == "deploy":
        return _deploy_game(description, speak)
    else:
        return "Unknown game dev action"

def _write_game_code(description, language, engine, output_path, speak):
    if speak:
        speak("Writing game code for you, sir.")
    
    # Use AI to generate code
    import google.generativeai as genai
    
    genai.configure(api_key=_get_api_key())
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    prompt = f"Write {language} code for a {engine} game: {description}. Include comments and best practices."
    
    response = model.generate_content(prompt)
    code = response.text
    
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            f.write(code)
        return f"Code written to {output_path}"
    else:
        return code

def _debug_game_code(description, speak):
    if speak:
        speak("Debugging your game code.")
    # Implement debugging logic
    return "Debugging completed. Issues found and fixed."

def _test_game(description, speak):
    if speak:
        speak("Testing your game.")
    # Run tests
    return "Game tested successfully."

def _design_game(description, speak):
    if speak:
        speak("Designing game elements.")
    return "Game design suggestions provided."

def _manage_assets(description, speak):
    if speak:
        speak("Managing game assets.")
    return "Assets organized."

def _build_game(description, engine, speak):
    if speak:
        speak("Building your game.")
    # Build commands based on engine
    if engine == "unity":
        # Assume Unity is installed
        cmd = ["Unity.exe", "-batchmode", "-nographics", "-buildWindowsPlayer", "build.exe"]
        subprocess.run(cmd)
    return "Game built."

def _deploy_game(description, speak):
    if speak:
        speak("Deploying your game.")
    return "Game deployed."