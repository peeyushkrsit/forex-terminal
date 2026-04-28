"""
Slack Notification service for the BPMN Dashboard.
Uses httpx (already in requirements) to POST to an incoming webhook URL.
Webhook URL is read from environment / config – never hardcoded.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

_SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")


def _build_anomaly_message(
    process_name: str,
    anomaly_type: str,
    severity: str,
    confidence: float,
    description: str,
    process_key: str = "",
) -> dict:
    """Build a Slack Block Kit message for an anomaly notification."""
    severity_emoji = {
        "CRITICAL": "🔴",
        "HIGH": "🟠",
        "MEDIUM": "🟡",
        "LOW": "🔵",
    }.get(severity, "⚪")

    return {
        "text": f"{severity_emoji} BPMN Anomaly Detected – {process_name}",
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{severity_emoji} Process Anomaly – {severity} Severity",
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Process:*\n{process_name}"},
                    {"type": "mrkdwn", "text": f"*Anomaly Type:*\n{anomaly_type}"},
                    {"type": "mrkdwn", "text": f"*Severity:*\n{severity}"},
                    {
                        "type": "mrkdwn",
                        "text": f"*Confidence:*\n{confidence:.0%}",
                    },
                ],
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Details:*\n{description}"},
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Detected at {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Process key: {process_key}",
                    }
                ],
            },
        ],
    }


async def send_anomaly_alert(
    process_name: str,
    anomaly_type: str,
    severity: str,
    confidence: float,
    description: str,
    process_key: str = "",
    webhook_url: Optional[str] = None,
) -> bool:
    """
    Send an anomaly alert to Slack.

    Returns True on success, False on failure (never raises – safe failure).
    """
    url = webhook_url or _SLACK_WEBHOOK_URL
    if not url:
        logger.debug("SLACK_WEBHOOK_URL not configured; skipping notification.")
        return False

    payload = _build_anomaly_message(
        process_name=process_name,
        anomaly_type=anomaly_type,
        severity=severity,
        confidence=confidence,
        description=description,
        process_key=process_key,
    )

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                logger.info("Slack alert sent for process '%s'.", process_name)
                return True
            logger.warning(
                "Slack webhook returned status %d: %s", resp.status_code, resp.text
            )
            return False
    except Exception as exc:
        logger.error("Failed to send Slack alert: %s", exc)
        return False
