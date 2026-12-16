from datetime import datetime, timezone

from src.healthtech_notifications import Appointment, patient_safe_body


def test_reminder_contains_schedule_but_no_clinical_details():
    appointment = Appointment(
        appointment_id="apt-7",
        patient_email="patient@example.com",
        starts_at=datetime(2026, 11, 4, 15, 30, tzinfo=timezone.utc),
        clinic_name="Harbor Health",
        manage_url="https://clinic.example/appointments/apt-7",
    )

    body = patient_safe_body(appointment)

    assert "Wednesday, November 04" in body
    assert "Manage appointment" in body
    assert "diagnosis" not in body.lower()
    assert "treatment" not in body.lower()
