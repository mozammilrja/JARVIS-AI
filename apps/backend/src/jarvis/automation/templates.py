"""Built-in workflow templates (AUTO-011). Instantiated disabled so the user reviews them first."""

from __future__ import annotations

from typing import Any

TEMPLATES: dict[str, dict[str, Any]] = {
    "morning_tech_briefing": {
        "name": "Morning tech briefing",
        "description": "Weekdays 08:00: fetch news sources, then compile the technology briefing.",
        "trigger": {"type": "cron", "expression": "0 8 * * 1-5", "timezone": "local"},
        "dag": {
            "schema_version": "1.0",
            "nodes": [
                {
                    "id": "sync",
                    "type": "tool_call",
                    "tool_name": "intel.sync_sources",
                    "args": {},
                    "timeout_seconds": 180,
                    "retry_policy": {"max_attempts": 3, "backoff_base_sec": 5, "max_backoff_sec": 60},
                },
                {"id": "briefing", "type": "tool_call", "tool_name": "intel.compile_briefing", "args": {}},
            ],
            "edges": [{"from": "sync", "to": "briefing"}],
        },
    },
    "critical_cve_task": {
        "name": "Critical CVE → task",
        "description": "When a critical CVE arrives, create a high-priority task to review it.",
        "trigger": {"type": "event_bus", "topic": "intel.cve.critical", "min_interval_sec": 60},
        "dag": {
            "schema_version": "1.0",
            "nodes": [
                {
                    "id": "create_task",
                    "type": "tool_call",
                    "tool_name": "productivity.tasks_create",
                    "args": {"title": "Review critical CVE: ${trigger.event.title}", "priority": 1},
                }
            ],
            "edges": [],
        },
    },
    "end_of_day_review": {
        "name": "End-of-day review",
        "description": "Weekdays 18:00: summarise open tasks with the local model and save it as a note.",
        "trigger": {"type": "cron", "expression": "0 18 * * 1-5", "timezone": "local"},
        "dag": {
            "schema_version": "1.0",
            "nodes": [
                {"id": "open_tasks", "type": "tool_call", "tool_name": "productivity.tasks_list", "args": {}},
                {
                    "id": "has_tasks",
                    "type": "condition",
                    "expression": "steps.open_tasks.output.tasks.length > 0",
                },
                {
                    "id": "summary",
                    "type": "agent_task",
                    "prompt": "Write a short end-of-day review (max 8 bullet points) of these tasks, grouped by"
                    " status, flagging overdue ones:\n${steps.open_tasks.output.tasks}",
                    "max_tokens": 400,
                },
                {
                    "id": "save",
                    "type": "tool_call",
                    "tool_name": "productivity.notes_create",
                    "args": {
                        "title": "End-of-day review",
                        "markdown_body": "${steps.summary.output.text}",
                        "tags": ["review"],
                    },
                },
            ],
            "edges": [
                {"from": "open_tasks", "to": "has_tasks"},
                {"from": "has_tasks", "to": "summary"},
                {"from": "summary", "to": "save"},
            ],
        },
    },
}
