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
