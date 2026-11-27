import json
import os
import re
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DRY_RUN_EMAIL = os.getenv("DRY_RUN_EMAIL", "true").lower() != "false"
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SENDER_NAME = os.getenv("SENDER_NAME", "Hiring Team")

EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(r"(?:\+?\d[\d\s\-()]{8,}\d)")


def read_pdf_resume(pdf_path: str) -> dict[str, Any]:
    """Tool 1: Extract clean text and contact info from a PDF resume."""
    path = Path(pdf_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Resume not found: {path}")

    parser = "pdfplumber"
    try:
        import pdfplumber

        with pdfplumber.open(str(path)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
    except ImportError:
        from pypdf import PdfReader

        parser = "pypdf"
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]

    raw_text = "\n\n".join(pages)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

    if not text:
        raise ValueError(
            f"No selectable text found in '{path.name}'. "
            "If this is a scanned image PDF, it needs OCR first."
        )

    email_match = EMAIL_REGEX.search(text)
    phone_match = PHONE_REGEX.search(text)
    return {
        "source": str(path),
        "parser": parser,
        "page_count": len(pages),
        "text": text,
        "detected_email": email_match.group(0) if email_match else "",
        "detected_phone": phone_match.group(0) if phone_match else "",
    }


def send_email_tool(to_email: str, subject: str, body: str) -> dict[str, Any]:
    """Tool 2: Send an email via Gmail SMTP (or preview in DRY_RUN_EMAIL mode)."""
    if DRY_RUN_EMAIL:
        print(f"\n[EMAIL TOOL - DRY RUN] To: {to_email} | Subject: {subject}")
        return {"status": "dry_run_sent", "to": to_email}

    if not SMTP_USER or not SMTP_PASS:
        raise ValueError("Set SMTP_USER and SMTP_PASS in .env when DRY_RUN_EMAIL=false.")

    msg = EmailMessage()
    msg["From"] = f"{SENDER_NAME} <{SMTP_USER}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)

    print(f"\n[EMAIL TOOL] Email sent successfully to {to_email}.")
    return {"status": "sent", "to": to_email}


def log_decision_tool(record: dict[str, Any], log_path: str = "hiring_decisions.jsonl") -> str:
    """Tool 3: Save every human-approved decision to a local JSONL audit log."""
    entry = {"timestamp": datetime.now().isoformat(timespec="seconds"), **record}
    path = Path(log_path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return str(path.resolve())