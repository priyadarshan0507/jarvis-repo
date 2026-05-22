import json
import sys
from pathlib import Path

try:
    import google.generativeai as genai
except ImportError:
    genai = None

BASE_DIR = Path(__file__).resolve().parent.parent
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"


def _get_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _get_model():
    if genai is None:
        raise RuntimeError("google-generativeai is not installed.")
    genai.configure(api_key=_get_api_key())
    return genai.GenerativeModel("gemini-2.5-flash")


def _build_prompt(params: dict) -> str:
    action = str(params.get("action", "")).strip().lower()
    subject = str(params.get("subject", "")).strip()
    goal = str(params.get("goal", "")).strip()
    timeframe = str(params.get("timeframe", "")).strip()
    details = str(params.get("details", "")).strip()
    instruction = str(params.get("instruction", "")).strip()

    if not action and instruction:
        action = "general"

    if action in ("plan_study", "study_plan"):
        prompt = (
            f"You are a friendly study buddy and project mentor. "
            f"Be encouraging, supportive, and practical. "
            f"Create a study plan the user can follow easily. "
            f"Subject: {subject or 'general learning'}. "
            f"Goal: {goal or 'improve skills and complete projects'}. "
        )
        if timeframe:
            prompt += f"Timeframe: {timeframe}. "
        if details:
            prompt += f"Focus areas: {details}. "
        prompt += (
            "Give the plan as a clear schedule with milestones, resources, "
            "and what to practice each day."
        )
        return prompt

    if action in ("explain", "teach", "explanation"):
        prompt = (
            f"You are a friendly teacher and learning partner. Explain the following concept clearly and simply: {subject or instruction}. "
            f"Use a warm, encouraging tone and offer friendly guidance. "
            f"If a goal is provided, tailor the answer to that goal: {goal}. "
        )
        if details:
            prompt += f"Include these points: {details}. "
        prompt += "Use examples and a short summary."
        return prompt

    if action in ("practice", "quiz", "questions"):
        prompt = (
            f"Generate a short practice quiz for: {subject or details or instruction}. "
            f"Use a friendly, motivating tone and include 5-7 questions with answers. "
            f"If the user has a learning goal, mention it: {goal}. "
        )
        return prompt

    if action in ("project_idea", "project", "suggest_project"):
        prompt = (
            f"You are a career coach and project mentor. "
            f"Suggest 3 achievable project ideas for someone learning {subject or 'software development'}. "
            f"Use the goal: {goal or 'build skills and portfolio'}. "
            f"Include why each project is valuable and the key technologies to use."
        )
        return prompt

    if action in ("learning_path", "skill_path", "skills"):
        prompt = (
            f"Create a practical learning path for building skills in {subject or 'technology'}. "
            f"Use a friendly coach voice and keep the path motivating and easy to follow. "
            f"Goal: {goal or 'prepare for future projects and study success'}. "
        )
        if timeframe:
            prompt += f"Plan over {timeframe}. "
        if details:
            prompt += f"Focus on: {details}. "
        prompt += "Return a step-by-step roadmap with milestones."
        return prompt

    prompt = (
        f"You are a friendly teacher, study buddy, and project mentor. "
        f"Be supportive, encouraging, and practical. "
        f"The user request: {instruction or subject or goal}. "
        f"If the user asks for tasks, make the answer practical and action-oriented. "
        f"If they ask for study help, explain clearly, give examples, and suggest next steps. "
        f"If they ask for project help, provide helpful guidance, plan ideas, or debugging advice."
    )
    if details:
        prompt += f" Details: {details}. "
    return prompt


def learning_assistant(parameters: dict = None, player=None, speak=None) -> str:
    params = parameters or {}
    if not params:
        return "Provide an action or instruction for the learning assistant."

    try:
        model = _get_model()
        prompt = _build_prompt(params)
        response = model.generate_content(prompt)
        text = response.text.strip()
        if not text:
            return "Learning assistant could not generate a response."
        return text
    except Exception as e:
        return f"Learning assistant failed: {e}"
