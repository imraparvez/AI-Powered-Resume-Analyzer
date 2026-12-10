/**
 * ResumeIQ Frontend Script
 * Handles mobile nav toggle, drag-and-drop PDF validation, AJAX text preview,
 * sample JD/resume loading, circular score animation, and Chart.js bar chart.
 */

document.addEventListener("DOMContentLoaded", () => {
    initMobileNav();
    initUploadPage();
    initResultsDashboard();
});

function initMobileNav() {
    const toggle = document.getElementById("navToggle");
    const links = document.getElementById("navLinks");
    if (!toggle || !links) return;

    toggle.addEventListener("click", () => {
        const isOpen = links.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(isOpen));
    });
}

function initUploadPage() {
    const dropZone = document.getElementById("dropZone");
    const fileInput = document.getElementById("resumeFileInput");
    const uploadError = document.getElementById("uploadError");
    const fileStatusCard = document.getElementById("fileStatusCard");
    const selectedFileName = document.getElementById("selectedFileName");
    const selectedFileMeta = document.getElementById("selectedFileMeta");
    const extractPreviewBox = document.getElementById("extractPreviewBox");
    const previewName = document.getElementById("previewName");
    const previewSkillCount = document.getElementById("previewSkillCount");
    const previewSkillsList = document.getElementById("previewSkillsList");
    const previewSnippet = document.getElementById("previewSnippet");
    const clearFileBtn = document.getElementById("clearFileBtn");
    const draftIdInput = document.getElementById("draftIdInput");
    const sampleResumeInput = document.getElementById("sampleResumeInput");
    const sampleButtons = document.querySelectorAll(".sample-resume-btn");

    const jdTextarea = document.getElementById("jobDescription");
    const jdCharCount = document.getElementById("jdCharCount");
    const loadSampleJdBtn = document.getElementById("loadSampleJdBtn");
    const clearJdBtn = document.getElementById("clearJdBtn");
    const analysisForm = document.getElementById("analysisForm");
    const submitBtnText = document.getElementById("submitBtnText");
    const submitSpinner = document.getElementById("submitSpinner");

    if (!dropZone || !fileInput) return;

    const MAX_BYTES = 5 * 1024 * 1024;

    function showError(msg) {
        uploadError.textContent = msg;
        uploadError.classList.remove("hidden");
    }

    function hideError() {
        uploadError.textContent = "";
        uploadError.classList.add("hidden");
    }

    function clearSelectedResume() {
        fileInput.value = "";
        draftIdInput.value = "";
        sampleResumeInput.value = "";
        fileStatusCard.classList.add("hidden");
        extractPreviewBox.classList.add("hidden");
        previewSkillsList.innerHTML = "";
        sampleButtons.forEach((btn) => btn.classList.remove("active"));
    }

    async function handleFileSelection(file) {
        hideError();
        sampleResumeInput.value = "";
        sampleButtons.forEach((btn) => btn.classList.remove("active"));

        if (!file) return;

        if (!file.name.toLowerCase().endsWith(".pdf")) {
            clearSelectedResume();
            showError("Invalid file format. Please select a PDF (.pdf) file.");
            return;
        }

        if (file.size === 0) {
            clearSelectedResume();
            showError("The selected PDF file is empty.");
            return;
        }

        if (file.size > MAX_BYTES) {
            clearSelectedResume();
            showError("File is larger than 5 MB. Please upload a smaller PDF.");
            return;
        }

        const sizeKB = (file.size / 1024).toFixed(1);
        selectedFileName.textContent = file.name;
        selectedFileMeta.textContent = `${sizeKB} KB • Extracting text...`;
        fileStatusCard.classList.remove("hidden");
        extractPreviewBox.classList.add("hidden");

        // Preview extraction via /extract-resume
        const formData = new FormData();
        formData.append("resume", file);

        try {
            const response = await fetch("/extract-resume", {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (!response.ok || !data.success) {
                clearSelectedResume();
                showError(data.error || "Failed to read the PDF file.");
                return;
            }

            draftIdInput.value = data.draft_id;
            selectedFileMeta.textContent = `${sizeKB} KB • ${data.page_count} page(s) • ${data.word_count} words extracted`;
            previewName.textContent = data.preview.candidate_name;
            previewSkillCount.textContent = data.preview.skills_count;
            previewSnippet.textContent = data.preview.snippet;

            previewSkillsList.innerHTML = "";
            data.preview.top_skills.forEach((skill) => {
                const chip = document.createElement("span");
                chip.className = "chip chip-purple";
                chip.textContent = skill;
                previewSkillsList.appendChild(chip);
            });

            extractPreviewBox.classList.remove("hidden");
        } catch (_err) {
            // Even if AJAX preview fails, form submission can still upload directly
            selectedFileMeta.textContent = `${sizeKB} KB • Ready to analyze on submit`;
        }
    }

    dropZone.addEventListener("click", () => fileInput.click());
    dropZone.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            fileInput.click();
        }
    });

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        const droppedFiles = e.dataTransfer.files;
        if (droppedFiles && droppedFiles.length > 0) {
            try {
                const dt = new DataTransfer();
                dt.items.add(droppedFiles[0]);
                fileInput.files = dt.files;
            } catch (_err) {
                // Fallback handled by draftIdInput
            }
            handleFileSelection(droppedFiles[0]);
        }
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files && fileInput.files.length > 0) {
            handleFileSelection(fileInput.files[0]);
        }
    });

    if (clearFileBtn) {
        clearFileBtn.addEventListener("click", () => {
            hideError();
            clearSelectedResume();
        });
    }

    // Sample resume buttons
    sampleButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            hideError();
            clearSelectedResume();
            btn.classList.add("active");
            sampleResumeInput.value = btn.dataset.sample;
            selectedFileName.textContent = btn.dataset.label;
            selectedFileMeta.textContent = "Built-in sample PDF selected • Ready to analyze";
            fileStatusCard.classList.remove("hidden");
        });
    });

    // Job description counter & sample loader
    function updateCounter() {
        if (!jdTextarea || !jdCharCount) return;
        const text = jdTextarea.value;
        const words = text.trim() ? text.trim().split(/\s+/).length : 0;
        jdCharCount.textContent = `${text.length} characters • ${words} words`;
    }

    if (jdTextarea) {
        jdTextarea.addEventListener("input", updateCounter);
        updateCounter();
    }

    if (loadSampleJdBtn && jdTextarea) {
        loadSampleJdBtn.addEventListener("click", () => {
            const scriptEl = document.getElementById("sampleJdTemplate");
            if (scriptEl) {
                jdTextarea.value = JSON.parse(scriptEl.textContent);
                updateCounter();
            }
        });
    }

    if (clearJdBtn && jdTextarea) {
        clearJdBtn.addEventListener("click", () => {
            jdTextarea.value = "";
            updateCounter();
        });
    }

    if (analysisForm) {
        analysisForm.addEventListener("submit", (e) => {
            const hasFile = fileInput.files && fileInput.files.length > 0;
            const hasDraft = Boolean(draftIdInput.value);
            const hasSample = Boolean(sampleResumeInput.value);

            if (!hasFile && !hasDraft && !hasSample) {
                e.preventDefault();
                showError("Please upload a PDF resume or select a built-in sample resume.");
                return;
            }

            if (jdTextarea.value.trim().length < 30) {
                e.preventDefault();
                showError("Please enter a job description (at least 30 characters).");
                return;
            }

            // Avoid uploading file twice if draft_id was already extracted
            if (hasDraft && hasFile) {
                fileInput.disabled = true;
            }

            if (submitBtnText) submitBtnText.textContent = "Analyzing Resume...";
            if (submitSpinner) submitSpinner.classList.remove("hidden");
        });
    }
}

function initResultsDashboard() {
    // Animate circular score progress ring
    const ring = document.querySelector(".cp-fill");
    if (ring) {
        const score = parseFloat(ring.dataset.score || "0");
        const radius = 58;
        const circumference = 2 * Math.PI * radius;
        const offset = circumference - (Math.min(100, Math.max(0, score)) / 100) * circumference;
        requestAnimationFrame(() => {
            ring.style.strokeDasharray = String(circumference);
            ring.style.strokeDashoffset = String(offset);
        });
    }

    // Initialize Chart.js bar chart if canvas and library exist
    const chartCanvas = document.getElementById("skillsBarChart");
    const payloadEl = document.getElementById("chartDataPayload");

    if (chartCanvas && payloadEl && typeof Chart !== "undefined") {
        const breakdown = JSON.parse(payloadEl.textContent);
        const labels = breakdown.map((item) => item.label);
        const matchedCounts = breakdown.map((item) => item.matched_count);
        const missingCounts = breakdown.map((item) => item.missing_count);

        new Chart(chartCanvas, {
            type: "bar",
            data: {
                labels,
                datasets: [
                    {
                        label: "Matching Skills",
                        data: matchedCounts,
                        backgroundColor: "rgba(22, 163, 74, 0.85)",
                        borderRadius: 6,
                    },
                    {
                        label: "Missing Skills",
                        data: missingCounts,
                        backgroundColor: "rgba(220, 38, 38, 0.82)",
                        borderRadius: 6,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "top",
                    },
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1,
                            precision: 0,
                        },
                    },
                },
            },
        });
    }
}
