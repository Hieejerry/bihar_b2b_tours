from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import logging

from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from .forms import EnquiryForm


DESTINATION_GALLERY_FOLDERS = ("bodh-gaya", "rajgir", "nalanda", "vaishali & Kesariya")
SUPPORTED_IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}
logger = logging.getLogger(__name__)


@require_GET
def gallery_manifest(request):
    """Return the local image files for every destination gallery."""
    gallery_root = Path(settings.BASE_DIR) / "static" / "images" / "destinations"
    galleries = {}
    for destination in DESTINATION_GALLERY_FOLDERS:
        folder = gallery_root / destination
        if not folder.exists():
            galleries[destination] = []
            continue
        galleries[destination] = [
            f"{settings.STATIC_URL}images/destinations/{quote(destination)}/{quote(image.name)}"
            for image in sorted(folder.iterdir(), key=lambda item: item.name.casefold())
            if image.is_file() and image.suffix.lower() in SUPPORTED_IMAGE_TYPES
        ]
    return JsonResponse(galleries)


@require_http_methods(["GET", "POST"])
def home(request):
    if request.method == "POST":
        form = EnquiryForm(request.POST)
        if form.is_valid():
            enquiry = form.save()
            send_enquiry_emails(enquiry)
            messages.success(
                request,
                "Thank you. Your B2B requirement has been received. Our team will contact you shortly.",
            )
            return redirect(f"{reverse('home')}#enquiry")
        messages.error(request, "Please correct the highlighted fields and submit again.")
    else:
        form = EnquiryForm()
    return render(request, "home.html", {"form": form})


def send_enquiry_emails(enquiry):
    """Send notifications through Brevo's HTTPS API on port 443."""
    details = f"""
New B2B quote request

Agent: {enquiry.name}
Company: {enquiry.company_name}
Email: {enquiry.email}
Phone: {enquiry.phone}
Location: {enquiry.city_country}
Dates: {enquiry.travel_start_date} to {enquiry.travel_end_date or 'Not specified'}
Guests: {enquiry.guests}
Destinations: {enquiry.destinations}
Tour type: {enquiry.tour_type}
Hotels: {enquiry.hotel_category}
Transport: {enquiry.transport}
Requirements: {enquiry.requirements}
""".strip()
    if not settings.BREVO_API_KEY:
        logger.error("BREVO_API_KEY is not configured; enquiry email was not sent")
        return

    sender_name, sender_email = _split_sender(settings.DEFAULT_FROM_EMAIL)
    try:
        _send_brevo_email(
            subject=f"New B2B enquiry - {enquiry.company_name}",
            body=details,
            recipient=settings.SALES_EMAIL,
            recipient_name="Uruvela Journeys sales",
            reply_to=enquiry.email,
            sender_name=sender_name,
            sender_email=sender_email,
        )
        reply = f"""
Dear {enquiry.name},

Thank you for contacting Uruvela Journeys. We have received your Bihar tour requirement for {enquiry.guests} guest(s) and will share a B2B quotation shortly.

Regards,
Uruvela Journeys
""".strip()
        _send_brevo_email(
            subject="We received your B2B tour requirement",
            body=reply,
            recipient=enquiry.email,
            recipient_name=enquiry.name,
            sender_name=sender_name,
            sender_email=sender_email,
        )
    except Exception:
        logger.exception("Could not send enquiry emails for enquiry id=%s", enquiry.pk)


def _split_sender(value):
    """Return Brevo's separate sender name and email fields."""
    if "<" in value and value.endswith(">"):
        name, email = value.rsplit("<", 1)
        return name.strip(), email[:-1].strip()
    return "Uruvela Journeys", value.strip()


def _send_brevo_email(*, subject, body, recipient, recipient_name, sender_name,
                      sender_email, reply_to=None):
    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": recipient, "name": recipient_name}],
        "subject": subject,
        "textContent": body,
    }
    if reply_to:
        payload["replyTo"] = {"email": reply_to}

    request = Request(
        settings.BREVO_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": settings.BREVO_API_KEY,
            "content-type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
        if response.status >= 300:
            raise RuntimeError(f"Brevo API returned HTTP {response.status}")
