from pathlib import Path

from agents import InterviewCoordinatorAgent, ResumeScreenerAgent
from tools import log_decision_tool, read_pdf_resume, send_email_tool

JOB_DESCRIPTION = """
Role: Backend Python Engineer
Required Skills: Python, REST APIs (FastAPI or Django), SQL/PostgreSQL, Docker, Git
Experience: 2+ years building production web services
"""


def pick_resume_pdf(folder: str = "resumes") -> Path | None:
    """Find PDF files in the resumes/ folder and let the user pick one."""
    pdfs = sorted(Path(folder).glob("*.pdf"))
    if not pdfs:
        print(f"No .pdf files found in '{folder}/'. Drop a resume PDF there and run again.")
        return None
    if len(pdfs) == 1:
        return pdfs[0]

    print("\nSelect a resume to screen:")
    for idx, pdf in enumerate(pdfs, start=1):
        print(f"  [{idx}] {pdf.name}")
    while True:
        choice = input("Resume number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(pdfs):
            return pdfs[int(choice) - 1]
        print(f"Enter a number between 1 and {len(pdfs)}.")


def show_review_card(resume_data: dict, screening: dict, decision: str, draft: dict) -> None:
    print("\n" + "=" * 64)
    print("AI 1 (SCREENER) RESULT")
    print("=" * 64)
    print(f"File:           {Path(resume_data['source']).name} ({resume_data['page_count']} page)")
    print(f"Candidate:      {screening['candidate_name']} <{screening['candidate_email']}>")
    print(f"Score:          {screening['match_score']}/100")
    print(f"Decision:       {decision} (AI suggested: {screening['recommendation']})")
    print(f"Matched Skills: {', '.join(screening['matching_skills']) or 'None'}")
    print(f"Missing Skills: {', '.join(screening['missing_skills']) or 'None'}")
    print(f"Summary:        {screening['summary']}")
    print("Suggested Interview Questions:")
    for idx, q in enumerate(screening.get("interview_questions", []), start=1):
        print(f"  {idx}. {q}")

    print("\n" + "=" * 64)
    print("AI 2 (COORDINATOR) EMAIL DRAFT")
    print("=" * 64)
    print(f"To:      {screening['candidate_email']}")
    print(f"Subject: {draft['subject']}\n")
    print(draft["body"])
    print("=" * 64)


def main() -> None:
    # Step 1: Read PDF resume
    pdf_path = pick_resume_pdf("resumes")
    if not pdf_path:
        return

    resume_data = read_pdf_resume(str(pdf_path))
    print(f"[PDF TOOL] Read {pdf_path.name} using {resume_data['parser']}.")

    # Step 2: AI 1 screens the resume (NVIDIA)
    screener = ResumeScreenerAgent()
    screening = screener.evaluate(JOB_DESCRIPTION, resume_data)
    decision = screening["recommendation"]

    # Step 3: AI 2 drafts the email (Gemini)
    coordinator = InterviewCoordinatorAgent()
    draft = coordinator.draft_email(screening, decision)

    # Step 4: Human-in-the-Loop approval gate
    while True:
        show_review_card(resume_data, screening, decision, draft)
        action = input(
            "\nYour Decision — [A]pprove & send email | [R]evise with AI 2 | "
            "[S]witch Invite/Reject | [X] Cancel: "
        ).strip().lower()

        if action == "a":
            email_result = send_email_tool(
                screening["candidate_email"], draft["subject"], draft["body"]
            )
            log_path = log_decision_tool(
                {
                    "resume": pdf_path.name,
                    "candidate": screening["candidate_name"],
                    "email": screening["candidate_email"],
                    "score": screening["match_score"],
                    "decision": decision,
                    "email_status": email_result["status"],
                }
            )
            print(f"[AUDIT LOG] Saved decision to {log_path}")
            break

        if action == "r":
            feedback = input("Tell AI 2 what to change: ").strip()
            draft = coordinator.draft_email(screening, decision, feedback=feedback)
        elif action == "s":
            decision = "REJECT" if decision == "INVITE" else "INVITE"
            draft = coordinator.draft_email(screening, decision)
        elif action == "x":
            print("Cancelled. No email was sent.")
            break
        else:
            print("Please enter A, R, S, or X.")


if __name__ == "__main__":
    main()