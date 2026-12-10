"""
AI-Powered Resume Analyzer and Job Matching System
--------------------------------------------------
Main Flask application handling routing, secure temporary PDF upload processing,
job description submission, NLP analysis orchestration, results dashboard, and
PDF report download.
"""

import io
import os
import secrets
import time
import uuid
from typing import Dict

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from modules.pdf_extractor import (
    MAX_FILE_SIZE_BYTES,
    MAX_FILE_SIZE_MB,
    PDFExtractionError,
    PDFValidationError,
    extract_text_from_pdf,
    validate_pdf_stream,
)
from modules.report_generator import generate_pdf_report
from modules.resume_matcher import analyze_resume_against_job
from modules.skill_extractor import extract_resume_info


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
SAMPLE_DATA_FOLDER = os.path.join(BASE_DIR, "sample_data")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SAMPLE_DATA_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", secrets.token_hex(32))
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Short-lived in-memory stores (TTL = 30 minutes) so personal resume data
# is never stored permanently on disk or inside browser cookies.
STORE_TTL_SECONDS = 1800
DRAFT_RESUMES: Dict[str, dict] = {}
ANALYSIS_RESULTS: Dict[str, dict] = {}

SAMPLE_JOB_DESCRIPTION = """Python Developer Intern

About the Role:
We are looking for a motivated Python Developer Intern to join our backend and web engineering team. You will help build reliable web applications, create RESTful APIs, and work with relational databases while collaborating with senior engineers.

Required Skills & Technologies:
- Strong foundation in Python programming and Object-Oriented Programming (OOP)
- Experience building web applications using Flask
- Proficiency in SQL and relational databases (SQLite or PostgreSQL)
- Familiarity with HTML, CSS, and JavaScript for frontend integration
- Understanding of REST APIs and JSON data exchange
- Experience with Git and GitHub for version control
- Strong problem-solving, debugging, and communication skills

Preferred Qualifications:
- Currently pursuing a Bachelor's degree in Computer Science, Information Technology, or a related field
- Exposure to Pandas, unit testing (pytest), or Docker is a plus
- Academic or personal projects demonstrating backend and web development skills"""


def _cleanup_expired_entries(store: Dict[str, dict]) -> None:
    """Remove expired entries from an in-memory store to protect user privacy."""
    now = time.time()
    expired_keys = [
        key for key, value in store.items()
        if now - value.get("created_at", now) > STORE_TTL_SECONDS
    ]
    for key in expired_keys:
        store.pop(key, None)


def _process_uploaded_pdf(file_storage) -> dict:
    """
    Validate, temporarily save, extract text from, and immediately delete
    the uploaded PDF file.
    """
    validate_pdf_stream(file_storage, MAX_FILE_SIZE_BYTES)
    safe_name = secure_filename(file_storage.filename) or "resume.pdf"
    temp_name = f"{uuid.uuid4().hex}_{safe_name}"
    temp_path = os.path.join(app.config["UPLOAD_FOLDER"], temp_name)

    try:
        file_storage.save(temp_path)
        extracted = extract_text_from_pdf(temp_path)
        return {
            "filename": safe_name,
            "text": extracted["text"],
            "page_count": extracted["page_count"],
            "word_count": extracted["word_count"],
        }
    finally:
        # Never store uploaded resumes permanently on disk
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_error):
    """Handle uploads exceeding Flask's MAX_CONTENT_LENGTH cleanly."""
    msg = f"Uploaded file exceeds the {MAX_FILE_SIZE_MB} MB size limit."
    if request.path == "/extract-resume":
        return jsonify({"success": False, "error": msg}), 413
    flash(msg, "error")
    return redirect(url_for("upload_page"))


@app.route("/", methods=["GET"])
def index():
    """Home / Landing Page."""
    return render_template("index.html")


@app.route("/upload", methods=["GET"])
@app.route("/analyze", methods=["GET"])
def upload_page():
    """Resume Upload and Job Description Input Page."""
    _cleanup_expired_entries(DRAFT_RESUMES)
    _cleanup_expired_entries(ANALYSIS_RESULTS)
    return render_template(
        "upload.html",
        sample_jd=SAMPLE_JOB_DESCRIPTION,
        max_size_mb=MAX_FILE_SIZE_MB,
    )


@app.route("/extract-resume", methods=["POST"])
def extract_resume_route():
    """
    AJAX endpoint that validates a PDF resume, extracts its text and structured
    preview info, deletes the temporary file, and returns a short-lived draft_id.
    """
    _cleanup_expired_entries(DRAFT_RESUMES)
    file_storage = request.files.get("resume")

    try:
        extracted = _process_uploaded_pdf(file_storage)
        resume_info = extract_resume_info(extracted["text"])
        draft_id = uuid.uuid4().hex
        DRAFT_RESUMES[draft_id] = {
            "created_at": time.time(),
            "filename": extracted["filename"],
            "text": extracted["text"],
        }
        return jsonify({
            "success": True,
            "draft_id": draft_id,
            "filename": extracted["filename"],
            "page_count": extracted["page_count"],
            "word_count": extracted["word_count"],
            "preview": {
                "candidate_name": resume_info["candidate_name"],
                "email": resume_info["email"],
                "skills_count": len(resume_info["all_skills"]),
                "top_skills": resume_info["all_skills"][:8],
                "snippet": extracted["text"][:450] + ("..." if len(extracted["text"]) > 450 else ""),
            },
        })
    except (PDFValidationError, PDFExtractionError) as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        return jsonify({
            "success": False,
            "error": "An unexpected error occurred while reading the PDF.",
        }), 500


@app.route("/submit-job", methods=["POST"])
def submit_job():
    """
    Validate both the resume source (uploaded PDF, extracted draft_id, or sample PDF)
    and the job description, run NLP matching, and redirect to the results dashboard.
    """
    _cleanup_expired_entries(DRAFT_RESUMES)
    _cleanup_expired_entries(ANALYSIS_RESULTS)

    jd_text = (request.form.get("job_description") or "").strip()
    if len(jd_text) < 30:
        flash(
            "Please enter a complete job description (at least 30 characters) "
            "or click 'Load Sample Job Description'.",
            "error",
        )
        return redirect(url_for("upload_page"))

    if len(jd_text) > 25000:
        flash("Job description is too long. Please keep it under 25,000 characters.", "error")
        return redirect(url_for("upload_page"))

    resume_file = request.files.get("resume")
    draft_id = (request.form.get("draft_id") or "").strip()
    sample_resume_key = (request.form.get("sample_resume") or "").strip()

    resume_text = ""
    filename = ""

    try:
        if resume_file and resume_file.filename:
            extracted = _process_uploaded_pdf(resume_file)
            resume_text = extracted["text"]
            filename = extracted["filename"]
        elif draft_id and draft_id in DRAFT_RESUMES:
            draft = DRAFT_RESUMES.pop(draft_id)
            resume_text = draft["text"]
            filename = draft["filename"]
        elif sample_resume_key in {"strong", "beginner"}:
            sample_filename = (
                "sample_resume_strong.pdf"
                if sample_resume_key == "strong"
                else "sample_resume_missing_skills.pdf"
            )
            sample_path = os.path.join(SAMPLE_DATA_FOLDER, sample_filename)
            if not os.path.exists(sample_path):
                flash("Sample resume PDF was not found. Please upload a PDF file.", "error")
                return redirect(url_for("upload_page"))
            extracted = extract_text_from_pdf(sample_path)
            resume_text = extracted["text"]
            filename = sample_filename
        else:
            flash("Please upload a PDF resume (or choose a sample resume) before analyzing.", "error")
            return redirect(url_for("upload_page"))

        analysis = analyze_resume_against_job(resume_text, jd_text, filename=filename)
        analysis_id = uuid.uuid4().hex
        analysis["analysis_id"] = analysis_id
        analysis["created_at"] = time.time()

        ANALYSIS_RESULTS[analysis_id] = analysis
        session["last_analysis_id"] = analysis_id
        return redirect(url_for("results_page", analysis_id=analysis_id))

    except (PDFValidationError, PDFExtractionError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("upload_page"))
    except Exception:
        flash("An unexpected error occurred during analysis. Please try again.", "error")
        return redirect(url_for("upload_page"))


@app.route("/results", methods=["GET"])
@app.route("/results/<analysis_id>", methods=["GET"])
def results_page(analysis_id: str = None):
    """Render the Analysis Dashboard for a completed resume analysis."""
    _cleanup_expired_entries(ANALYSIS_RESULTS)
    target_id = analysis_id or session.get("last_analysis_id")

    if not target_id or target_id not in ANALYSIS_RESULTS:
        flash("No active analysis found or your session expired. Please run a new analysis.", "info")
        return redirect(url_for("upload_page"))

    analysis = ANALYSIS_RESULTS[target_id]
    return render_template("results.html", analysis=analysis, analysis_id=target_id)


@app.route("/download-report", methods=["GET"])
@app.route("/download-report/<analysis_id>", methods=["GET"])
def download_report(analysis_id: str = None):
    """Generate and stream the detailed 9-section PDF analysis report."""
    _cleanup_expired_entries(ANALYSIS_RESULTS)
    target_id = analysis_id or session.get("last_analysis_id")

    if not target_id or target_id not in ANALYSIS_RESULTS:
        flash("Report not found or expired. Please analyze a resume first.", "error")
        return redirect(url_for("upload_page"))

    analysis = ANALYSIS_RESULTS[target_id]
    pdf_bytes = generate_pdf_report(analysis)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"resume_analysis_report_{target_id[:8]}.pdf",
    )


@app.route("/api/sample-jd", methods=["GET"])
def api_sample_jd():
    """Return the built-in Python Developer Intern sample job description."""
    return jsonify({"job_description": SAMPLE_JOB_DESCRIPTION})


@app.route("/sample-resume/<sample_key>", methods=["GET"])
def download_sample_resume(sample_key: str):
    """Allow users to download sample PDF resumes for testing drag-and-drop."""
    mapping = {
        "strong": "sample_resume_strong.pdf",
        "beginner": "sample_resume_missing_skills.pdf",
    }
    filename = mapping.get(sample_key)
    if not filename or not os.path.exists(os.path.join(SAMPLE_DATA_FOLDER, filename)):
        flash("Requested sample resume is not available.", "error")
        return redirect(url_for("upload_page"))
    return send_from_directory(SAMPLE_DATA_FOLDER, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
