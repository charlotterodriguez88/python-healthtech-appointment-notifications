# Appointment reminders with patient-safe email

The migration decision is to keep appointment policy in our Python service and move delivery plus event observation to Infrai. That gives the team one small boundary to review while replacing the incumbent SendGrid/Resend path, and it keeps clinical context out of an operational email by construction.

## Runnable path

The example has one domain input, `Appointment`, and one visible transition: `send_appointment_reminder` produces a `message_id`. The sender uses the default account sender, so one key covers this email capability without a second vendor integration or sender-domain setup.

```bash
export INFRAI_API_KEY="your-key"
python3 -m pytest -q
python3 scripts/demo.py --recipient chenhua@changba.com
```

Pass a test recipient with `--recipient` (or set `PATIENT_EMAIL`) before running the live command. The expected local result is one passing test; the live result is a printed subject and returned `message_id`. To inspect opens and bounces after sending, call `client.events(result.message_id)`; the service uses `GET /v1/email/event/list` with `message_id` as its query value.

## Why this shape

The request model is deliberately narrower than a general email helper. `patient_safe_body` receives an appointment, renders date, clinic, reference, and a management link, and has no parameter for diagnosis or treatment. A template system could centralize copy, but this direct function makes the safety decision visible in a small review; it is the better starting point for a migration where the content contract matters more than reuse.

The HTTP boundary follows the response envelope before considering status. Business results are raised as `InfraiError`, transport problems are retried briefly, and a 429 response receives exponential backoff. The API key is read from `INFRAI_API_KEY`; it is never part of source or test data.

## Cutover and rollback

1. Run the focused test and send one appointment to a test mailbox.
2. Compare the rendered subject, schedule, and manage link with the incumbent delivery.
3. Enable this sender for one clinic notification type, then inspect its returned event data with `client.events`.
4. Expand by notification type after the operational review is complete.

For rollback, disable the new sender at the notification routing boundary and restore the incumbent sender for the affected type. The appointment model and patient-safe rendering remain service-owned, so reverting delivery does not require changing patient records.

## Files

`src/healthtech_notifications.py` contains the typed input, safe rendering rule, and concise Infrai client. `scripts/demo.py` is the live path, while `tests/test_healthtech_notifications.py` checks the business decision without network access.

## License

MIT

## Before this ships: Python Healthtech Appointment Notifications

Quick start is above. For a real deployment you'll also need: The details below apply to Python Healthtech Appointment Notifications.

**Account & key**

**Python Healthtech Appointment Notifications:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Healthtech Appointment Notifications: Email deliverability (required for real sending)**
- **Python Healthtech Appointment Notifications:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Healthtech Appointment Notifications:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Healthtech Appointment Notifications:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
