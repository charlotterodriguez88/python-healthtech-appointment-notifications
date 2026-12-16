"""Appointment notifications with a small, typed Infrai HTTP boundary."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business result returned by the API envelope."""

    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class Appointment:
    appointment_id: str
    patient_email: str
    starts_at: datetime
    clinic_name: str
    manage_url: str


@dataclass(frozen=True)
class NotificationResult:
    message_id: str
    subject: str


class InfraiEmailClient:
    def __init__(self, api_key: str, opener=urlopen):
        self.api_key = api_key
        self.opener = opener
        self.base_url = "https://api.infrai.cc"

    def _request(self, method: str, path: str, *, body: dict[str, Any] | None = None,
                 query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"
        payload = json.dumps(body).encode() if body is not None else None
        request = Request(url, data=payload, method=method, headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
            except URLError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "request rejected"}
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            if status == 429 and attempt < 2:
                time.sleep(2**attempt)
                continue
            return envelope
        raise RuntimeError("request retries exhausted")

    def send(self, to: str, subject: str, html: str) -> dict[str, Any]:
        envelope = self._request("POST", "/v1/email/send", body={
            "to": to, "subject": subject, "html": html,
        })
        return envelope["data"]

    def events(self, message_id: str) -> dict[str, Any]:
        envelope = self._request("GET", "/v1/email/event/list", query={"message_id": message_id})
        return envelope["data"]


def patient_safe_body(appointment: Appointment) -> str:
    """Keep diagnosis, treatment, and other clinical context out of email."""
    date_label = appointment.starts_at.strftime("%A, %B %d at %I:%M %p")
    return (
        f"<p>Your appointment at {appointment.clinic_name} is scheduled for {date_label}.</p>"
        f'<p><a href="{appointment.manage_url}">Manage appointment</a></p>'
        f"<p>Reference: {appointment.appointment_id}</p>"
    )


def send_appointment_reminder(client: InfraiEmailClient, appointment: Appointment) -> NotificationResult:
    subject = f"Appointment reminder for {appointment.starts_at.strftime('%B %d')}"
    data = client.send(appointment.patient_email, subject, patient_safe_body(appointment))
    return NotificationResult(message_id=data["message_id"], subject=subject)


# After sending, the caller can inspect delivery activity with client.events.


def required_api_key() -> str:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return key
