import os
import json
import re
import warnings

import pdfplumber
import docx
import spacy
import phonenumbers
from rapidfuzz import fuzz
import dateparser

# ------------------ SETUP ------------------

warnings.filterwarnings("ignore")
nlp = spacy.load("en_core_web_sm")

RESUME_DIR = "resumes"
OUTPUT_DIR = "output"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "parsed_resumes.json")

# ------------------ CONFIG ------------------

SECTION_HEADINGS = {
    "summary": ["summary", "profile", "about", "objective"],
    "education": ["education", "qualification", "academic"],
    "experience": ["experience", "employment", "work history"],
    "skills": ["skills", "technical skills", "technologies"],
    "projects": ["projects", "personal projects"],
    "certifications": ["certifications", "certificates"]
}

SKILL_WHITELIST = {
    "python", "java", "c++", "sql", "aws", "docker", "kubernetes",
    "selenium", "pandas", "numpy", "react", "node", "git", "linux"
}

# ------------------ HELPERS ------------------

def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()

def extract_email(text):
    match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    return match.group() if match else ""

def extract_phone(text):
    phones = set()
    for match in phonenumbers.PhoneNumberMatcher(text, None):
        phones.add(
            phonenumbers.format_number(
                match.number,
                phonenumbers.PhoneNumberFormat.E164
            )
        )
    return list(phones)

def extract_name(text, lines):
    for line in lines[:3]:
        if 2 <= len(line.split()) <= 4:
            doc = nlp(line)
            if any(ent.label_ == "PERSON" for ent in doc.ents):
                return line

    doc = nlp(text[:400])
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text

    return ""

def extract_location(text):
    doc = nlp(text[:600])
    for ent in doc.ents:
        if ent.label_ in ("GPE", "LOC"):
            return ent.text
    return ""

def detect_sections(lines):
    sections = {}
    current = "other"
    sections[current] = []

    for line in lines:
        scores = {}
        for sec, keys in SECTION_HEADINGS.items():
            scores[sec] = max(
                fuzz.partial_ratio(line.lower(), k) for k in keys
            )

        best = max(scores, key=scores.get)

        if scores[best] > 80 and len(line.split()) <= 4:
            current = best
            sections.setdefault(current, [])
        else:
            sections[current].append(line)

    return sections

def normalize_skills(lines):
    skills = set()
    text = " ".join(lines).lower()
    for skill in SKILL_WHITELIST:
        if skill in text:
            skills.add(skill)
    return sorted(skills)

def parse_experience(lines):
    experiences = []
    current = {}

    for line in lines:
        if re.search(r"\b(19|20)\d{2}|\bpresent\b", line.lower()):
            if current:
                experiences.append(current)
                current = {}
            current["duration"] = line
        elif len(line.split()) <= 6:
            current["role_company"] = line
        else:
            current.setdefault("responsibilities", []).append(line)

    if current:
        experiences.append(current)

    return experiences

# ------------------ TEXT EXTRACTION ------------------

def extract_text(file_path):
    if file_path.endswith(".pdf"):
        with pdfplumber.open(file_path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)

    if file_path.endswith(".docx"):
        doc = docx.Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs)

    return ""

# ------------------ FULL TEXT BUILDER (NEW) ------------------

def build_full_text(parsed):
    parts = []

    for value in parsed.values():
        if isinstance(value, str):
            parts.append(value)

        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    for v in item.values():
                        if isinstance(v, str):
                            parts.append(v)
                        elif isinstance(v, list):
                            parts.extend(
                                x for x in v if isinstance(x, str)
                            )

    return "\n".join(parts)

# ------------------ MAIN PARSER ------------------

def parse_resume(file_path):
    raw_text = extract_text(file_path)
    lines = [clean_text(l) for l in raw_text.split("\n") if l.strip()]

    sections = detect_sections(lines)

    parsed = {
        "file_name": os.path.basename(file_path),
        "name": extract_name(raw_text, lines),
        "email": extract_email(raw_text),
        "mobile_numbers": extract_phone(raw_text),
        "location": extract_location(raw_text),

        "profile_summary": " ".join(sections.get("summary", [])),
        "education": sections.get("education", []),

        "experience": parse_experience(
            sections.get("experience", [])
        ),

        "skills": normalize_skills(
            sections.get("skills", [])
        ),

        "projects": sections.get("projects", []),
        "certifications": sections.get("certifications", [])
    }

    # 🔴 CRITICAL FIX FOR PIPELINE
    parsed["full_text"] = build_full_text(parsed)

    return parsed

# ------------------ RUNNER ------------------

def main():
    all_resumes = []

    for file in os.listdir(RESUME_DIR):
        if file.endswith((".pdf", ".docx")):
            path = os.path.join(RESUME_DIR, file)
            all_resumes.append(parse_resume(path))

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_resumes, f, indent=4)

    print(f"✅ Parsed {len(all_resumes)} resumes")

if __name__ == "__main__":
    main()
