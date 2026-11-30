# Multi-AI Resume Screening & Candidate Outreach Workflow

A Python multi-AI workflow that screens PDF resumes against a job description, drafts personalized interview invitations or rejection emails, and pauses for **Human-in-the-Loop (HITL)** approval before sending emails via Gmail SMTP.

## Architecture

1. **PDF Reader Tool (`tools.py`)** — Extracts text and contact details from a candidate's PDF resume using `pdfplumber` (with `pypdf` fallback).
2. **AI 1 — Resume Screener (`agents.py`, NVIDIA NIM)** — Evaluates the resume against the job description and returns a structured JSON scorecard (`match_score`, `recommendation`, matched/missing skills, and suggested interview questions).
3. **AI 2 — Interview Coordinator (`agents.py`, Google Gemini)** — Drafts a tailored interview invitation or polite rejection email based on AI 1's evaluation.
4. **Human-in-the-Loop Gate (`main.py`)** — Displays the evaluation and email draft so a reviewer can:
   - `[A]` Approve and send the email
   - `[R]` Give feedback for AI 2 to revise the draft
   - `[S]` Switch between `INVITE` and `REJECT`
   - `[X]` Cancel without sending
5. **Email & Audit Tools (`tools.py`)** — Sends the approved email via Gmail SMTP (`smtplib`) and logs the decision to `hiring_decisions.jsonl`.

## Project Structure

```text
resume-workflow/
├── resumes/            # Place candidate .pdf resumes here (gitignored)
├── main.py             # Workflow runner and Human-in-the-Loop approval loop
├── agents.py           # AI 1 (NVIDIA Screener) & AI 2 (Gemini Coordinator)
├── tools.py            # PDF parser, Gmail SMTP sender, and JSONL audit logger
├── requirements.txt    # Python dependencies
└── .env.example        # Environment variable template
```

## How to Run

### Prerequisites

- **Python 3.10+**
- A free [NVIDIA NIM API key](https://build.nvidia.com/settings/api-keys) for AI 1 (Resume Screener)
- A free [Google AI Studio (Gemini) API key](https://aistudio.google.com/api-keys) for AI 2 (Interview Coordinator)
- _(Optional for live emails)_ A Gmail account with 2-Step Verification enabled and a 16-character [Google App Password](https://myaccount.google.com/apppasswords)

### 1. Clone the repository and install dependencies

```bash
git clone [https://github.com/YOUR_USERNAME/resume-workflow.git](https://github.com/YOUR_USERNAME/resume-workflow.git)
cd resume-workflow
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install the required packages:

```bash
pip install -r requirements.txt
```

### 2. Configure your `.env` file

Copy `.env.example` to `.env`:

- **Windows (PowerShell):** `Copy-Item .env.example .env`
- **macOS / Linux:** `cp .env.example .env`

Open `.env` and fill in your credentials:

```ini
SCREENER_PROVIDER=nvidia
COORDINATOR_PROVIDER=gemini

NVIDIA_API_KEY=nvapi-your_nvidia_key_here
NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b

GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-3.1-flash-lite

# Keep "true" to preview emails in the terminal; set to "false" to send real emails
DRY_RUN_EMAIL=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_16_char_app_password
SENDER_NAME=Hiring Team
```

> **Tip:** To test the workflow with no API keys at all, set `SCREENER_PROVIDER=mock`, `COORDINATOR_PROVIDER=mock`, and `DRY_RUN_EMAIL=true`.

### 3. Add a candidate resume PDF

Create a `resumes` folder in the project root (if it does not exist yet) and place one or more `.pdf` resumes inside it:

```bash
mkdir resumes
```

_(Optional)_ Edit `JOB_DESCRIPTION` at the top of `main.py` to match the role you are hiring for.

### 4. Run the workflow

```bash
python main.py
```

1. If multiple PDFs are in `resumes/`, select the resume number when prompted.
2. **AI 1 (NVIDIA)** evaluates the resume and prints the match score, matched/missing skills, and suggested interview questions.
3. **AI 2 (Gemini)** drafts an interview invitation or polite rejection email.
4. At the **Human-in-the-Loop** prompt, choose:
   - **`A`** — Approve and send the email (or preview it if `DRY_RUN_EMAIL=true`), then save the record to `hiring_decisions.jsonl`.
   - **`R`** — Enter revision instructions for Gemini to rewrite the draft.
   - **`S`** — Switch the decision between `INVITE` and `REJECT` and regenerate the draft.
   - **`X`** — Cancel without sending any email.
