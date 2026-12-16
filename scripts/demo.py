import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.healthtech_notifications import (
    Appointment,
    InfraiEmailClient,
    required_api_key,
    send_appointment_reminder,
)


parser = argparse.ArgumentParser(description="Send an appointment reminder")
parser.add_argument(
    "--recipient",
    default=os.environ.get("PATIENT_EMAIL"),
    help="test recipient (or set PATIENT_EMAIL)",
)
args = parser.parse_args()
if not args.recipient:
    parser.error("--recipient or PATIENT_EMAIL is required")


appointment = Appointment(
    appointment_id="apt-demo-204",
    patient_email=args.recipient,
    starts_at=datetime(2026, 11, 4, 15, 30, tzinfo=timezone.utc),
    clinic_name="Harbor Health",
    manage_url="https://clinic.example/appointments/apt-demo-204",
)

result = send_appointment_reminder(InfraiEmailClient(required_api_key()), appointment)
print({"message_id": result.message_id, "subject": result.subject})
