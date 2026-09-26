"""
Bonus AI feature: auto-tag task priority from its title/description.

This uses a lightweight keyword-scoring heuristic so the feature works
out-of-the-box with zero external dependencies or API keys. In a real
deployment this function is the natural seam to swap in a call to an LLM
API (e.g. the Anthropic Messages API) -- prompt it with the task title and
description and ask it to classify priority as Low/Medium/High, then parse
the structured response. The call site (routers/tasks.py) does not need to
change if you make that swap.
"""

from app.models import TaskPriorityEnum

HIGH_PRIORITY_KEYWORDS = {
    "urgent", "asap", "critical", "blocker", "blocking", "outage", "down",
    "production", "security", "breach", "immediately", "emergency", "sev1", "sev-1",
}
LOW_PRIORITY_KEYWORDS = {
    "someday", "minor", "nice to have", "nice-to-have", "cosmetic", "typo",
    "low priority", "cleanup", "backlog", "eventually",
}


def auto_tag_priority(title: str, description: str | None = None) -> TaskPriorityEnum:
    text = f"{title} {description or ''}".lower()

    if any(keyword in text for keyword in HIGH_PRIORITY_KEYWORDS):
        return TaskPriorityEnum.high
    if any(keyword in text for keyword in LOW_PRIORITY_KEYWORDS):
        return TaskPriorityEnum.low
    return TaskPriorityEnum.medium
