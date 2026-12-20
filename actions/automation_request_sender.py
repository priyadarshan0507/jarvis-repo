"""
Automation Request Sender

Sends periodic improvement requests for JARVIS. Supports:
- GitHub issues (if GITHUB_TOKEN and GITHUB_REPO are configured)
- Webhook POST (if WEBHOOK_URL is configured)
- Local queue file (fallback)

This module composes a short report using recent conversations and basic stats
from the database and attempts to deliver it using available channels.
"""

from __future__ import annotations

import os
import json
import platform
from datetime import datetime
from typing import Any, Dict, Optional

import requests


class AutomationRequestSender:
    def __init__(self, db, ui=None, config_path: str = "config/api_keys.json"):
        self.db = db
        self.ui = ui
        self.config = {}
        try:
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    self.config = json.load(f)
        except Exception:
            self.config = {}

        # Local queue file
        data_dir = getattr(self.db, 'db_path', None)
        self.queue_path = os.path.join(os.path.dirname(__file__), "..", "data", "improvements_queue.json")
        self.queue_path = os.path.abspath(self.queue_path)
        os.makedirs(os.path.dirname(self.queue_path), exist_ok=True)

    def _safe_json(self, value: Any) -> str:
        try:
            return json.dumps(value, indent=2, default=str)
        except Exception:
            return str(value)

    def collect_diagnostics(self) -> Dict[str, Any]:
        diagnostics: Dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "platform": {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "python": platform.python_version(),
            },
            "settings": {},
            "statistics": {},
            "pending_tasks": [],
            "recent_metrics": [],
        }

        try:
            diagnostics["settings"] = {
                "initialized": self.db.get_setting("initialized", False),
                "jarvis_start_time": self.db.get_setting("jarvis_start_time", ""),
            }
        except Exception as e:
            diagnostics["settings_error"] = str(e)

        try:
            diagnostics["statistics"] = self.db.get_statistics()
        except Exception as e:
            diagnostics["statistics_error"] = str(e)

        try:
            diagnostics["pending_tasks"] = self.db.get_pending_tasks()[:10]
        except Exception as e:
            diagnostics["tasks_error"] = str(e)

        try:
            diagnostics["recent_metrics"] = self.db.get_metrics(hours=24)[:20]
        except Exception as e:
            diagnostics["metrics_error"] = str(e)

        return diagnostics

    def collect_sample_conversations(self, limit: int = 6) -> Dict[str, Any]:
        samples = []
        try:
            for row in self.db.get_recent_conversations(limit):
                samples.append(
                    {
                        "timestamp": row.get("timestamp", ""),
                        "user": (row.get("user", "") or "")[:240],
                        "assistant": (row.get("ai", "") or "")[:240],
                    }
                )
        except Exception as e:
            return {"error": str(e), "samples": []}
        return {"samples": samples}

    def build_issue_body(self, extra_note: str = "") -> Dict[str, Any]:
        diagnostics = self.collect_diagnostics()
        samples = self.collect_sample_conversations()
        stats = diagnostics.get("statistics", {})

        body = [
            "# JARVIS Improvement Request",
            f"Generated: {diagnostics['timestamp']}",
            "",
            "## Summary",
            "Automated improvement request created from live usage data.",
            "",
            "## Diagnostics",
            "```json",
            self._safe_json(diagnostics),
            "```",
            "",
            "## Sample Conversations",
            "```json",
            self._safe_json(samples),
            "```",
            "",
            "## Suggested Follow-ups",
            "- Improve the most common failing flows in recent conversations.",
            "- Retrain command interpretation on newer user phrasing.",
            "- Review task and reminder completion reliability.",
        ]

        if extra_note:
            body.extend([
                "",
                "## Extra Note",
                extra_note,
            ])

        title = f"JARVIS improvement request ({stats.get('conversations', 0)} chats)"
        return {
            "title": title,
            "body": "\n".join(body),
            "diagnostics": diagnostics,
            "samples": samples,
        }

    def compose_request(self, extra_note: str = "") -> Dict[str, Any]:
        issue = self.build_issue_body(extra_note=extra_note)
        issue["stats"] = issue.get("diagnostics", {}).get("statistics", {})
        return issue

    def send_via_github(self, repo: str, token: str, title: str, body: str) -> Dict:
        url = f"https://api.github.com/repos/{repo}/issues"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        }
        payload = {"title": title, "body": body, "labels": ["automation", "jarvis"]}
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        return {"status_code": r.status_code, "response": r.json() if r.content else {}}

    def send_via_webhook(self, url: str, payload: Dict) -> Dict:
        try:
            r = requests.post(url, json=payload, timeout=10)
            try:
                data = r.json()
            except Exception:
                data = {"text": r.text}
            return {"status_code": r.status_code, "response": data}
        except Exception as e:
            return {"error": str(e)}

    def queue_local(self, entry: Dict) -> Dict:
        try:
            if os.path.exists(self.queue_path):
                with open(self.queue_path, "r", encoding="utf-8") as f:
                    cur = json.load(f)
            else:
                cur = []
            cur.append(entry)
            with open(self.queue_path, "w", encoding="utf-8") as f:
                json.dump(cur, f, indent=2, default=str)
            return {"queued": True, "path": self.queue_path}
        except Exception as e:
            return {"error": str(e)}

    def send_improvement_request(self, extra_note: str = "") -> Dict:
        payload = self.compose_request(extra_note=extra_note)

        # Try GitHub first
        gh_token = os.environ.get("GITHUB_TOKEN") or self.config.get("github_token")
        gh_repo = os.environ.get("GITHUB_REPO") or self.config.get("github_repo")
        if gh_token and gh_repo:
            try:
                return self.send_via_github(gh_repo, gh_token, payload["title"], payload["body"])
            except Exception as e:
                # fallthrough to webhook/local
                pass

        # Try webhook
        webhook = os.environ.get("WEBHOOK_URL") or self.config.get("webhook_url")
        if webhook:
            try:
                return self.send_via_webhook(webhook, payload)
            except Exception:
                pass

        # Fallback: queue locally
        entry = {"timestamp": datetime.now().isoformat(), "payload": payload}
        return self.queue_local(entry)
