"""
Automated test suite for the AI-Powered Resume Analyzer and Job Matching System.
Run with: pytest -v
"""

import io
import os
import sys

import fitz
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import SAMPLE_JOB_DESCRIPTION, app
from modules.pdf_extractor import PDFValidationError, extract_text_from_pdf
from modules.report_generator import generate_pdf_report
from modules.resume_matcher import analyze_resume_against_job
from modules.skill_extractor import extract_resume_info, extract_skills_by_category


SAMPLE_STRONG_PDF = os.path.join(PROJECT_ROOT, "sample_data", "sample_resume_strong.pdf")
SAMPLE_BEGINNER_PDF = os.path.join(PROJECT_ROOT, "sample_data", "sample_resume_missing_skills.pdf")


def test_skill_boundary_precision():
    """Ensure Java != JavaScript and C != CSS in skill detection."""
    text = "Experience with JavaScript, CSS3, HTML5, and Flask."
    skills = extract_skills_by_category(text)
    langs = skills["programming_languages"]
    assert "JavaScript" in langs
    assert "CSS" in langs
    assert "HTML" in langs
    assert "Java" not in langs
    assert "C" not in langs


def test_sample_pdfs_extraction_and_comparison():
    """Strong sample resume should score higher and have fewer missing skills than beginner sample."""
    strong_text = extract_text_from_pdf(SAMPLE_STRONG_PDF)["text"]
    beginner_text = extract_text_from_pdf(SAMPLE_BEGINNER_PDF)["text"]

    strong_result = analyze_resume_against_job(strong_text, SAMPLE_JOB_DESCRIPTION, "strong.pdf")
    beginner_result = analyze_resume_against_job(beginner_text, SAMPLE_JOB_DESCRIPTION, "beginner.pdf")

    assert strong_result["scores"]["overall_score"] > beginner_result["scores"]["overall_score"]
    assert strong_result["scores"]["matching_skills_pct"] >= 80.0
    assert "Python" in strong_result["comparison"]["matching_skills"]
    assert "Flask" in strong_result["comparison"]["matching_skills"]

    assert "Flask" in beginner_result["comparison"]["missing_skills"]
    assert "SQL" in beginner_result["comparison"]["missing_skills"]
    assert len(beginner_result["improvement_suggestions"]) > 0


def test_resume_info_extraction_fields():
    """Verify candidate contact details, education, projects, and certifications extraction."""
    strong_text = extract_text_from_pdf(SAMPLE_STRONG_PDF)["text"]
    info = extract_resume_info(strong_text)

    assert info["candidate_name"] == "Aarav Sharma"
    assert info["email"] == "aarav.sharma@example.com"
    assert len(info["education"]) >= 1
    assert len(info["projects"]) >= 1
    assert len(info["certifications"]) >= 1


def test_pdf_report_generation():
    """Verify ReportLab generates a valid, non-empty PDF containing report sections."""
    strong_text = extract_text_from_pdf(SAMPLE_STRONG_PDF)["text"]
    analysis = analyze_resume_against_job(strong_text, SAMPLE_JOB_DESCRIPTION, "strong.pdf")
    pdf_bytes = generate_pdf_report(analysis)

    assert pdf_bytes.startswith(b"%PDF-")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    extracted_report_text = "\n".join(page.get_text("text") for page in doc)
    doc.close()

    assert "Candidate Information" in extracted_report_text
    assert "Overall Compatibility Score" in extracted_report_text
    assert "Aarav Sharma" in extracted_report_text


def test_flask_end_to_end_routes():
    """Test landing page, upload page, AJAX extraction, job submission, dashboard, and PDF download."""
    app.config["TESTING"] = True
    client = app.test_client()

    # 1. Home page
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"ResumeIQ" in resp.data

    # 2. Upload page
    resp = client.get("/upload")
    assert resp.status_code == 200

    # 3. Reject invalid non-PDF file on /extract-resume
    bad_resp = client.post(
        "/extract-resume",
        data={"resume": (io.BytesIO(b"not a pdf"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert bad_resp.status_code == 400
    assert bad_resp.get_json()["success"] is False

    # 4. Reject fake PDF without %PDF- magic header
    fake_pdf_resp = client.post(
        "/extract-resume",
        data={"resume": (io.BytesIO(b"plain text disguised as pdf"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert fake_pdf_resp.status_code == 400

    # 5. Valid PDF extraction via /extract-resume
    with open(SAMPLE_STRONG_PDF, "rb") as f:
        extract_resp = client.post(
            "/extract-resume",
            data={"resume": (f, "sample_resume_strong.pdf")},
            content_type="multipart/form-data",
        )
    assert extract_resp.status_code == 200
    extract_json = extract_resp.get_json()
    assert extract_json["success"] is True
    draft_id = extract_json["draft_id"]

    # 6. Submit job using draft_id and follow redirect to /results/<id>
    submit_resp = client.post(
        "/submit-job",
        data={"draft_id": draft_id, "job_description": SAMPLE_JOB_DESCRIPTION},
        follow_redirects=True,
    )
    assert submit_resp.status_code == 200
    assert b"Resume Compatibility Dashboard" in submit_resp.data
    assert b"Aarav Sharma" in submit_resp.data

    # 7. Download PDF report using active session
    dl_resp = client.get("/download-report")
    assert dl_resp.status_code == 200
    assert dl_resp.mimetype == "application/pdf"
    assert dl_resp.data.startswith(b"%PDF-")

    # 8. Confirm uploads directory has no leftover temporary files
    leftover_files = [
        fn for fn in os.listdir(app.config["UPLOAD_FOLDER"])
        if fn != ".gitkeep"
    ]
    assert leftover_files == []
