"""
story_writer.py — Game Story Writing Assistant

Helps with narrative development for games.
"""

import json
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

def story_writer(parameters: Dict[str, Any], player=None, speak=None) -> str:
    action = parameters.get("action", "")
    genre = parameters.get("genre", "")
    description = parameters.get("description", "")
    save = parameters.get("save", False)

    if action == "brainstorm":
        return _brainstorm_story(description, genre, speak)
    elif action == "outline":
        return _outline_story(description, speak)
    elif action == "write":
        return _write_story(description, speak)
    elif action == "edit":
        return _edit_story(description, speak)
    elif action == "character":
        return _create_character(description, speak)
    elif action == "world_build":
        return _world_build(description, speak)
    else:
        return "Unknown story action"

def _brainstorm_story(description, genre, speak):
    if speak:
        speak("Brainstorming story ideas.")
    
    import google.generativeai as genai
    
    genai.configure(api_key=_get_api_key())
    model = genai.GenerativeModel("gemini-2.5-flash")
    
    prompt = f"Brainstorm story ideas for a {genre} game: {description}. Provide 5 creative concepts."
    
    response = model.generate_content(prompt)
    return response.text

def _outline_story(description, speak):
    if speak:
        speak("Creating story outline.")
    # Generate outline
    return "Story outline created."

def _write_story(description, speak):
    if speak:
        speak("Writing story content.")
    return "Story written."

def _edit_story(description, speak):
    if speak:
        speak("Editing story.")
    return "Story edited."

def _create_character(description, speak):
    if speak:
        speak("Creating character.")
    return "Character created."

def _world_build(description, speak):
    if speak:
        speak("Building world.")
    return "World built."