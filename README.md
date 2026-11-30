# Uruvela Journeys

A single-page B2B lead-generation website for travel agents and tour operators arranging Bihar itineraries.

## Run locally

```powershell
cd D:\study\bihar_b2b_tours
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Manage enquiries at `http://127.0.0.1:8000/admin/`.

## Enable email notifications on Render Free

Render Free blocks outbound SMTP ports, so the app sends through Brevo's HTTPS
transactional email API instead. Create a Brevo API key, set `BREVO_API_KEY`
in Render Environment Variables, and redeploy. The sender address must be
verified in Brevo. The API key must never be committed to Git.

## Before launch

Use `.env.example` as a reference and set the listed values in your deployment platform's environment settings (or your local shell). Set a secure `DJANGO_SECRET_KEY`, your real `SALES_EMAIL`, email provider credentials, and allowed domain names. The local default prints email messages to the terminal.

## Deploy to Render

The `render.yaml` Blueprint creates a free Django web service, collects static
files, and applies database migrations at startup. Push the repository to
GitHub, then in Render choose **New → Blueprint** and connect this repository.
When prompted, enter the Hostinger `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD`.
The Blueprint sets the remaining SMTP values and generates `DJANGO_SECRET_KEY`.

This deployment keeps the existing SQLite database and does not require
PostgreSQL. Render's free web service has temporary storage, so Django admin
enquiry records can be lost when the service restarts, redeploys, or spins
down. SMTP email is sent separately and does not depend on retaining those
database records.
