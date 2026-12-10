"""
Helper script to generate two realistic sample PDF resumes in sample_data/
for testing and demonstration:
1. sample_resume_strong.pdf (high match for Python Developer Intern)
2. sample_resume_missing_skills.pdf (beginner profile with missing skills)
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _build_pdf(filename: str, lines: list) -> str:
    output_path = os.path.join(BASE_DIR, filename)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle("Name", parent=styles["Heading1"], fontSize=18, spaceAfter=4)
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=3)

    story = []
    for kind, text in lines:
        if kind == "name":
            story.append(Paragraph(text, name_style))
        elif kind == "heading":
            story.append(Paragraph(text, heading_style))
        else:
            story.append(Paragraph(text, body_style))
    story.append(Spacer(1, 6))
    doc.build(story)
    return output_path


def generate_all_samples() -> None:
    strong_resume = [
        ("name", "Aarav Sharma"),
        ("body", "aarav.sharma@example.com | +91 98765 43210 | Bengaluru, India | GitHub: github.com/aaravsharma"),
        ("heading", "Summary"),
        ("body", "Computer Science undergraduate passionate about backend web development with Python, Flask, SQL, and REST APIs. Experienced in building full-stack student projects with clean object-oriented code and unit testing."),
        ("heading", "Education"),
        ("body", "Bachelor of Technology (B.Tech) in Computer Science and Engineering, National Institute of Engineering (2022 - 2026) | CGPA: 8.7/10"),
        ("heading", "Technical Skills"),
        ("body", "Languages: Python, SQL, HTML5, CSS3, JavaScript"),
        ("body", "Frameworks & Libraries: Flask, Pandas, NumPy, Scikit-learn, Bootstrap, Pytest"),
        ("body", "Tools & Databases: PostgreSQL, SQLite, Git, GitHub, VS Code, Postman, Docker"),
        ("body", "Core Concepts: REST APIs, Object-Oriented Programming (OOP), Data Structures, Debugging, Problem-solving, Communication"),
        ("heading", "Projects"),
        ("body", "- Student Task Manager Web App: Built a CRUD web application using Python, Flask, SQLite, HTML, CSS, and JavaScript with REST APIs and user authentication."),
        ("body", "- Weather & News Aggregator API: Developed backend microservices in Flask consuming external JSON APIs with automated pytest unit testing and Git version control."),
        ("heading", "Experience"),
        ("body", "Backend Engineering Intern (Summer Project), TechSpark Labs (May 2025 - Jul 2025): Assisted with debugging Flask endpoints, writing SQL queries in PostgreSQL, and documenting API responses."),
        ("heading", "Certifications"),
        ("body", "- Python for Everybody Specialization (Coursera)"),
        ("body", "- Relational Databases and SQL Basics (freeCodeCamp)"),
    ]

    beginner_resume = [
        ("name", "Maya Verma"),
        ("body", "maya.verma@example.com | +91 91234 56789 | Pune, India"),
        ("heading", "Objective"),
        ("body", "First-year Information Technology student eager to learn software development and gain practical internship experience in web design and programming."),
        ("heading", "Education"),
        ("body", "Bachelor of Science (B.Sc) in Information Technology, Pune City College (2024 - 2027)"),
        ("heading", "Technical Skills"),
        ("body", "Programming: Python, C++"),
        ("body", "Web & Tools: HTML, CSS, Microsoft Excel, VS Code"),
        ("body", "Soft Skills: Teamwork, Time Management"),
        ("heading", "Projects"),
        ("body", "- Personal Portfolio Page: Created a static personal website using HTML and CSS with responsive layout."),
        ("body", "- Console Quiz App: Built a command-line multiple-choice quiz game in Python using lists and loops."),
        ("heading", "Certifications"),
        ("body", "- Introduction to HTML and CSS (Online Workshop)"),
    ]

    p1 = _build_pdf("sample_resume_strong.pdf", strong_resume)
    p2 = _build_pdf("sample_resume_missing_skills.pdf", beginner_resume)
    print(f"Generated: {p1}")
    print(f"Generated: {p2}")


if __name__ == "__main__":
    generate_all_samples()
