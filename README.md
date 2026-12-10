# ResumeIQ — AI-Powered Resume Analyzer and Job Matching System

A beginner-friendly, portfolio-ready full-stack web application built with **Python**, **Flask**, **PyMuPDF**, **NLTK**, **Pandas**, **Scikit-learn**, and **ReportLab**.

Users can upload a PDF resume (via drag-and-drop or file picker), paste a target job description, and receive an interactive compatibility dashboard—including matching skills, missing skills, keyword coverage, TF-IDF similarity, beginner-friendly learning suggestions, and a downloadable 9-section PDF analysis report.

---

## Features

- **Drag-and-Drop PDF Upload:** Client-side and server-side validation (`.pdf` extension, `%PDF-` magic header, 5 MB size cap) with instant text preview.
- **Structured Information Extraction:** Automatically detects candidate name, email, phone number, summary, education, projects, work experience, certifications, and categorized technical skills.
- **Exact Boundary Skill Matching:** Distinguishes similar names accurately (for example, `Java` does not match `JavaScript`, and `C` does not match `CSS`).
- **NLP & TF-IDF Analysis:** Uses lowercasing, tokenization, stopword removal, Pandas keyword ranking, and Scikit-learn TF-IDF cosine similarity.
- **Transparent Match Score:** Clearly explains how the overall compatibility score is calculated:
  - **55%** Required Skills Match
  - **25%** Keyword Coverage
  - **20%** TF-IDF Text Similarity
  - *(Educational self-assessment metric only — not an official ATS score and does not guarantee interview selection.)*
- **Skills You Should Improve:** Separates missing technical skills, tools/technologies, and concepts, paired with beginner-friendly study tips.
- **Interactive Dashboard & PDF Report:** SVG circular score indicator, Chart.js category bar chart, green/red skill cards, and one-click 9-section PDF report download.
- **Privacy-First Temporary Processing:** Uploaded PDFs are deleted from disk immediately after text extraction.

---

## Folder Structure

```text
AI-Powered Resume Analyzer/
├── app.py                      # Main Flask application & routes
├── requirements.txt            # Python package dependencies
├── README.md                   # Project documentation
├── .gitignore                  # Excludes venv, cache, and temp uploads
├── modules/
│   ├── __init__.py
│   ├── pdf_extractor.py        # PDF validation & PyMuPDF text extraction
│   ├── skill_extractor.py      # Contact, section & exact skill extraction
│   ├── resume_matcher.py       # NLP preprocessing, TF-IDF & scoring logic
│   └── report_generator.py     # ReportLab 9-section PDF report builder
├── templates/
│   ├── base.html               # Shared navbar, alerts & footer layout
│   ├── index.html              # Home / SaaS landing page
│   ├── upload.html             # Drag-and-drop resume + job description form
│   └── results.html            # Compatibility dashboard & Chart.js charts
├── static/
│   ├── css/style.css           # Dark blue, purple & white SaaS theme
│   ├── js/script.js            # Drag-and-drop preview, validation & charts
│   └── images/
├── sample_data/
│   ├── generate_samples.py     # Generates two sample PDF resumes
│   ├── sample_job_description.txt
│   ├── sample_resume_strong.pdf
│   └── sample_resume_missing_skills.pdf
├── tests/
│   └── test_analyzer.py        # Automated pytest suite
└── uploads/                    # Temporary storage (auto-cleaned immediately)
```

---

## Step-by-Step Setup & Installation

### 1. Prerequisites
- **Python 3.9+** installed ([python.org](https://www.python.org/downloads/))
- **VS Code** (recommended editor)
- **Git** (for version control & GitHub)

### 2. Create & Activate a Virtual Environment

Open the project folder in VS Code, then open the integrated terminal (`Ctrl + ~`) and run:

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

*(If PowerShell blocks script activation, run: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` first, or use `.\venv\Scripts\python.exe` directly.)*

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Generate Sample Test Resumes (Optional if already present)

```bash
python sample_data/generate_samples.py
```

### 5. Run the Flask Application

```bash
python app.py
```

Open your browser and visit:
`http://127.0.0.1:5000`

---

## Running Automated Tests

Verify PDF validation, NLP skill boundary accuracy, scoring, report generation, and Flask routes:

```bash
pytest -v
```

---

## How the NLP Analysis Works

1. **PDF Extraction (`modules/pdf_extractor.py`):** Validates the uploaded file (`%PDF-` signature, `.pdf` extension, <= 5 MB) and extracts clean text page-by-page with PyMuPDF (`fitz`). The temporary PDF file is deleted immediately in a `finally:` block.
2. **Structured Parsing (`modules/skill_extractor.py`):** Uses regex patterns for email/phone, header heuristics for candidate name and resume sections (`Education`, `Projects`, `Experience`, `Certifications`), and a categorized technical skills catalog with strict token-boundary matching.
3. **Text Preprocessing & Keyword Extraction (`modules/resume_matcher.py`):** Converts text to lowercase, tokenizes technical words (`c++`, `node.js`, `scikit-learn`), removes stopwords and generic job-posting filler words, and ranks top job keywords with Pandas.
4. **TF-IDF Similarity:** Uses `TfidfVectorizer(ngram_range=(1, 2))` and `cosine_similarity` from Scikit-learn to measure overall content alignment.
5. **Transparent Scoring:** Computes `0.55 * Skills Match % + 0.25 * Keyword Match % + 0.20 * TF-IDF Similarity %`.

---

## Sample Testing Walkthrough

1. Go to `http://127.0.0.1:5000/upload`.
2. Click **Load Sample Job Description** (loads the *Python Developer Intern* role).
3. Test **Sample 1 (`sample_resume_strong.pdf`)**:
   - Expected result: **Strong Match** (~75%+), matching `Python`, `Flask`, `SQL`, `HTML`, `CSS`, `JavaScript`, `REST APIs`, `Git`, `Object-Oriented Programming`, `Problem-solving`.
4. Test **Sample 2 (`sample_resume_missing_skills.pdf`)**:
   - Expected result: **Needs Improvement**, highlighting missing skills (`Flask`, `SQL`, `JavaScript`, `REST APIs`, `Git`, etc.) along with beginner-friendly learning recommendations.
5. Click **Download PDF Report** to export the 9-section PDF report.

---

## Uploading Your Project to GitHub

1. Initialize Git in your project folder:
   ```bash
   git init
   ```
2. Verify `.gitignore` is present so `venv/` and temporary uploads are ignored, then stage and commit:
   ```bash
   git add .
   git commit -m "Initial commit: AI-Powered Resume Analyzer with Flask and NLP"
   ```
3. Create a new empty repository on [GitHub](https://github.com/new) (do **not** initialize with a README since you already have one).
4. Link and push your local repository:
   ```bash
   git branch -M main
   git remote add origin https://github.com/<your-username>/ai-resume-analyzer.git
   git push -u origin main
   ```
