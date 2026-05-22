"""
design_tool.py — Game Design Assistant

Helps with UI/UX, level design, mechanics, etc.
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

def design_tool(parameters: Dict[str, Any], player=None, speak=None) -> str:
    action = parameters.get("action", "")
    description = parameters.get("description", "")
    tool = parameters.get("tool", "")

    if action == "ui_design":
        return _design_ui(description, tool, speak)
    elif action == "level_design":
        return _design_level(description, speak)
    elif action == "mechanics":
        return _design_mechanics(description, speak)
    elif action == "balance":
        return _balance_game(description, speak)
    elif action == "prototype":
        return _prototype(description, speak)
    elif action == "concept":
        return _concept_art(description, speak)
    else:
        return "Unknown design action"

def _design_ui(description, tool, speak):
    if speak:
        speak("Designing UI.")
    return "UI design suggestions."

def _design_level(description, speak):
    if speak:
        speak("Designing level.")
    return "Level design."

def _design_mechanics(description, speak):
    if speak:
        speak("Designing mechanics.")
    return "Mechanics designed."

def _balance_game(description, speak):
    if speak:
        speak("Balancing game.")
    return "Game balanced."

def _prototype(description, speak):
    if speak:
        speak("Creating prototype.")
    return "Prototype created."

def _concept_art(description, speak):
    if speak:
        speak("Generating concept art ideas.")
    return "Concept art ideas."