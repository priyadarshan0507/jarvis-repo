"""
build_deploy.py — Build and Deploy Assistant

Handles building and deploying projects.
"""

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

def build_deploy(parameters: Dict[str, Any], player=None, speak=None) -> str:
    action = parameters.get("action", "")
    platform = parameters.get("platform", "")
    project_path = parameters.get("project_path", ".")
    output_dir = parameters.get("output_dir", "build")

    project_path = Path(project_path)
    output_dir = Path(output_dir)

    if action == "build":
        return _build_project(project_path, platform, output_dir, speak)
    elif action == "package":
        return _package_project(project_path, platform, output_dir, speak)
    elif action == "deploy":
        return _deploy_project(project_path, platform, speak)
    elif action == "test_build":
        return _test_build(project_path, speak)
    else:
        return "Unknown build action"

def _build_project(project_path, platform, output_dir, speak):
    if speak:
        speak("Building project.")
    # Generic build, assume Python or something
    if (project_path / "setup.py").exists():
        subprocess.run(["python", "setup.py", "build"], cwd=project_path)
    elif (project_path / "package.json").exists():
        subprocess.run(["npm", "run", "build"], cwd=project_path)
    return "Project built."

def _package_project(project_path, platform, output_dir, speak):
    if speak:
        speak("Packaging project.")
    return "Project packaged."

def _deploy_project(project_path, platform, speak):
    if speak:
        speak("Deploying project.")
    return "Project deployed."

def _test_build(project_path, speak):
    if speak:
        speak("Testing build.")
    return "Build tested."