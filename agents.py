import json
import os
import re
from typing import Any

from dotenv import load_dotenv

load_dotenv()

SCREENER_PROVIDER = os.getenv("SCREENER_PROVIDER", "nvidia").lower()
COORDINATOR_PROVIDER = os.getenv("COORDINATOR_PROVIDER", "gemini").lower()

NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
SENDER_NAME = os.getenv("SENDER_NAME", "Hiring Team")


def _parse_json_response(raw_text: str) -> dict[str, Any]:
    """Strip <think> blocks or markdown fences and parse the JSON object."""
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"Model did not return valid JSON:\n{raw_text}")


def _call_llm(provider: str, system_prompt: str, user_prompt: str) -> dict[str, Any]:
    """Route a prompt to NVIDIA NIM or Gemini and return parsed JSON."""
    if provider == "nvidia":
        from openai import OpenAI

        client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=os.environ["NVIDIA_API_KEY"],
        )
        response = client.chat.completions.create(
            model=NVIDIA_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt + " Return raw valid JSON only, with no extra text.",
                },
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        return _parse_json_response(response.choices[0].message.content or "")

    if provider == "gemini":
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
            ),
        )
        return _parse_json_response(response.text or "")

    raise RuntimeError(f"Unsupported provider: {provider}")


class ResumeScreenerAgent:
    """AI 1: Evaluates the PDF resume against the job description (NVIDIA)."""

    SYSTEM_PROMPT = (
        "You are an objective technical recruiter. Evaluate the candidate resume "
        "against the job description and return valid JSON with keys: "
        "candidate_name (str), candidate_email (str), match_score (int 0-100), "
        "recommendation ('INVITE' or 'REJECT'), matching_skills (list[str]), "
        "missing_skills (list[str]), summary (str), interview_questions (list[str])."
    )

    def evaluate(self, job_description: str, resume_data: dict[str, Any]) -> dict[str, Any]:
        text = resume_data["text"]
        print(f"[AI 1 - SCREENER] Running on {SCREENER_PROVIDER.upper()}...")

        if SCREENER_PROVIDER == "mock":
            return self._mock_evaluate(text, resume_data.get("detected_email", ""))

        prompt = f"JOB DESCRIPTION:\n{job_description}\n\nCANDIDATE RESUME:\n{text}"
        result = _call_llm(SCREENER_PROVIDER, self.SYSTEM_PROMPT, prompt)
        if not result.get("candidate_email") and resume_data.get("detected_email"):
            result["candidate_email"] = resume_data["detected_email"]
        return result

    @staticmethod
    def _mock_evaluate(text: str, detected_email: str) -> dict[str, Any]:
        lower = text.lower()
        required = ["python", "fastapi", "django", "sql", "docker", "git"]
        matched = [s for s in required if s in lower]
        missing = [s for s in required if s not in lower]
        score = min(98, 45 + len(matched) * 9)
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "Candidate")

        return {
            "candidate_name": first_line,
            "candidate_email": detected_email or "candidate@example.com",
            "match_score": score,
            "recommendation": "INVITE" if score >= 70 else "REJECT",
            "matching_skills": matched,
            "missing_skills": missing,
            "summary": (
                f"Strong match ({score}/100) across core Python backend skills."
                if score >= 70
                else f"Partial match ({score}/100); missing key required skills."
            ),
            "interview_questions": [
                "Tell us about the most challenging backend API you built recently.",
                "How do you handle database performance and error handling in Python?",
                "Walk us through a project you shipped to production.",
            ],
        }


class InterviewCoordinatorAgent:
    """AI 2: Drafts and revises the candidate email (Gemini)."""

    SYSTEM_PROMPT = (
        "You are an HR interview coordinator. Draft a warm, concise, professional "
        "email. If the decision is INVITE, invite the candidate to a 45-minute "
        "technical interview and ask them to reply with 2-3 times they are available "
        "this week. If REJECT, politely decline. Return valid JSON with keys: "
        "subject (str), body (str)."
    )

    def draft_email(
        self,
        screening: dict[str, Any],
        decision: str,
        feedback: str | None = None,
    ) -> dict[str, str]:
        print(f"[AI 2 - COORDINATOR] Running on {COORDINATOR_PROVIDER.upper()}...")

        if COORDINATOR_PROVIDER == "mock":
            return self._mock_draft(screening, decision, feedback)

        prompt = (
            f"Candidate: {screening['candidate_name']} ({screening['candidate_email']})\n"
            f"Decision: {decision}\n"
            f"Summary: {screening['summary']}\n"
            f"Sender Name: {SENDER_NAME}\n"
            f"Human Feedback to incorporate: {feedback or 'None'}\n"
            "Write the email now."
        )
        return _call_llm(COORDINATOR_PROVIDER, self.SYSTEM_PROMPT, prompt)

    @staticmethod
    def _mock_draft(
        screening: dict[str, Any],
        decision: str,
        feedback: str | None,
    ) -> dict[str, str]:
        first_name = screening["candidate_name"].split()[0]
        note = f"\n[Reviewer note incorporated: {feedback}]\n" if feedback else ""

        if decision == "INVITE":
            return {
                "subject": "Interview Invitation — Backend Python Engineer",
                "body": (
                    f"Hi {first_name},\n\n"
                    "Thank you for applying for the Backend Python Engineer role. "
                    "We would love to invite you to a 45-minute technical interview.\n\n"
                    "Could you reply with 2-3 times that work best for you this week?\n"
                    f"{note}\n"
                    f"Best regards,\n{SENDER_NAME}"
                ),
            }

        return {
            "subject": "Update on Your Application — Backend Python Engineer",
            "body": (
                f"Hi {first_name},\n\n"
                "Thank you for applying for the Backend Python Engineer role. "
                "After careful review, we won't be moving forward at this time.\n"
                f"{note}\n"
                "We appreciate your interest and wish you all the best.\n\n"
                f"Best regards,\n{SENDER_NAME}"
            ),
        }