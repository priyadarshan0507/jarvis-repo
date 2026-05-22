"""
version_control.py — Git Version Control Assistant

Manages Git operations.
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

def version_control(parameters: Dict[str, Any], player=None, speak=None) -> str:
    action = parameters.get("action", "")
    message = parameters.get("message", "")
    branch = parameters.get("branch", "")
    repo_path = parameters.get("repo_path", ".")

    repo_path = Path(repo_path)

    if action == "init":
        return _git_init(repo_path, speak)
    elif action == "commit":
        return _git_commit(repo_path, message, speak)
    elif action == "push":
        return _git_push(repo_path, speak)
    elif action == "pull":
        return _git_pull(repo_path, speak)
    elif action == "branch":
        return _git_branch(repo_path, branch, speak)
    elif action == "merge":
        return _git_merge(repo_path, branch, speak)
    elif action == "status":
        return _git_status(repo_path, speak)
    elif action == "log":
        return _git_log(repo_path, speak)
    elif action == "diff":
        return _git_diff(repo_path, speak)
    else:
        return "Unknown git action"

def _run_git(cmd, cwd):
    result = subprocess.run(["git"] + cmd, cwd=cwd, capture_output=True, text=True)
    return result.stdout + result.stderr

def _git_init(repo_path, speak):
    if speak:
        speak("Initializing Git repository.")
    output = _run_git(["init"], repo_path)
    return f"Git init: {output}"

def _git_commit(repo_path, message, speak):
    if speak:
        speak("Committing changes.")
    _run_git(["add", "."], repo_path)
    output = _run_git(["commit", "-m", message], repo_path)
    return f"Git commit: {output}"

def _git_push(repo_path, speak):
    if speak:
        speak("Pushing to remote.")
    output = _run_git(["push"], repo_path)
    return f"Git push: {output}"

def _git_pull(repo_path, speak):
    if speak:
        speak("Pulling from remote.")
    output = _run_git(["pull"], repo_path)
    return f"Git pull: {output}"

def _git_branch(repo_path, branch, speak):
    if speak:
        speak("Creating branch.")
    output = _run_git(["checkout", "-b", branch], repo_path)
    return f"Git branch: {output}"

def _git_merge(repo_path, branch, speak):
    if speak:
        speak("Merging branch.")
    output = _run_git(["merge", branch], repo_path)
    return f"Git merge: {output}"

def _git_status(repo_path, speak):
    if speak:
        speak("Checking status.")
    output = _run_git(["status"], repo_path)
    return f"Git status:\n{output}"

def _git_log(repo_path, speak):
    if speak:
        speak("Showing log.")
    output = _run_git(["log", "--oneline"], repo_path)
    return f"Git log:\n{output}"

def _git_diff(repo_path, speak):
    if speak:
        speak("Showing diff.")
    output = _run_git(["diff"], repo_path)
    return f"Git diff:\n{output}"