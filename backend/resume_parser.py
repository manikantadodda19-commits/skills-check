"""
Resume Parser — Validates uploaded files (extension, MIME, magic bytes, size),
extracts text from PDF/DOCX, identifies sections, detects skills with context,
and estimates experience level.
"""

import os
import re
import zipfile
from collections import Counter, defaultdict

from werkzeug.utils import secure_filename

from skills_db import JOB_ROLES, SKILL_ALIASES, get_all_known_skills

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_JD_EXTENSIONS = {".txt", ".pdf", ".docx"}

ALLOWED_PDF_MIMES = {"application/pdf", "application/x-pdf", "application/octet-stream", ""}
ALLOWED_DOCX_MIMES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/octet-stream",
    "",
}

ACTION_VERBS = {
    "architected", "automated", "built", "created", "designed", "developed",
    "deployed", "engineered", "enhanced", "evaluated", "implemented", "improved",
    "increased", "integrated", "launched", "led", "managed", "migrated",
    "optimized", "orchestrated", "reduced", "refactored", "researched",
    "scaled", "streamlined", "tested", "trained", "transformed",
}


class ResumeValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


class ResumeParseError(ValueError):
    """Raised when text cannot be extracted from a resume file."""


def validate_uploaded_file(file_storage, max_bytes=5 * 1024 * 1024, allowed_extensions=None):
    """
    Validate an uploaded Werkzeug FileStorage before saving:
    - Non-empty filename sanitized with secure_filename
    - Allowed extension (explicitly rejects legacy .doc)
    - Non-empty payload and within max_bytes
    - Magic bytes & structural validation (PDF header or DOCX ZIP with word/document.xml)
    Returns (safe_filename, ext).
    """
    allowed_extensions = allowed_extensions or ALLOWED_RESUME_EXTENSIONS

    if not file_storage or not file_storage.filename:
        raise ResumeValidationError("No file selected. Please choose a PDF or DOCX file.")

    safe_name = secure_filename(file_storage.filename)
    if not safe_name:
        raise ResumeValidationError("Invalid filename.")

    ext = os.path.splitext(safe_name)[1].lower()
    if ext == ".doc":
        raise ResumeValidationError(
            "Legacy .doc (Word 97-2003) files are not supported. Please save your resume as .docx or .pdf."
        )
    if ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(e.upper().lstrip(".") for e in allowed_extensions))
        raise ResumeValidationError(f"Unsupported file format '{ext or 'unknown'}'. Allowed formats: {allowed_str}.")

    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)

    if size == 0:
        raise ResumeValidationError("Uploaded file is empty (0 bytes).")
    if size > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        raise ResumeValidationError(f"File exceeds maximum allowed size of {max_mb} MB.")

    header = stream.read(16)
    stream.seek(0)
    mimetype = (file_storage.mimetype or "").lower().strip()

    if ext == ".pdf":
        if mimetype and mimetype not in ALLOWED_PDF_MIMES:
            raise ResumeValidationError(f"Invalid MIME type '{mimetype}' for a PDF file.")
        if not header.lstrip().startswith(b"%PDF-"):
            raise ResumeValidationError("File content does not match a valid PDF signature.")
    elif ext == ".docx":
        if mimetype and mimetype not in ALLOWED_DOCX_MIMES:
            raise ResumeValidationError(f"Invalid MIME type '{mimetype}' for a DOCX file.")
        if not header.startswith(b"PK\x03\x04"):
            raise ResumeValidationError("File content does not match a valid DOCX archive.")
        try:
            with zipfile.ZipFile(stream) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise ResumeValidationError("Invalid DOCX file: missing document content.")
        except zipfile.BadZipFile:
            raise ResumeValidationError("Corrupted DOCX archive.")
        finally:
            stream.seek(0)
    elif ext == ".txt":
        if mimetype and not (mimetype.startswith("text/") or mimetype in ("application/octet-stream", "")):
            raise ResumeValidationError(f"Invalid MIME type '{mimetype}' for a text file.")

    return safe_name, ext


def extract_text_from_pdf(file_path):
    """Extract text from a PDF file using pypdf with clear error handling."""
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(file_path)
    except PdfReadError as exc:
        raise ResumeParseError(f"Unable to read PDF (file may be corrupted): {exc}") from exc
    except Exception as exc:
        raise ResumeParseError(f"Failed to open PDF file: {exc}") from exc

    if reader.is_encrypted:
        try:
            if reader.decrypt("") == 0:
                raise ResumeParseError(
                    "This PDF is password-protected. Please upload an unencrypted PDF."
                )
        except ResumeParseError:
            raise
        except Exception as exc:
            raise ResumeParseError(
                "This PDF is encrypted and cannot be parsed without a password."
            ) from exc

    pages_text = []
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(page_text)
        except Exception:
            continue

    combined = "\n".join(pages_text).strip()
    if len(re.sub(r"\s+", "", combined)) < 25:
        raise ResumeParseError(
            "No extractable text was found in this PDF. It appears to be a scanned or image-only PDF. "
            "OCR is not enabled; please export a text-based PDF or upload a DOCX file."
        )
    return combined


def extract_text_from_docx(file_path):
    """Extract text from DOCX paragraphs, tables, and headers/footers."""
    import docx
    from docx.opc.exceptions import PackageNotFoundError

    try:
        doc = docx.Document(file_path)
    except (PackageNotFoundError, zipfile.BadZipFile) as exc:
        raise ResumeParseError("Unable to open DOCX file (corrupted or invalid format).") from exc
    except Exception as exc:
        raise ResumeParseError(f"Failed to read DOCX file: {exc}") from exc

    chunks = []

    for section in doc.sections:
        for para in section.header.paragraphs:
            if para.text.strip():
                chunks.append(para.text.strip())

    for para in doc.paragraphs:
        if para.text.strip():
            chunks.append(para.text.strip())

    # Many resumes use two-column tables for layout/skills/education
    seen_cell_texts = set()
    for table in doc.tables:
        for row in table.rows:
            row_parts = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text and cell_text not in seen_cell_texts:
                    seen_cell_texts.add(cell_text)
                    row_parts.append(cell_text)
            if row_parts:
                chunks.append(" | ".join(row_parts))

    combined = "\n".join(chunks).strip()
    if len(re.sub(r"\s+", "", combined)) < 20:
        raise ResumeParseError(
            "The DOCX file contains no readable resume text (it may be empty or contain only images)."
        )
    return combined


def extract_text(file_path):
    """Extract text from a resume file (PDF or DOCX)."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    if ext == ".docx":
        return extract_text_from_docx(file_path)
    if ext == ".doc":
        raise ResumeValidationError(
            "Legacy .doc files are not supported. Please convert to .docx or .pdf."
        )
    raise ResumeValidationError(f"Unsupported file format: {ext}")


def extract_text_from_jd_file(file_path):
    """Extract job description text from .txt, .pdf, or .docx."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read().strip()
        if not text:
            raise ResumeParseError("Uploaded job description text file is empty.")
        return text
    return extract_text(file_path)


def normalize_text(text):
    """Lowercase and normalize whitespace while preserving tech symbols (#, +, /, -, .)."""
    text = text.lower()
    text = re.sub(r"[^\w\s/#+\-.]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _build_skill_regex(raw_term):
    """Build boundary-aware regex for technical terms including C++, C#, Node.js, CI/CD."""
    escaped = re.escape(raw_term.lower())
    first_char = raw_term[0] if raw_term else ""
    last_char = raw_term[-1] if raw_term else ""

    if first_char.isalnum() or first_char == "_":
        left = r"(?<!\w)"
    else:
        left = r"(?:(?<=\s)|(?<=^))"

    if last_char.isalnum() or last_char == "_":
        right = r"(?!\w)"
    else:
        right = r"(?:(?=\s)|(?=$)|(?=[,;.\)\]]))"

    return left + escaped + right


def _find_skill_matches_in_text(normalized_text, skill_list):
    """Search normalized text for canonical skills and their aliases."""
    aliases_by_canonical = defaultdict(list)
    for alias, canonical in SKILL_ALIASES.items():
        aliases_by_canonical[canonical].append(alias)

    found = set()
    counts = Counter()

    for skill in skill_list:
        raw_patterns = [skill.lower()] + aliases_by_canonical.get(skill, [])
        # Avoid false positives on single-letter skill "R" unless clearly isolated or alongside RStudio/data context
        for raw in raw_patterns:
            raw_clean = raw.strip().lower()
            if not raw_clean:
                continue
            if raw_clean == "r":
                matches = re.findall(r"(?:^|[\s,|/])r(?:[\s,|/]|$)", normalized_text)
            else:
                try:
                    pattern = _build_skill_regex(raw_clean)
                    matches = re.findall(pattern, normalized_text)
                except re.error:
                    count = normalized_text.count(raw_clean)
                    matches = [raw_clean] * count if count > 0 else []

            if matches:
                found.add(skill)
                counts[skill] += len(matches)

    return found, dict(counts)


def detect_sections(text):
    """
    Identify standard resume sections across the full document without arbitrary line cutoffs.
    Returns dict: section_name -> content string.
    """
    heading_patterns = {
        "Summary": re.compile(
            r"^\s*(?:professional\s+summary|career\s+summary|executive\s+summary|summary|career\s+objective|objective|profile|about\s+me)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
        "Skills": re.compile(
            r"^\s*(?:technical\s+skills|core\s+competencies|key\s+skills|skills\s*&\s*tools|skills|technologies|tech\s+stack|tools\s*&\s*technologies)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
        "Experience": re.compile(
            r"^\s*(?:professional\s+experience|work\s+experience|employment\s+history|work\s+history|internship\s+experience|internships|experience)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
        "Projects": re.compile(
            r"^\s*(?:academic\s+projects|personal\s+projects|key\s+projects|selected\s+projects|project\s+experience|projects)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
        "Education": re.compile(
            r"^\s*(?:educational\s+qualifications|academic\s+background|education|academics|qualifications)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
        "Certifications": re.compile(
            r"^\s*(?:certifications?\s*(?:&|and)?\s*(?:courses|licenses|training)?|certificates|licenses\s*(?:&|and)?\s*certifications|achievements\s*(?:&|and)?\s*certifications)\b\s*[:\-–—]?\s*(.*)$",
            re.IGNORECASE,
        ),
    }

    sections = {}
    current_section = None
    buffer = []

    def flush():
        nonlocal buffer
        if current_section:
            content = "\n".join(line for line in buffer if line.strip()).strip()
            if current_section in sections and content:
                sections[current_section] = (sections[current_section] + "\n" + content).strip()
            elif content or current_section not in sections:
                sections[current_section] = content
        buffer = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        matched_section = None
        inline_rest = ""
        # Heading lines are usually concise (<= 7 words before ':' or full line <= 60 chars)
        word_count = len(line.split())
        if len(line) <= 75 and word_count <= 8:
            for sec_name, regex in heading_patterns.items():
                m = regex.match(line)
                if m:
                    matched_section = sec_name
                    inline_rest = (m.group(1) or "").strip()
                    break

        if matched_section:
            flush()
            current_section = matched_section
            if inline_rest:
                buffer.append(inline_rest)
        elif current_section:
            buffer.append(line)

    flush()

    # Fallback inference if explicit headings were missed (e.g., inline "University" / "Bachelor")
    lower = text.lower()
    if "Education" not in sections and any(
        kw in lower for kw in ("bachelor", "master", "b.tech", "b.e.", "b.sc", "m.sc", "university", "college", "gpa")
    ):
        edu_lines = [
            ln.strip()
            for ln in text.splitlines()
            if any(kw in ln.lower() for kw in ("university", "college", "bachelor", "master", "b.tech", "degree", "gpa"))
        ]
        if edu_lines:
            sections["Education"] = "\n".join(edu_lines[:6])

    return sections


def analyze_resume_structure(text, sections):
    """Compute structural quality metrics (word count, bullets, action verbs, quantified metrics)."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    words = re.findall(r"\b\w+\b", text)
    bullet_lines = [ln for ln in lines if re.match(r"^(?:[•\-\*\u2022\u25cf]|\d+\.)\s+", ln)]
    quantified_matches = re.findall(
        r"\b\d+(?:\.\d+)?%|\$\d[\d,]*(?:\.\d+)?[kKmMbB]?|\b\d+\+?\s*(?:users|clients|requests|ms|seconds|hours|days|projects|models|pipelines|team|members)\b",
        text,
        flags=re.IGNORECASE,
    )
    lower_words = set(w.lower() for w in words)
    found_action_verbs = sorted(lower_words & ACTION_VERBS)

    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text))
    has_phone = bool(re.search(r"(?:\+?\d[\d\-\s\(\)]{7,}\d)", text))
    has_links = bool(re.search(r"(?:github\.com|linkedin\.com|https?://)", text, re.IGNORECASE))

    section_word_counts = {
        sec: len(re.findall(r"\b\w+\b", content))
        for sec, content in sections.items()
    }

    return {
        "word_count": len(words),
        "line_count": len(lines),
        "bullet_count": len(bullet_lines),
        "quantified_metrics_count": len(quantified_matches),
        "action_verbs_found": found_action_verbs,
        "has_email": has_email,
        "has_phone": has_phone,
        "has_links": has_links,
        "section_word_counts": section_word_counts,
    }


def detect_skills(text, job_role, sections=None):
    """
    Detect role-specific and cross-domain skills in resume text, plus section context.
    Returns (found_skills, missing_skills, keyword_counts, extra_skills, skill_context).
    """
    normalized = normalize_text(text)
    role_data = JOB_ROLES.get(job_role, {})
    all_required = set(role_data.get("technical_skills", []) + role_data.get("soft_skills", []))
    ats_keywords = set(role_data.get("ats_keywords", []))
    role_skills = all_required | ats_keywords

    all_known = get_all_known_skills()
    found_all, all_counts = _find_skill_matches_in_text(normalized, all_known)

    found_role_skills = found_all & role_skills
    missing_role_skills = role_skills - found_role_skills
    extra_skills = sorted(found_all - role_skills)

    # Context-aware mapping: which sections mention each detected skill
    skill_context = {}
    if sections:
        sec_normalized = {sec: normalize_text(content) for sec, content in sections.items() if content}
        for skill in found_all:
            appears_in = []
            for sec_name, sec_text in sec_normalized.items():
                sec_found, _ = _find_skill_matches_in_text(sec_text, [skill])
                if skill in sec_found:
                    appears_in.append(sec_name)
            skill_context[skill] = appears_in

    return (
        found_role_skills,
        missing_role_skills,
        {k: v for k, v in all_counts.items() if k in found_all},
        extra_skills,
        skill_context,
    )


def detect_experience_level(text):
    """
    Detect experience level from explicit year statements, employment date spans, or fresher signals.
    """
    normalized = text.lower()
    year_patterns = [
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)",
        r"(?:experience|exp)\s*(?:of)?\s*(\d+)\+?\s*(?:years?|yrs?)",
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:in|of|working)",
    ]

    max_years = 0
    for pattern in year_patterns:
        for match in re.findall(pattern, normalized):
            try:
                years = int(match)
                if 0 < years <= 40:
                    max_years = max(max_years, years)
            except ValueError:
                pass

    # Also estimate span from date ranges in Experience section like "2021 - 2024" or "2022 - Present"
    if max_years == 0:
        range_matches = re.findall(r"\b(20\d{2})\s*[\-–—to]+\s*(20\d{2}|present|current)\b", normalized)
        total_span = 0
        for start_s, end_s in range_matches:
            start_y = int(start_s)
            end_y = 2026 if end_s in ("present", "current") else int(end_s)
            if 2000 <= start_y <= end_y <= 2027:
                total_span += (end_y - start_y)
        if total_span > 0:
            max_years = min(total_span, 20)

    if max_years == 0:
        return "Fresher"
    if max_years <= 2:
        return "Junior (1-2 years)"
    if max_years <= 5:
        return "Mid (3-5 years)"
    return "Senior (5+ years)"


def is_valid_resume_text(text):
    """Verify extracted text plausibly represents a resume."""
    resume_indicators = [
        "education", "experience", "skills", "projects", "work",
        "university", "college", "degree", "certifications", "certificate",
        "summary", "objective", "qualification", "employment",
        "intern", "internship", "professional", "achievements",
        "responsibilities", "bachelor", "master", "b.tech", "resume",
        "curriculum vitae", "github", "linkedin", "python", "sql", "java",
    ]
    text_lower = (text or "").lower()
    matches = sum(1 for kw in resume_indicators if kw in text_lower)
    return matches >= 2


def parse_resume(file_path, job_role):
    """
    Full resume parsing pipeline.
    Returns a structured dict with extracted text, skills, sections, structure metrics, and context.
    """
    text = extract_text(file_path)
    sections = detect_sections(text)
    found_skills, missing_skills, keyword_counts, extra_skills, skill_context = detect_skills(
        text, job_role, sections=sections
    )
    experience_level = detect_experience_level(text)
    structure = analyze_resume_structure(text, sections)

    role_data = JOB_ROLES.get(job_role, {})
    tech_skills_set = set(role_data.get("technical_skills", []))
    soft_skills_set = set(role_data.get("soft_skills", []))

    found_technical = found_skills & tech_skills_set
    found_soft = found_skills & soft_skills_set
    missing_technical = tech_skills_set - found_skills
    missing_soft = soft_skills_set - found_skills

    return {
        "raw_text": text,
        "found_skills": sorted(list(found_skills)),
        "missing_skills": sorted(list(missing_skills)),
        "found_technical": sorted(list(found_technical)),
        "found_soft": sorted(list(found_soft)),
        "missing_technical": sorted(list(missing_technical)),
        "missing_soft": sorted(list(missing_soft)),
        "extra_skills": extra_skills,
        "all_detected_skills": sorted(list(found_skills | set(extra_skills))),
        "keyword_counts": keyword_counts,
        "skill_context": skill_context,
        "sections": sections,
        "structure": structure,
        "experience_level": experience_level,
        "job_role": job_role,
    }
