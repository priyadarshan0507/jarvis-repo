import asyncio
import re
import threading
import json
import sys
import traceback
import os
from pathlib import Path
from datetime import datetime
import warnings

# Suppress the legacy google.generativeai warning emitted at its import caller.
warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module=r"actions\.file_processor",
)

os.environ["QT_LOGGING_RULES"] = "qt.text.font.db=false"

import sounddevice as sd
from google import genai
from google.genai import types
from ui import JarvisUI
from memory.memory_manager import (
    load_memory, update_memory, format_memory_for_prompt,
)

from actions.file_processor import file_processor
from actions.flight_finder     import flight_finder
from actions.open_app          import open_app
from actions.weather_report    import weather_action
from actions.send_message      import send_message
from actions.reminder          import reminder
from actions.computer_settings import computer_settings
from actions.screen_processor  import screen_process
from actions.youtube_video     import youtube_video
from actions.desktop           import desktop_control
from actions.browser_control   import browser_control
from actions.file_controller   import file_controller
from actions.code_helper       import code_helper
from actions.dev_agent         import dev_agent
from actions.learning_assistant import learning_assistant
from actions.web_search        import web_search as web_search_action
from actions.computer_control  import computer_control
from actions.game_updater      import game_updater
from actions.game_dev_tool     import game_dev_tool
from actions.story_writer      import story_writer
from actions.design_tool       import design_tool
from actions.version_control   import version_control
from actions.build_deploy      import build_deploy
from actions.analytics         import JarvisAnalytics
from actions.smart_scheduler   import SmartScheduler
from actions.context_manager   import ContextManager
from actions.voice_learner     import VoiceCommandLearner
from actions.emergency_protocol import EmergencyProtocol
from actions.multi_search_engine import MultiSearchEngine
from actions.ai_gateway import AIGateway
from actions.ml_trainer import MLTrainer
from actions.research_aggregator import ResearchAggregator
from actions.daily_briefing import daily_briefing
from database.db_manager       import get_db
from actions.automation_request_sender import AutomationRequestSender
from actions.secretary import secretary_workflow
from actions.file_monitor import FileMonitor, load_monitor_roots


def get_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR        = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
PROMPT_PATH     = BASE_DIR / "core" / "prompt.txt"
LIVE_MODEL          = "models/gemini-2.5-flash-native-audio-preview-12-2025"
CHANNELS            = 1
SEND_SAMPLE_RATE    = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE          = 1024


def _load_system_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except Exception:
        return (
            "You are an AI assistant. "
            "Be concise, direct, and always use the provided tools to complete tasks. "
            "Never simulate or guess results — always call the appropriate tool."
        )


def _load_app_config() -> dict:
    try:
        if API_CONFIG_PATH.exists():
            data = json.loads(API_CONFIG_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def _get_api_key() -> str:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    config_key = str(_load_app_config().get("gemini_api_key", "")).strip()
    api_key = env_key if _is_valid_api_key(env_key) else config_key
    if not _is_valid_api_key(api_key):
        raise RuntimeError(
            "Gemini API key is missing. Set GEMINI_API_KEY or configure it in config/api_keys.json."
        )
    return api_key


def _is_valid_api_key(value: str) -> bool:
    key = str(value or "").strip()
    return bool(key) and key.casefold() not in {
        "your_api_key_here",
        "your_gemini_api_key",
    }


def _get_voice_name() -> str:
    return _load_app_config().get("voice_name", "Charon")


def _get_preferred_language() -> str:
    configured = _load_app_config().get("preferred_language", "English")
    return str(configured).strip() or "English"

_CTRL_RE = re.compile(r"<ctrl\d+>", re.IGNORECASE)

_SHUTDOWN_REQUEST_RE = re.compile(
    r"\b(?:bye|goodbye|exit|quit|shutdown|close\s+jarvis|stop\s+jarvis)\b",
    re.IGNORECASE,
)

def _clean_transcript(text: str) -> str:    
    text = _CTRL_RE.sub("", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", text)
    return text.strip()


def _is_explicit_shutdown_request(text: str) -> bool:
    return bool(text and _SHUTDOWN_REQUEST_RE.search(text))


_LIVE_STARTUP_GUARD_SECONDS = 5.0

TOOL_DECLARATIONS = [
    {
        "name": "open_app",
        "description": (
            "Opens any application on the computer. "
            "Use this whenever the user asks to open, launch, or start any app, "
            "website, or program. Always call this tool — never just say you opened it."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {
                    "type": "STRING",
                    "description": "Exact name of the application (e.g. 'WhatsApp', 'Chrome', 'Spotify')"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "web_search",
        "description": "Searches the web for any information.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query":  {"type": "STRING", "description": "Search query"},
                "mode":   {"type": "STRING", "description": "search (default) or compare"},
                "items":  {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Items to compare"},
                "aspect": {"type": "STRING", "description": "price | specs | reviews"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "weather_report",
        "description": "Gives the weather report to user",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "city": {"type": "STRING", "description": "City name"}
            },
            "required": ["city"]
        }
    },
    {
        "name": "send_message",
        "description": "Sends a text message via WhatsApp, Telegram, or other messaging platform.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "receiver":     {"type": "STRING", "description": "Recipient contact name"},
                "message_text": {"type": "STRING", "description": "The message to send"},
                "platform":     {"type": "STRING", "description": "Platform: WhatsApp, Telegram, etc."}
            },
            "required": ["receiver", "message_text", "platform"]
        }
    },
    {
        "name": "reminder",
        "description": "Sets a timed reminder using Task Scheduler.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "date":    {"type": "STRING", "description": "Date in YYYY-MM-DD format"},
                "time":    {"type": "STRING", "description": "Time in HH:MM format (24h)"},
                "message": {"type": "STRING", "description": "Reminder message text"}
            },
            "required": ["date", "time", "message"]
        }
    },
    {
        "name": "youtube_video",
        "description": (
            "Controls YouTube. Use for: playing videos, summarizing a video's content, "
            "getting video info, or showing trending videos."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "play | summarize | get_info | trending (default: play)"},
                "query":  {"type": "STRING", "description": "Search query for play action"},
                "save":   {"type": "BOOLEAN", "description": "Save summary to Notepad (summarize only)"},
                "region": {"type": "STRING", "description": "Country code for trending e.g. TR, US"},
                "url":    {"type": "STRING", "description": "Video URL for get_info action"},
            },
            "required": []
        }
    },
    {
        "name": "screen_process",
        "description": (
            "Captures and analyzes the screen or webcam image. "
            "MUST be called when user asks what is on screen, what you see, "
            "analyze my screen, look at camera, etc. "
            "You have NO visual ability without this tool. "
            "After calling this tool, stay SILENT — the vision module speaks directly."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "angle": {"type": "STRING", "description": "'screen' to capture display, 'camera' for webcam. Default: 'screen'"},
                "text":  {"type": "STRING", "description": "The question or instruction about the captured image"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "computer_settings",
        "description": (
            "Controls the computer: volume, brightness, window management, keyboard shortcuts, "
            "typing text on screen, closing apps, fullscreen, dark mode, WiFi, restart, shutdown, "
            "scrolling, tab management, zoom, screenshots, lock screen, refresh/reload page. "
            "Use for ANY single computer control command. NEVER route to agent_task."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "The action to perform"},
                "description": {"type": "STRING", "description": "Natural language description of what to do"},
                "value":       {"type": "STRING", "description": "Optional value: volume level, text to type, etc."}
            },
            "required": []
        }
    },
    {
        "name": "browser_control",
        "description": (
            "Controls any web browser. Use for: opening websites, searching the web, "
            "clicking elements, filling forms, scrolling, screenshots, navigation, any web-based task. "
            "Always pass the 'browser' parameter when the user specifies a browser (e.g. 'open in Edge', "
            "'use Firefox', 'open Chrome'). Multiple browsers can run simultaneously."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "go_to | search | click | type | scroll | fill_form | smart_click | smart_type | get_text | get_url | press | new_tab | close_tab | screenshot | back | forward | reload | switch | list_browsers | close | close_all"},
                "browser":     {"type": "STRING", "description": "Target browser: chrome | edge | firefox | opera | operagx | brave | vivaldi | safari. Omit to use the currently active browser."},
                "url":         {"type": "STRING", "description": "URL for go_to / new_tab action"},
                "query":       {"type": "STRING", "description": "Search query for search action"},
                "engine":      {"type": "STRING", "description": "Search engine: google | bing | duckduckgo | yandex (default: google)"},
                "selector":    {"type": "STRING", "description": "CSS selector for click/type"},
                "text":        {"type": "STRING", "description": "Text to click or type"},
                "description": {"type": "STRING", "description": "Element description for smart_click/smart_type"},
                "direction":   {"type": "STRING", "description": "up | down for scroll"},
                "amount":      {"type": "INTEGER", "description": "Scroll amount in pixels (default: 500)"},
                "key":         {"type": "STRING", "description": "Key name for press action (e.g. Enter, Escape, F5)"},
                "path":        {"type": "STRING", "description": "Save path for screenshot"},
                "incognito":   {"type": "BOOLEAN", "description": "Open in private/incognito mode"},
                "clear_first": {"type": "BOOLEAN", "description": "Clear field before typing (default: true)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "automation_request",
        "description": "Send improvement request now or check queue.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "send | status (default: send)"},
                "note": {"type": "STRING", "description": "Optional note to include"}
            },
            "required": []
        }
    },
    {
        "name": "file_controller",
        "description": (
            "Acts on the user's files and folders from natural-language requests. "
            "Use immediately for list, find, read, create, write, copy, move, rename, "
            "metadata, and disk-usage tasks. Resolve shortcuts such as Desktop, "
            "Downloads, Documents, Home, and explicit paths. Never claim success "
            "without calling this tool and returning its result."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "list | create_file | create_folder | delete | move | copy | rename | read | write | find | largest | disk_usage | organize_desktop | info"},
                "path":        {"type": "STRING", "description": "File/folder path or shortcut: desktop, downloads, documents, home"},
                "destination": {"type": "STRING", "description": "Destination path for move/copy"},
                "new_name":    {"type": "STRING", "description": "New name for rename"},
                "content":     {"type": "STRING", "description": "Content for create_file/write"},
                "name":        {"type": "STRING", "description": "File name to search for"},
                "extension":   {"type": "STRING", "description": "File extension to search (e.g. .pdf)"},
                "count":       {"type": "INTEGER", "description": "Number of results for largest"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "desktop_control",
        "description": "Controls the desktop: wallpaper, organize, clean, list, stats.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "wallpaper | wallpaper_url | organize | clean | list | stats | task"},
                "path":   {"type": "STRING", "description": "Image path for wallpaper"},
                "url":    {"type": "STRING", "description": "Image URL for wallpaper_url"},
                "mode":   {"type": "STRING", "description": "by_type or by_date for organize"},
                "task":   {"type": "STRING", "description": "Natural language desktop task"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "code_helper",
        "description": (
            "Works on code files from natural-language requests: write, edit, explain, "
            "test, run, and build. Use this when the user describes a coding problem "
            "or asks JARVIS to fix a project. Require a clear file/project target "
            "before changing or running code."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "write | edit | explain | run | build | auto (default: auto)"},
                "description": {"type": "STRING", "description": "What the code should do or what change to make"},
                "language":    {"type": "STRING", "description": "Programming language (default: python)"},
                "output_path": {"type": "STRING", "description": "Where to save the file"},
                "file_path":   {"type": "STRING", "description": "Path to existing file for edit/explain/run/build"},
                "code":        {"type": "STRING", "description": "Raw code string for explain"},
                "args":        {"type": "STRING", "description": "CLI arguments for run/build"},
                "timeout":     {"type": "INTEGER", "description": "Execution timeout in seconds (default: 30)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "dev_agent",
        "description": "Builds complete multi-file projects from scratch: plans, writes files, installs deps, opens VSCode, runs and fixes errors.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "description":  {"type": "STRING", "description": "What the project should do"},
                "language":     {"type": "STRING", "description": "Programming language (default: python)"},
                "project_name": {"type": "STRING", "description": "Optional project folder name"},
                "timeout":      {"type": "INTEGER", "description": "Run timeout in seconds (default: 30)"},
            },
            "required": ["description"]
        }
    },
    {
        "name": "learning_assistant",
        "description": "Helps with study planning, teaching concepts, practice quizzes, project ideas, and skill development guidance. Act like a supportive friend and mentor.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "plan_study | explain | practice | project_idea | learning_path | general"},
                "subject":     {"type": "STRING", "description": "Topic or subject to learn"},
                "goal":        {"type": "STRING", "description": "What the user wants to achieve"},
                "timeframe":   {"type": "STRING", "description": "Target timeframe for the plan or learning path"},
                "details":     {"type": "STRING", "description": "Additional details, focus areas, or context"},
                "instruction": {"type": "STRING", "description": "Free-form learning or teaching instruction"}
            },
            "required": []
        }
    },
    {
        "name": "agent_task",
        "description": (
            "Executes complex multi-step tasks requiring multiple different tools. "
            "Examples: 'research X and save to file', 'find and organize files'. "
            "DO NOT use for single commands. NEVER use for Steam/Epic — use game_updater."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "goal":     {"type": "STRING", "description": "Complete description of what to accomplish"},
                "priority": {"type": "STRING", "description": "low | normal | high (default: normal)"}
            },
            "required": ["goal"]
        }
    },
    {
        "name": "computer_control",
        "description": "Direct computer control: type, click, hotkeys, scroll, move mouse, screenshots, find elements on screen.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "type | smart_type | click | double_click | right_click | hotkey | press | scroll | move | copy | paste | screenshot | wait | clear_field | focus_window | screen_find | screen_click | random_data | user_data"},
                "text":        {"type": "STRING", "description": "Text to type or paste"},
                "x":           {"type": "INTEGER", "description": "X coordinate"},
                "y":           {"type": "INTEGER", "description": "Y coordinate"},
                "keys":        {"type": "STRING", "description": "Key combination e.g. 'ctrl+c'"},
                "key":         {"type": "STRING", "description": "Single key e.g. 'enter'"},
                "direction":   {"type": "STRING", "description": "up | down | left | right"},
                "amount":      {"type": "INTEGER", "description": "Scroll amount (default: 3)"},
                "seconds":     {"type": "NUMBER",  "description": "Seconds to wait"},
                "title":       {"type": "STRING",  "description": "Window title for focus_window"},
                "description": {"type": "STRING",  "description": "Element description for screen_find/screen_click"},
                "type":        {"type": "STRING",  "description": "Data type for random_data"},
                "field":       {"type": "STRING",  "description": "Field for user_data: name|email|city"},
                "clear_first": {"type": "BOOLEAN", "description": "Clear field before typing (default: true)"},
                "path":        {"type": "STRING",  "description": "Save path for screenshot"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "game_updater",
        "description": (
            "THE ONLY tool for ANY Steam or Epic Games request. "
            "Use for: installing, downloading, updating games, listing installed games, "
            "checking download status, scheduling updates. "
            "ALWAYS call directly for any Steam/Epic/game request. "
            "NEVER use agent_task, browser_control, or web_search for Steam/Epic."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":    {"type": "STRING",  "description": "update | install | list | download_status | schedule | cancel_schedule | schedule_status (default: update)"},
                "platform":  {"type": "STRING",  "description": "steam | epic | both (default: both)"},
                "game_name": {"type": "STRING",  "description": "Game name (partial match supported)"},
                "app_id":    {"type": "STRING",  "description": "Steam AppID for install (optional)"},
                "hour":      {"type": "INTEGER", "description": "Hour for scheduled update 0-23 (default: 3)"},
                "minute":    {"type": "INTEGER", "description": "Minute for scheduled update 0-59 (default: 0)"},
                "shutdown_when_done": {"type": "BOOLEAN", "description": "Shut down PC when download finishes"},
            },
            "required": []
        }
    },
    {
        "name": "flight_finder",
        "description": "Searches Google Flights and speaks the best options.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "origin":      {"type": "STRING",  "description": "Departure city or airport code"},
                "destination": {"type": "STRING",  "description": "Arrival city or airport code"},
                "date":        {"type": "STRING",  "description": "Departure date (any format)"},
                "return_date": {"type": "STRING",  "description": "Return date for round trips"},
                "passengers":  {"type": "INTEGER", "description": "Number of passengers (default: 1)"},
                "cabin":       {"type": "STRING",  "description": "economy | premium | business | first"},
                "save":        {"type": "BOOLEAN", "description": "Save results to Notepad"},
            },
            "required": ["origin", "destination", "date"]
        }
    },
    {
        "name": "shutdown_jarvis",
        "description": (
            "Shuts down the assistant completely. "
            "Call this when the user expresses intent to end the conversation, "
            "close the assistant, say goodbye, or stop Jarvis. "
            "The user can say this in ANY language."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {},
        }
    },
    {
    "name": "file_processor",
    "description": (
        "Processes any file that the user has uploaded or dropped onto the interface. "
        "Use this when the user refers to an uploaded file and wants an action on it. "
        "Supports: images (describe/ocr/resize/compress/convert), "
        "PDFs (summarize/extract_text/to_word), "
        "Word docs & text files (summarize/fix/reformat/translate), "
        "CSV/Excel (analyze/stats/filter/sort/convert), "
        "JSON/XML (validate/format/analyze), "
        "code files (explain/review/fix/optimize/run/document/test), "
        "audio (transcribe/trim/convert/info), "
        "video (trim/extract_audio/extract_frame/compress/transcribe/info), "
        "archives (list/extract), "
        "presentations (summarize/extract_text). "
        "Use action 'reference_generate' when the user wants to use a document as a reference/template to create a NEW file based on specific instructions. "
        "ALWAYS call this tool when a file has been uploaded and the user gives a command about it. "
        "If the user's command is ambiguous, pick the most logical action for that file type."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "file_path": {
                "type": "STRING",
                "description": "Full path to the uploaded file. Leave empty to use the currently uploaded file."
            },
            "action": {
                "type": "STRING",
                "description": (
                    "What to do with the file. Examples by type:\n"
                    "image: describe | ocr | resize | compress | convert | info\n"
                    "pdf: summarize | extract_text | to_word | info\n"
                    "docx/txt: summarize | fix | reformat | translate_hint | word_count | to_bullet\n"
                    "csv/excel: analyze | stats | filter | sort | convert | info\n"
                    "json: validate | format | analyze | to_csv\n"
                    "code: explain | review | fix | optimize | run | document | test\n"
                    "audio: transcribe | trim | convert | info\n"
                    "video: trim | extract_audio | extract_frame | compress | transcribe | info | convert\n"
                    "archive: list | extract\n"
                    "pptx: summarize | extract_text | analyze"
                )
            },
            "instruction": {
                "type": "STRING",
                "description": "Free-form instruction if action doesn't cover it. E.g. 'translate this to Turkish', 'find all email addresses'"
            },
            "format": {
                "type": "STRING",
                "description": "Target format for conversion. E.g. 'mp3', 'pdf', 'csv', 'png'"
            },
            "width":     {"type": "INTEGER", "description": "Target width for image resize"},
            "height":    {"type": "INTEGER", "description": "Target height for image resize"},
            "scale":     {"type": "NUMBER",  "description": "Scale factor for image resize (e.g. 0.5)"},
            "quality":   {"type": "INTEGER", "description": "Quality 1-100 for image/video compress"},
            "start":     {"type": "STRING",  "description": "Start time for trim: seconds or HH:MM:SS"},
            "end":       {"type": "STRING",  "description": "End time for trim: seconds or HH:MM:SS"},
            "timestamp": {"type": "STRING",  "description": "Timestamp for video frame extraction HH:MM:SS"},
            "column":    {"type": "STRING",  "description": "Column name for CSV filter/sort"},
            "value":     {"type": "STRING",  "description": "Filter value for CSV filter"},
            "condition": {"type": "STRING",  "description": "Filter condition: equals|contains|gt|lt"},
            "ascending": {"type": "BOOLEAN", "description": "Sort order for CSV sort (default: true)"},
            "save":      {"type": "BOOLEAN", "description": "Save result to file (default: true)"},
            "destination": {"type": "STRING", "description": "Output folder for archive extract"},
        },
        "required": []
    }
},
    {
        "name": "save_memory",
        "description": (
            "Save an important personal fact about the user to long-term memory. "
            "Call this silently whenever the user reveals something worth remembering: "
            "name, age, city, job, preferences, hobbies, relationships, projects, or future plans. "
            "Do NOT call for: weather, reminders, searches, or one-time commands. "
            "Do NOT announce that you are saving — just call it silently. "
            "Values must be in English regardless of the conversation language."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": (
                        "identity — name, age, birthday, city, job, language, nationality | "
                        "preferences — favorite food/color/music/film/game/sport, hobbies | "
                        "projects — active projects, goals, things being built | "
                        "relationships — friends, family, partner, colleagues | "
                        "wishes — future plans, things to buy, travel dreams | "
                        "notes — habits, schedule, anything else worth remembering"
                    )
                },
                "key":   {"type": "STRING", "description": "Short snake_case key (e.g. name, favorite_food, sister_name)"},
                "value": {"type": "STRING", "description": "Concise value in English (e.g. Fatih, pizza, older sister)"},
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "game_dev_tool",
        "description": (
            "Assists with game development tasks: code generation for games, asset management, "
            "game logic, mechanics, level design, testing, debugging, integration with engines like Unity/Godot. "
            "Use for any game-related coding, design, or development help."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "write_code | debug | test | design | asset_manage | build | deploy"},
                "description": {"type": "STRING", "description": "What to do"},
                "language":    {"type": "STRING", "description": "C# | Python | JS | etc. (default: C# for Unity)"},
                "engine":      {"type": "STRING", "description": "unity | godot | unreal | custom"},
                "output_path": {"type": "STRING", "description": "Where to save"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "story_writer",
        "description": (
            "Helps with game story writing: plot development, character creation, dialogue writing, "
            "world-building, narrative design, brainstorming ideas, outlining stories."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "brainstorm | outline | write | edit | character | world_build"},
                "genre":       {"type": "STRING", "description": "fantasy | sci-fi | horror | etc."},
                "description": {"type": "STRING", "description": "Story details or prompt"},
                "save":        {"type": "BOOLEAN", "description": "Save to file"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "design_tool",
        "description": (
            "Assists with game design: UI/UX design, level design, mechanics design, "
            "balance, prototyping, concept art ideas, user experience."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "ui_design | level_design | mechanics | balance | prototype | concept"},
                "description": {"type": "STRING", "description": "Design requirements"},
                "tool":        {"type": "STRING", "description": "figma | photoshop | blender | etc."},
            },
            "required": ["action"]
        }
    },
    {
        "name": "version_control",
        "description": (
            "Manages version control with Git: init, commit, push, pull, branch, merge, status, log."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":    {"type": "STRING", "description": "init | commit | push | pull | branch | merge | status | log | diff"},
                "message":   {"type": "STRING", "description": "Commit message"},
                "branch":    {"type": "STRING", "description": "Branch name"},
                "repo_path": {"type": "STRING", "description": "Repository path"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "build_deploy",
        "description": (
            "Handles building and deploying projects: compile, package, deploy to platforms, "
            "CI/CD, testing builds."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "build | package | deploy | test_build"},
                "platform":    {"type": "STRING", "description": "windows | linux | mac | web | mobile"},
                "project_path":{"type": "STRING", "description": "Project directory"},
                "output_dir":  {"type": "STRING", "description": "Output directory"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "analytics",
        "description": (
            "View JARVIS analytics and performance metrics: usage statistics, command effectiveness, "
            "task completion rates, most used features, conversation insights, and detailed reports."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "usage_summary | command_effectiveness | task_completion | most_used | report"},
                "days":   {"type": "INTEGER", "description": "Number of days to analyze (default: 7)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "scheduler",
        "description": (
            "Schedule tasks and recurring reminders: create tasks, set due dates, recurring schedules, "
            "task automation, task management."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "schedule | recurring | list_tasks | complete_task"},
                "title":       {"type": "STRING", "description": "Task title"},
                "description": {"type": "STRING", "description": "Task details"},
                "due_date":    {"type": "STRING", "description": "ISO format datetime"},
                "frequency":   {"type": "STRING", "description": "daily | weekly | monthly | hourly"},
                "priority":    {"type": "STRING", "description": "low | normal | high"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "daily_briefing",
        "description": (
            "Provide a personalized daily briefing with today’s tasks, reminders, recent conversation topics, "
            "and location-based weather guidance. Use this to stay organized and ready for the day."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "city":       {"type": "STRING", "description": "Optional city for weather guidance"},
                "save_city":  {"type": "BOOLEAN", "description": "Save this city as the home location"},
                "mode":       {"type": "STRING", "description": "morning | evening"},
                "include_tip": {"type": "BOOLEAN", "description": "Include a short usage tip"},
            },
            "required": []
        }
    },
    {
        "name": "secretary_workflow",
        "description": (
            "Supports the Computer Science Association secretary and personal assistant role. "
            "Create meeting agendas, minutes templates, member/event announcements, or portfolio entries."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "agenda | minutes | announcement | portfolio"
                },
                "title": {"type": "STRING", "description": "Meeting, event, or portfolio title"},
                "date": {"type": "STRING", "description": "Date in YYYY-MM-DD format"},
                "details": {"type": "STRING", "description": "Notes, event details, or source material"},
            },
            "required": ["action", "title"]
        }
    },
    {
        "name": "voice_learning",
        "description": (
            "View voice command patterns and learning: command suggestions, personalized shortcuts, "
            "response style recommendations, command predictions."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action":      {"type": "STRING", "description": "suggestions | shortcuts | style | predictions | report"},
                "partial_cmd": {"type": "STRING", "description": "Partial command for suggestions"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "emergency",
        "description": (
            "Emergency protocols and safety: panic button, shutdown, alerts, diagnostics, recovery options."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "panic | shutdown | diagnostic | recovery_options | alert"},
                "message": {"type": "STRING", "description": "Alert message"},
                "severity": {"type": "STRING", "description": "critical | warning | info"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "context_info",
        "description": (
            "Get conversation context and user preferences: recent topics, sentiment, mode, "
            "learned preferences, user profile."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "context | topics | preferences | conversation_history"},
                "limit":  {"type": "INTEGER", "description": "History limit"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "database_stats",
        "description": (
            "View database statistics and stored information: total conversations, tasks, reminders, "
            "system statistics, data export."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "stats | export | backup | restore"},
                "output_path": {"type": "STRING", "description": "Export file path"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "multi_search",
        "description": (
            "Search across multiple search engines simultaneously: Google, Bing, DuckDuckGo, Brave. "
            "Also supports news, images, videos, research papers, trending topics."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "search | news | images | videos | research_papers | trending | advanced_research"},
                "query": {"type": "STRING", "description": "Search query"},
                "num_results": {"type": "INTEGER", "description": "Number of results (default: 10)"},
                "engines": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Engines to use: google, bing, duckduckgo, brave"},
                "depth": {"type": "STRING", "description": "Research depth: quick | medium | deep (for advanced_research)"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "ai_gateway",
        "description": (
            "Connect to multiple AI services: OpenAI (GPT-4), Claude (Anthropic), Cohere. "
            "Compare responses, get consensus, switch between providers."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "openai | claude | cohere | compare | consensus | performance_report | batch_query"},
                "prompt": {"type": "STRING", "description": "Question or prompt for the AI"},
                "model": {"type": "STRING", "description": "Specific model (e.g. gpt-4-turbo, claude-3-opus)"},
                "style": {"type": "STRING", "description": "Response style: professional | casual | technical | creative | concise"},
                "prompts": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Multiple prompts for batch_query"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "ml_trainer",
        "description": (
            "Machine learning training system: auto-train on user data, command classification, "
            "response optimization, user profiling, predictive engine, model performance tracking."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "train_all | train_classifier | train_optimizer | train_profiler | train_predictor | performance | export | load | insights"},
                "model": {"type": "STRING", "description": "Specific model to train"},
            },
            "required": ["action"]
        }
    },
    {
        "name": "research",
        "description": (
            "Comprehensive research tool: cross-reference claims, analyze source credibility, "
            "identify trends, track research topics, generate formatted reports, expert consensus."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "comprehensive | compare_sources | credibility | cross_reference | trends | expert_consensus | report | briefing"},
                "topic": {"type": "STRING", "description": "Topic to research"},
                "claim": {"type": "STRING", "description": "Claim to verify (for cross_reference)"},
                "num_sources": {"type": "INTEGER", "description": "Number of sources to analyze"},
                "depth": {"type": "STRING", "description": "Research depth: quick | medium | deep"},
                "format": {"type": "STRING", "description": "Report format: text | markdown | html | json"},
            },
            "required": ["action"]
        }
    },
]

class JarvisLive:

    def __init__(self, ui: JarvisUI):
        self.ui             = ui
        self.session        = None
        self.audio_in_queue = None
        self.out_queue      = None
        self._loop          = None
        self._is_speaking   = False
        self._speaking_lock = threading.Lock()
        self._last_user_text = ""
        self._has_user_input  = False
        self._session_started_at = None
        self._startup_check_in_sent = False
        self.ui.on_text_command = self._on_text_command
        self._turn_done_event: asyncio.Event | None = None
        
        # Initialize new components
        self.db = get_db()
        self.analytics = JarvisAnalytics()
        self.scheduler = SmartScheduler()
        self.context_manager = ContextManager()
        self.voice_learner = VoiceCommandLearner()
        self.emergency = EmergencyProtocol()
        self.multi_search = MultiSearchEngine()
        self.ai_gateway = AIGateway()
        self.ml_trainer = MLTrainer()
        self.research_tool = ResearchAggregator()
        self.file_monitor = FileMonitor(
            roots=load_monitor_roots(API_CONFIG_PATH),
            on_change=self._on_file_change,
        )
        # Automation sender for periodic improvement requests
        try:
            self.automation_sender = AutomationRequestSender(self.db, self.ui)
        except Exception:
            self.automation_sender = None
        
        # Start scheduler
        self.scheduler.start()
        if _load_app_config().get("file_monitor_enabled", False):
            self.file_monitor.start()

        # Register scheduler callback to handle automation tasks
        try:
            if self.automation_sender:
                self.scheduler.register_callback('task', self._on_scheduled_task)
        except Exception:
            pass

        # Register scheduler callback for weekly ML retraining
        try:
            self.scheduler.register_callback('task', self._on_ml_scheduled_task)
        except Exception:
            pass

        # Ensure an automation recurring task exists (daily)
        try:
            found = False
            for t in self.db.get_all_tasks():
                tt = (t.get('title') or '').lower()
                if tt.startswith('automation:'):
                    found = True
                    break
            if not found:
                # schedule a daily automation task
                self.scheduler.schedule_recurring('automation: send_improvements', 'daily', action='send_improvements')
        except Exception:
            pass

        # Ensure weekly ML retraining task exists
        try:
            found = False
            for t in self.db.get_all_tasks():
                tt = (t.get('title') or '').lower()
                if tt.startswith('ml: weekly'):
                    found = True
                    break
            if not found:
                self.scheduler.schedule_recurring('ml: weekly intent retrain', 'weekly', action='weekly_intent_retrain')
        except Exception:
            pass
        
        # Initialize database with default settings if needed
        if not self.db.get_setting('initialized'):
            self.db.update_setting('initialized', True)
            self.db.update_setting('jarvis_start_time', datetime.now().isoformat())

    def _on_scheduled_task(self, task: dict):
        """Handle scheduled tasks; used to trigger automation sender for improvements."""
        try:
            title = (task.get('title') or '').lower()
            if 'automation' in title or title.startswith('automation:'):
                if self.automation_sender:
                    res = self.automation_sender.send_improvement_request()
                    try:
                        self.ui.write_log(f"SYS: Automation sender result: {res}")
                    except Exception:
                        pass
                    try:
                        # record metric
                        self.db.log_metric('automation_sent', 1, {'result': str(res)[:200]})
                    except Exception:
                        pass
        except Exception:
            pass

    def _on_file_change(self, kind: str, path: str):
        self.ui.write_log(f"FILE: {kind} — {path}")
        try:
            self.db.log_metric("file_change", 1, {"kind": kind, "path": path})
        except Exception:
            pass

    def _on_ml_scheduled_task(self, task: dict):
        """Handle scheduled ML retraining tasks."""
        try:
            title = (task.get('title') or '').lower()
            action = (task.get('action') or '').lower()
            if 'ml:' in title or action == 'weekly_intent_retrain':
                result = self.ml_trainer.auto_retrain_weekly()
                try:
                    self.ui.write_log(f"SYS: Weekly ML retrain result: {result}")
                except Exception:
                    pass
                try:
                    self.db.log_metric('weekly_ml_retrain', 1, {'result': str(result)[:300]})
                except Exception:
                    pass
        except Exception:
            pass

    def _on_text_command(self, text: str):
        if not self._loop or not self.session:
            return
        self._last_user_text = (text or "").strip()
        if self._last_user_text:
            self._has_user_input = True
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(
                turns={"parts": [{"text": text}]},
                turn_complete=True
            ),
            self._loop
        )

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            self._is_speaking = value
        if value:
            self.ui.set_state("SPEAKING")
        elif not self.ui.muted:
            self.ui.set_state("LISTENING")

    def speak(self, text: str):
        if not self._loop or not self.session:
            return
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(
                turns={"parts": [{"text": text}]},
                turn_complete=True
            ),
            self._loop
        )

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        self.ui.write_log(f"ERR: {tool_name} — {short}")
        self.speak(f"Sir, {tool_name} encountered an error. {short}")

    async def _log_turn_async(self, user_text: str, assistant_text: str):
        if not user_text or not assistant_text:
            return
        try:
            await asyncio.to_thread(
                self.context_manager.add_interaction,
                user_text,
                assistant_text,
                {'timestamp': datetime.now().isoformat()}
            )
        except Exception:
            pass

        try:
            await asyncio.to_thread(
                self.voice_learner.log_command,
                user_text,
                'conversation',
                True,
            )
        except Exception:
            pass

    def _build_config(self) -> types.LiveConnectConfig:
        from datetime import datetime

        memory     = load_memory()
        mem_str    = format_memory_for_prompt(memory)
        sys_prompt = _load_system_prompt()

        now      = datetime.now()
        time_str = now.strftime("%A, %B %d, %Y — %I:%M %p")
        time_ctx = (
            f"[CURRENT DATE & TIME]\n"
            f"Right now it is: {time_str}\n"
            f"Use this to calculate exact times for reminders.\n\n"
        )

        parts = [time_ctx]
        if mem_str:
            parts.append(mem_str)
        startup_context = self.db.get_startup_context()
        if startup_context["has_pending_work"]:
            task_lines = []
            for task in startup_context["pending_tasks"]:
                due = f" (due {task['due_date']})" if task.get("due_date") else ""
                task_lines.append(f"- {task['title']}{due}")
            parts.append(
                "[PERSISTENT WORK CONTEXT]\n"
                "The user has unfinished jobs from an earlier session:\n"
                + "\n".join(task_lines)
                + "\nMention these naturally and ask which one to work on first. "
                "Do not claim any task is complete unless a tool confirms it.\n"
            )
        parts.append(sys_prompt)
        preferred_language = _get_preferred_language()
        parts.append(
            "[LANGUAGE CONTROL]\n"
            f"The user's preferred language is {preferred_language}. "
            f"Always understand the user's speech and reply in {preferred_language}. "
            f"Do not switch languages because of a single misheard word, background audio, "
            f"or an automatically detected language. Only change language when the user "
            f"clearly asks: 'change language to ...'. Keep tool arguments in English.\n"
        )
        parts.append(
            "[STARTUP SAFETY]\n"
            "Do not call any tools, especially shutdown_jarvis, until the user has sent an explicit request in this session. "
            "On startup, stay idle and wait for the user. Do not infer a shutdown request from the system prompt or from silence."
        )

        return types.LiveConnectConfig(
            response_modalities=[types.Modality.AUDIO],
            output_audio_transcription=types.AudioTranscriptionConfig(),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            system_instruction="\n".join(parts),
            tools=[{"function_declarations": TOOL_DECLARATIONS}],
            session_resumption=types.SessionResumptionConfig(),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=_get_voice_name()
                    )
                )
            ),
        )

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})

        print(f"[JARVIS] 🔧 {name}  {args}")
        self.ui.set_state("THINKING")

        if not self._has_user_input:
            self.ui.write_log(f"SYS: Ignored startup tool call: {name}")
            if not self.ui.muted:
                self.ui.set_state("LISTENING")
            return types.FunctionResponse(
                id=fc.id, name=name,
                response={"result": f"Ignored startup tool call: {name}"}
            )

        if name == "save_memory":
            category = args.get("category", "notes")
            key      = args.get("key", "")
            value    = args.get("value", "")
            if key and value:
                update_memory({category: {key: {"value": value}}})
                print(f"[Memory] 💾 save_memory: {category}/{key} = {value}")
            if not self.ui.muted:
                self.ui.set_state("LISTENING")
            return types.FunctionResponse(
                id=fc.id, name=name,
                response={"result": "ok", "silent": True}
            )

        loop   = asyncio.get_event_loop()
        result = "Done."

        try:
            if name == "open_app":
                r = await loop.run_in_executor(None, lambda: open_app(parameters=args, response=None, player=self.ui))
                result = r or f"Opened {args.get('app_name')}."

            elif name == "weather_report":
                r = await loop.run_in_executor(None, lambda: weather_action(parameters=args, player=self.ui))
                result = r or "Weather delivered."

            elif name == "browser_control":
                r = await loop.run_in_executor(None, lambda: browser_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "file_controller":
                r = await loop.run_in_executor(None, lambda: file_controller(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "send_message":
                r = await loop.run_in_executor(None, lambda: send_message(parameters=args, response=None, player=self.ui, session_memory=None))
                result = r or f"Message sent to {args.get('receiver')}."

            elif name == "reminder":
                r = await loop.run_in_executor(None, lambda: reminder(parameters=args, response=None, player=self.ui))
                result = r or "Reminder set."

            elif name == "youtube_video":
                r = await loop.run_in_executor(None, lambda: youtube_video(parameters=args, response=None, player=self.ui))
                result = r or "Done."

            elif name == "screen_process":
                threading.Thread(
                    target=screen_process,
                    kwargs={"parameters": args, "response": None,
                            "player": self.ui, "session_memory": None},
                    daemon=True
                ).start()
                result = "Vision module activated. Stay completely silent — vision module will speak directly."

            elif name == "computer_settings":
                r = await loop.run_in_executor(None, lambda: computer_settings(parameters=args, response=None, player=self.ui))
                result = r or "Done."

            elif name == "desktop_control":
                r = await loop.run_in_executor(None, lambda: desktop_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "code_helper":
                r = await loop.run_in_executor(None, lambda: code_helper(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "dev_agent":
                r = await loop.run_in_executor(None, lambda: dev_agent(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "learning_assistant":
                r = await loop.run_in_executor(None, lambda: learning_assistant(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "agent_task":
                from agent.task_queue import get_queue, TaskPriority
                priority_map = {"low": TaskPriority.LOW, "normal": TaskPriority.NORMAL, "high": TaskPriority.HIGH}
                priority = priority_map.get(args.get("priority", "normal").lower(), TaskPriority.NORMAL)
                task_id  = get_queue().submit(goal=args.get("goal", ""), priority=priority, speak=self.speak)
                result   = f"Task started (ID: {task_id})."

            elif name == "web_search":
                r = await loop.run_in_executor(None, lambda: web_search_action(parameters=args, player=self.ui))
                result = r or "Done."
            elif name == "file_processor":
                if not args.get("file_path") and self.ui.current_file:
                    args["file_path"] = self.ui.current_file
                r = await loop.run_in_executor(
                    None,
                    lambda: file_processor(parameters=args, player=self.ui, speak=self.speak)
                )
                result = r or "Done."

            elif name == "computer_control":
                r = await loop.run_in_executor(None, lambda: computer_control(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "game_updater":
                r = await loop.run_in_executor(None, lambda: game_updater(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "game_dev_tool":
                r = await loop.run_in_executor(None, lambda: game_dev_tool(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "story_writer":
                r = await loop.run_in_executor(None, lambda: story_writer(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "design_tool":
                r = await loop.run_in_executor(None, lambda: design_tool(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "version_control":
                r = await loop.run_in_executor(None, lambda: version_control(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "build_deploy":
                r = await loop.run_in_executor(None, lambda: build_deploy(parameters=args, player=self.ui, speak=self.speak))
                result = r or "Done."

            elif name == "flight_finder":
                r = await loop.run_in_executor(None, lambda: flight_finder(parameters=args, player=self.ui))
                result = r or "Done."

            elif name == "analytics":
                analytics = JarvisAnalytics()
                action = args.get("action", "report")
                if action == "report":
                    result = analytics.generate_report()
                elif action == "usage_summary":
                    result = str(analytics.get_usage_summary(args.get("days", 7)))
                elif action == "command_effectiveness":
                    result = str(analytics.get_command_effectiveness())
                elif action == "task_completion":
                    result = str(analytics.get_task_completion_rate())
                elif action == "most_used":
                    result = str(analytics.get_most_used_features())
                else:
                    result = "Unknown analytics action"

            elif name == "scheduler":
                scheduler = SmartScheduler()
                action = args.get("action", "list_tasks")
                if action == "schedule":
                    task_id = scheduler.schedule_task(
                        args.get("title", "Unnamed Task"),
                        args.get("description", ""),
                        args.get("due_date", ""),
                        args.get("priority", "normal")
                    )
                    result = f"Task scheduled (ID: {task_id})"
                elif action == "recurring":
                    task_id = scheduler.schedule_recurring(
                        args.get("title", "Recurring Task"),
                        args.get("frequency", "daily"),
                        args.get("description", "")
                    )
                    result = f"Recurring task created (ID: {task_id})"
                elif action == "list_tasks":
                    tasks = get_db().get_pending_tasks()
                    result = f"Pending tasks: {len(tasks)}\n" + "\n".join([f"• {t.get('title')}" for t in tasks[:5]])
                elif action == "complete_task":
                    task_id = args.get("task_id")
                    if task_id:
                        get_db().complete_task(task_id)
                        result = "Task marked complete"
                    else:
                        result = "Task ID required"
                else:
                    result = "Unknown scheduler action"

            elif name == "daily_briefing":
                result = daily_briefing(parameters=args, player=self.ui)

            elif name == "secretary_workflow":
                result = secretary_workflow(parameters=args, player=self.ui)

            elif name == "voice_learning":
                learner = VoiceCommandLearner()
                action = args.get("action", "report")
                if action == "suggestions":
                    result = str(learner.get_command_suggestions(args.get("partial_cmd", "")))
                elif action == "shortcuts":
                    result = str(learner.get_personalized_shortcuts())
                elif action == "style":
                    result = str(learner.get_optimal_response_style())
                elif action == "predictions":
                    result = str(learner.predict_next_action())
                elif action == "report":
                    result = str(learner.get_learning_report())
                else:
                    result = "Unknown voice learning action"

            elif name == "emergency":
                emergency = EmergencyProtocol()
                action = args.get("action", "diagnostic")
                if action == "panic":
                    result = emergency.trigger_panic_button()
                    self.speak(result)
                elif action == "shutdown":
                    result = emergency.emergency_shutdown()
                    self.speak(result)
                elif action == "diagnostic":
                    result = str(emergency.system_diagnostic())
                elif action == "recovery_options":
                    result = "\n".join(emergency.get_quick_recovery_options())
                elif action == "alert":
                    emergency.send_alert(
                        args.get("action", "general"),
                        args.get("message", "No message"),
                        args.get("severity", "info")
                    )
                    result = "Alert logged"
                else:
                    result = "Unknown emergency action"

            elif name == "context_info":
                context = ContextManager()
                action = args.get("action", "context")
                if action == "context":
                    result = str(context.current_context)
                elif action == "topics":
                    result = str(context.get_topics_summary())
                elif action == "preferences":
                    result = str(context.get_user_preferences())
                elif action == "conversation_history":
                    history = context.get_conversation_history(args.get("limit", 5))
                    result = "\n".join([f"User: {h.get('user', '')[:60]}\nAssistant: {h.get('ai', '')[:60]}\n" for h in history])
                else:
                    result = "Unknown context action"

            elif name == "database_stats":
                action = args.get("action", "stats")
                db = get_db()
                if action == "stats":
                    result = str(db.get_statistics())
                elif action == "export":
                    output_path = args.get("output_path", str(Path.home() / "jarvis_export.json"))
                    db.export_data(output_path)
                    result = f"Data exported to {output_path}"
                elif action == "backup":
                    backup_path = get_db().db_path.parent / f"jarvis_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                    db.backup_database(str(backup_path))
                    result = f"Backup created at {backup_path}"
                else:
                    result = "Unknown database action"

            elif name == "multi_search":
                search_engine = MultiSearchEngine()
                action = args.get("action", "search")
                if action == "search":
                    results = await search_engine.search_all_engines(
                        args.get("query", ""),
                        args.get("num_results", 10),
                        args.get("engines", None)
                    )
                    result = f"Search completed. Found results from {len(results.get('sources', {}))} engines."
                elif action == "news":
                    results = search_engine.search_news(args.get("query", ""), args.get("num_results", 10))
                    result = f"Found {len(results)} news articles."
                elif action == "images":
                    results = search_engine.search_images(args.get("query", ""), args.get("num_results", 10))
                    result = f"Found {len(results)} images."
                elif action == "videos":
                    results = search_engine.search_videos(args.get("query", ""), args.get("num_results", 10))
                    result = f"Found {len(results)} videos."
                elif action == "research_papers":
                    results = search_engine.search_research_papers(args.get("query", ""))
                    result = "Research papers search completed."
                elif action == "trending":
                    results = search_engine.get_trending_topics()
                    result = f"Trending topics: {', '.join(results[:5])}"
                elif action == "advanced_research":
                    results = search_engine.advanced_research(args.get("query", ""), args.get("depth", "medium"))
                    result = f"Advanced research completed on '{results.get('topic', '')}'"
                else:
                    result = "Unknown search action"

            elif name == "ai_gateway":
                ai_gateway = AIGateway()
                action = args.get("action", "openai")
                if action == "openai":
                    response = ai_gateway.query_openai(
                        args.get("prompt", ""),
                        args.get("model", "gpt-4-turbo")
                    )
                    result = response.get("response", "No response")
                elif action == "claude":
                    response = ai_gateway.query_claude(
                        args.get("prompt", ""),
                        args.get("model", "claude-3-opus-20240229")
                    )
                    result = response.get("response", "No response")
                elif action == "cohere":
                    response = ai_gateway.query_cohere(
                        args.get("prompt", ""),
                        args.get("model", "command-r-plus")
                    )
                    result = response.get("response", "No response")
                elif action == "compare":
                    response = ai_gateway.compare_ai_responses(args.get("prompt", ""))
                    result = f"Compared {len(response.get('responses', {}))} AI providers."
                elif action == "consensus":
                    response = ai_gateway.multi_ai_consensus(args.get("prompt", ""))
                    result = f"Consensus analysis: {response.get('consensus_statement', '')}"
                elif action == "performance_report":
                    response = ai_gateway.get_ai_performance_report()
                    result = f"AI Performance Report: {len(response.get('providers', {}))} providers analyzed."
                elif action == "batch_query":
                    responses = ai_gateway.batch_query(args.get("prompts", []))
                    result = f"Batch query completed: {len(responses)} responses."
                else:
                    result = "Unknown AI gateway action"

            elif name == "ml_trainer":
                ml_trainer = MLTrainer()
                action = args.get("action", "train_all")
                if action == "train_all":
                    result = str(ml_trainer.train_all_models())
                elif action == "train_classifier":
                    result = str(ml_trainer.train_command_classifier())
                elif action == "train_optimizer":
                    result = str(ml_trainer.train_response_optimizer())
                elif action == "train_profiler":
                    result = str(ml_trainer.train_user_profiler())
                elif action == "train_predictor":
                    result = str(ml_trainer.train_predictive_engine())
                elif action == "performance":
                    result = str(ml_trainer.get_model_performance())
                elif action == "export":
                    result = str(ml_trainer.export_trained_models())
                elif action == "load":
                    result = str(ml_trainer.load_trained_models())
                elif action == "insights":
                    result = str(ml_trainer.get_learning_insights())
                else:
                    result = "Unknown ML trainer action"

            elif name == "research":
                research_tool = ResearchAggregator()
                action = args.get("action", "comprehensive")
                if action == "comprehensive":
                    result = str(research_tool.comprehensive_research(
                        args.get("topic", ""),
                        args.get("depth", "deep")
                    ))
                elif action == "compare_sources":
                    result = str(research_tool.compare_sources(
                        args.get("topic", ""),
                        args.get("num_sources", 5)
                    ))
                elif action == "credibility":
                    result = str(research_tool.analyze_source_credibility(args.get("url", "")))
                elif action == "cross_reference":
                    result = str(research_tool.cross_reference_claims(args.get("claim", "")))
                elif action == "trends":
                    result = str(research_tool.identify_trends(args.get("topic", "")))
                elif action == "expert_consensus":
                    result = str(research_tool.expert_consensus(args.get("topic", "")))
                elif action == "report":
                    result = research_tool.research_report_generator(
                        args.get("topic", ""),
                        args.get("format", "text")
                    )
                elif action == "briefing":
                    result = str(research_tool.create_research_briefing(args.get("topics", [])))
                else:
                    result = "Unknown research action"

            elif name == "automation_request":
                action = args.get("action", "send")
                if action == "send":
                    if self.automation_sender:
                        result = str(self.automation_sender.send_improvement_request(args.get("note", "")))
                    else:
                        result = "Automation sender not configured"
                elif action == "status":
                    if self.automation_sender and getattr(self.automation_sender, 'queue_path', None):
                        qp = self.automation_sender.queue_path
                        try:
                            if os.path.exists(qp):
                                with open(qp, 'r', encoding='utf-8') as f:
                                    q = json.load(f)
                                result = f"Queued entries: {len(q)}"
                            else:
                                result = "No queued entries"
                        except Exception as e:
                            result = f"Queue read error: {e}"
                    else:
                        result = "No automation sender or queue configured"
                else:
                    result = "Unknown automation action"

            elif name == "shutdown_jarvis":
                if self._session_started_at is not None:
                    elapsed = (datetime.now() - self._session_started_at).total_seconds()
                    if elapsed < _LIVE_STARTUP_GUARD_SECONDS:
                        self.ui.write_log("SYS: Ignored shutdown request during startup warmup.")
                        if not self.ui.muted:
                            self.ui.set_state("LISTENING")
                        return types.FunctionResponse(
                            id=fc.id, name=name,
                            response={"result": "Shutdown ignored during startup warmup."}
                        )
                if not self._has_user_input or not _is_explicit_shutdown_request(self._last_user_text):
                    self.ui.write_log("SYS: Ignored shutdown request without explicit user intent.")
                    if not self.ui.muted:
                        self.ui.set_state("LISTENING")
                    return types.FunctionResponse(
                        id=fc.id, name=name,
                        response={"result": "Shutdown ignored: explicit user request required."}
                    )
                self.ui.write_log("SYS: Shutdown requested.")
                self.speak("Goodbye, sir.")
                def _shutdown():
                    import time, os
                    time.sleep(1)
                    os._exit(0)
                threading.Thread(target=_shutdown, daemon=True).start()

            else:
                result = f"Unknown tool: {name}"

        except Exception as e:
            result = f"Tool '{name}' failed: {e}"
            traceback.print_exc()
            self.speak_error(name, str(e))

        if not self.ui.muted:
            self.ui.set_state("LISTENING")

        print(f"[JARVIS] 📤 {name} → {str(result)[:80]}")
        return types.FunctionResponse(
            id=fc.id, name=name,
            response={"result": result}
        )

    async def _send_realtime(self):
        while True:
            if not self.out_queue or not self.session:
                await asyncio.sleep(0.1)
                continue
            msg = await self.out_queue.get()
            await self.session.send_realtime_input(
                audio=types.Blob(
                    data=msg["data"],
                    mime_type="audio/pcm;rate=16000",
                )
            )

    async def _listen_audio(self):
        print("[JARVIS] 🎤 Mic started")
        loop = asyncio.get_running_loop()

        def callback(indata, frames, time_info, status):
            if status:
                print(f"[JARVIS] ⚠️ Mic status: {status}")
            with self._speaking_lock:
                jarvis_speaking = self._is_speaking
            if not jarvis_speaking and not self.ui.muted and self.out_queue:
                try:
                    loop.call_soon_threadsafe(
                        self._queue_microphone_audio,
                        indata.tobytes(),
                    )
                except RuntimeError:
                    return

        last_error = None
        while True:
            try:
                with sd.InputStream(
                    samplerate=SEND_SAMPLE_RATE,
                    channels=CHANNELS,
                    dtype="int16",
                    blocksize=CHUNK_SIZE,
                    callback=callback,
                ):
                    if last_error is not None:
                        self.ui.write_log("SYS: Microphone connection restored.")
                        if not self.ui.muted:
                            self.ui.set_state("LISTENING")
                    last_error = None
                    print("[JARVIS] 🎤 Mic stream open")
                    while True:
                        await asyncio.sleep(0.1)
            except Exception as e:
                error = f"{type(e).__name__}: {e}"
                if error != last_error:
                    self.ui.write_log(f"ERR: Microphone unavailable: {error}")
                    print(f"[JARVIS] ❌ Mic: {error}")
                    self.ui.set_state("MIC ERROR")
                last_error = error
                await asyncio.sleep(5)

    def _queue_microphone_audio(self, data: bytes):
        queue = self.out_queue
        if queue is None:
            return
        try:
            queue.put_nowait({"data": data})
        except asyncio.QueueFull:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            queue.put_nowait({"data": data})

    async def _receive_audio(self):
        print("[JARVIS] 👂 Recv started")
        out_buf, in_buf = [], []

        try:
            while True:
                if not self.session:
                    await asyncio.sleep(0.1)
                    continue
                async for response in self.session.receive():

                    if response.data and self.audio_in_queue:
                        if self._turn_done_event and self._turn_done_event.is_set():
                            self._turn_done_event.clear()
                        try:
                            self.audio_in_queue.put_nowait(response.data)
                        except Exception:
                            pass

                    if response.server_content:
                        sc = response.server_content

                        if sc.output_transcription and sc.output_transcription.text:
                            txt = _clean_transcript(sc.output_transcription.text)
                            if txt:
                                out_buf.append(txt)

                        if sc.input_transcription and sc.input_transcription.text:
                            txt = _clean_transcript(sc.input_transcription.text)
                            if txt:
                                in_buf.append(txt)

                        if sc.turn_complete:
                            if self._turn_done_event:
                                self._turn_done_event.set()

                            full_in = " ".join(in_buf).strip()
                            if full_in:
                                self._last_user_text = full_in
                                self._has_user_input = True
                                self.ui.write_log(f"You: {full_in}")
                            in_buf = []

                            full_out = " ".join(out_buf).strip()
                            if full_out:
                                self.ui.write_log(f"Assistant: {full_out}")
                                if full_in:
                                    asyncio.create_task(self._log_turn_async(full_in, full_out))
                            out_buf = []

                    if response.tool_call and response.tool_call.function_calls and self.session:
                        fn_responses = []
                        for fc in response.tool_call.function_calls:
                            print(f"[JARVIS] 📞 {fc.name}")
                            fr = await self._execute_tool(fc)
                            fn_responses.append(fr)
                        await self.session.send_tool_response(
                            function_responses=fn_responses
                        )
        except Exception as e:
            print(f"[JARVIS] ❌ Recv: {e}")
            traceback.print_exc()
            raise

    async def _play_audio(self):
        print("[JARVIS] 🔊 Play started")

        stream = sd.RawOutputStream(
            samplerate=RECEIVE_SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=CHUNK_SIZE,
        )
        stream.start()

        try:
            while True:
                try:
                    if not self.audio_in_queue:
                        await asyncio.sleep(0.1)
                        continue
                    chunk = await asyncio.wait_for(
                        self.audio_in_queue.get(),
                        timeout=0.1
                    )
                except asyncio.TimeoutError:
                    if (
                        self.audio_in_queue
                        and self._turn_done_event
                        and self._turn_done_event.is_set()
                        and self.audio_in_queue.empty()
                    ):
                        self.set_speaking(False)
                        self._turn_done_event.clear()
                    continue
                self.set_speaking(True)
                await asyncio.to_thread(stream.write, chunk)
        except Exception as e:
            print(f"[JARVIS] ❌ Play: {e}")
            raise
        finally:
            self.set_speaking(False)
            stream.stop()
            stream.close()

    async def run(self):
        client = genai.Client(
            api_key=_get_api_key(),
            http_options={"api_version": "v1beta"}
        )

        while True:
            try:
                print("[JARVIS] 🔌 Connecting...")
                self.ui.set_state("THINKING")
                config = self._build_config()

                async with (
                    client.aio.live.connect(model=LIVE_MODEL, config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    self.session        = session
                    self._loop          = asyncio.get_event_loop()
                    self.audio_in_queue = asyncio.Queue()
                    self.out_queue      = asyncio.Queue(maxsize=10)
                    self._turn_done_event = asyncio.Event()
                    self._session_started_at = datetime.now()

                    print("[JARVIS] ✅ Connected.")
                    self.ui.set_state("LISTENING")
                    self.ui.write_log("SYS: JARVIS online.")
                    if not self._startup_check_in_sent:
                        await self._send_startup_check_in()
                        self._startup_check_in_sent = True

                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())

            except Exception as e:
                print(f"[JARVIS] ⚠️ {e}")
                traceback.print_exc()
            self.set_speaking(False)
            self.ui.set_state("THINKING")
            print("[JARVIS] 🔄 Reconnecting in 3s...")
            await asyncio.sleep(3)

    async def _send_startup_check_in(self):
        """Ask the model for a brief returning-user greeting without taking actions."""
        session = self.session
        if session is None:
            raise RuntimeError("Cannot send startup greeting without a live session.")
        context = self.db.get_startup_context()
        if context["has_pending_work"]:
            prompt = (
                "This is a new assistant session. Greet the user warmly, say you remember "
                "their unfinished jobs, briefly mention the pending job titles, and ask "
                "which one to work on first. Do not call tools or change anything."
            )
        elif context["last_conversation_at"]:
            prompt = (
                "This is a new assistant session with a returning user. Greet them warmly, "
                "say you remember them, and ask what job or priority they want help with today. "
                "Do not call tools or change anything."
            )
        else:
            prompt = (
                "Greet the user warmly as their personal assistant and ask what job or priority "
                "you should help with today. Do not call tools or change anything."
            )
        await session.send_client_content(
            turns={"parts": [{"text": prompt}]},
            turn_complete=True,
        )

def main():
    ui = JarvisUI()

    def runner():
        ui.wait_for_api_key()
        jarvis = JarvisLive(ui)
        try:
            asyncio.run(jarvis.run())
        except KeyboardInterrupt:
            print("\n🔴 Shutting down...")
        except Exception as exc:
            ui.set_state("ERROR")
            ui.write_log(f"ERR: JARVIS could not start: {exc}")
            traceback.print_exc()

    threading.Thread(target=runner, daemon=True).start()
    ui.root.mainloop()

if __name__ == "__main__":
    main()