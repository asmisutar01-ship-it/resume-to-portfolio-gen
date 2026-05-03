import re

import json

# ---------------------------------------------------------------------------
# Job recommendation mapping (no external API needed)
# ---------------------------------------------------------------------------
JOB_MAP = [
    {
        "keywords": ["python", "flask", "django"],
        "role": "Backend Developer",
    },
    {
        "keywords": ["react", "javascript", "js", "node", "html", "css"],
        "role": "Frontend Developer",
    },
    {
        "keywords": ["sql", "pandas", "numpy", "data"],
        "role": "Data Analyst",
    },
    {
        "keywords": ["aws", "docker", "kubernetes", "linux"],
        "role": "DevOps Engineer",
    },
    {
        "keywords": ["java", "spring"],
        "role": "Java Developer",
    },
    {
        "keywords": ["git"],
        "role": "Software Developer",
    },
]

def map_jobs(skills):
    """Return up to 5 job recommendations based on detected skills."""
    skills_lower = [s.lower() for s in skills]
    matched = []
    seen = set()

    for job in JOB_MAP:
        if any(kw in skills_lower for kw in job["keywords"]):
            if job["role"] not in seen:
                kw_url = job["role"].replace(" ", "+").lower()
                matched.append({
                    "role": job["role"],
                    "link": f"https://www.linkedin.com/jobs/search/?keywords={kw_url}"
                })
                seen.add(job["role"])

    # Always show at least one fallback role
    if not matched:
        matched.append({
            "role": "Software Developer",
            "link": "https://www.linkedin.com/jobs/search/?keywords=software+developer"
        })

    return matched[:5]

def score_resume(data, use_ai=False):
    """
    Score the resume using rule-based scoring (default) or AI (if use_ai=True).
    """
    if use_ai:
        try:
            import google.generativeai as genai
            import os
            api_key = os.environ.get("GEMINI_API_KEY")
            if api_key:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-flash')
                prompt = (
                    "Analyze this resume like an ATS. Return concise structured output in JSON format with exactly these keys: "
                    '"score" (integer out of 10), "summary" (string), "strengths" (list of 3 strings), '
                    '"improvements" (list of 3 strings), "missing_keywords" (list of 3 strings), "best_roles" (list of 3 strings).\n\n'
                    f"Resume Data: {json.dumps(data)}"
                )
                response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
                ai_data = json.loads(response.text)
                
                # If AI returned best_roles, we overwrite the rule-based jobs in data
                if "best_roles" in ai_data and ai_data["best_roles"]:
                    data["jobs"] = [
                        {
                            "role": role,
                            "link": f"https://www.linkedin.com/jobs/search/?keywords={role.replace(' ', '+').lower()}"
                        } for role in ai_data["best_roles"]
                    ]
                
                return {
                    "score": ai_data.get("score", 7),
                    "strengths": ai_data.get("strengths", [])[:3],
                    "improvements": ai_data.get("improvements", [])[:3],
                    "summary": ai_data.get("summary", ""),
                    "missing_keywords": ai_data.get("missing_keywords", []),
                    "best_roles": ai_data.get("best_roles", []),
                    "is_ai": True
                }
        except Exception as e:
            print(f"AI scoring failed: {e}. Falling back to rule-based scoring.")

    # ---- Rule-based Scoring (Fallback / Default) ----
    score = 0
    strengths = []
    improvements = []

    # ---- Skills: >= 5 → +2 ----
    skills = data.get("skills", [])
    if isinstance(skills, list) and len(skills) >= 5:
        score += 2
        strengths.append(f"Strong skill set with {len(skills)} listed technologies")
    else:
        count = len(skills) if isinstance(skills, list) else 0
        improvements.append(f"Add more technical skills (currently {count}, aim for 5+)")

    # ---- Projects: >= 2 → +3 ----
    projects = data.get("projects", [])
    proj_count = len(projects) if isinstance(projects, list) else 0
    if proj_count >= 2:
        score += 3
        strengths.append(f"Showcases {proj_count} projects demonstrating practical experience")
    else:
        improvements.append(
            "Include at least 2 projects with descriptions and links"
            if proj_count == 0
            else "Add more projects — aim for 2 or more"
        )

    # ---- GitHub links: present → +2 ----
    github_links = data.get("github_links", [])
    if github_links:
        score += 2
        strengths.append("GitHub profile is present, showing active development")
    else:
        improvements.append("Add your GitHub profile URL to your resume")

    # ---- Education: present → +1 ----
    education = data.get("education", "No education detailed.")
    if education and education != "No education detailed.":
        score += 1
        strengths.append("Education section is clearly present")
    else:
        improvements.append("Add your educational background to the resume")

    # ---- Summary: length > 50 chars → +2 ----
    summary = data.get("summary", "No summary provided.")
    if summary and summary != "No summary provided." and len(summary) > 50:
        score += 2
        strengths.append("Well-written professional summary gives a strong first impression")
    else:
        improvements.append("Write a professional summary (50+ characters) at the top of your resume")

    # Cap at 10
    score = min(score, 10)

    # Ensure we always have 3 items in each list
    default_strengths = [
        "Resume was successfully parsed",
        "Contact information is available",
        "Portfolio was generated successfully",
    ]
    default_improvements = [
        "Add more technical skills",
        "Include real project links",
        "Write a strong professional summary",
    ]
    while len(strengths) < 3:
        strengths.append(default_strengths[len(strengths)])
    while len(improvements) < 3:
        improvements.append(default_improvements[len(improvements)])

    return {
        "score": score,
        "strengths": strengths[:3],
        "improvements": improvements[:3],
        "is_ai": False
    }



# ---------------------------------------------------------------------------
# Section keyword maps  (all lowercase)
# ---------------------------------------------------------------------------

KNOWN_SECTION_MAP = {
    "summary":   ["summary", "profile", "objective", "about", "about me",
                  "professional summary", "career objective", "personal statement"],
    "skills":    ["skills", "technical skills", "technologies", "core competencies",
                  "skills & technologies", "key skills", "tools", "tech stack"],
    "projects":  ["projects", "project experience", "personal projects", "portfolio",
                  "key projects", "academic projects", "notable projects",
                  "project work", "projects & work"],
    "education": ["education", "academic", "degree", "qualifications",
                  "academic background", "academic qualifications",
                  "educational background"],
}

EXTRA_SECTION_KEYWORDS = [
    "work experience", "experience", "employment history", "professional experience",
    "internship", "internships",
    "achievements", "accomplishments", "highlights",
    "certifications", "certificates", "licenses", "credentials",
    "awards", "honors", "recognition",
    "volunteer", "volunteering", "community",
    "languages", "interests", "hobbies", "activities",
    "publications", "research",
    "references", "extra", "additional information",
]

_ALL_KEYWORDS = (
    [kw for kws in KNOWN_SECTION_MAP.values() for kw in kws]
    + EXTRA_SECTION_KEYWORDS
)


def _is_section_header(line):
    stripped = line.strip().rstrip(":").strip()
    if len(stripped) < 3 or len(stripped) > 55:
        return False
    lower = stripped.lower()
    # 1. Match known keywords first (any case)
    if any(lower == kw or lower.startswith(kw + " ") for kw in _ALL_KEYWORDS):
        return True
    # 2. All-caps heuristic: must be long enough to not be an acronym like 'MIT'
    if stripped.isupper() and 4 <= len(stripped) <= 40 and len(stripped.split()) <= 6:
        return True
    return False


def _split_into_sections(lines):
    sections = [("_header", [])]
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        if _is_section_header(stripped):
            sections.append((stripped.rstrip(":").strip(), []))
        else:
            sections[-1][1].append(stripped)
    return sections


def _canonical_key(heading):
    lower = heading.lower()
    for key, variants in KNOWN_SECTION_MAP.items():
        if any(lower == v or lower.startswith(v) for v in variants):
            return key
    return None


def _parse_projects(lines):
    url_re = re.compile(r"https?://[^\s]+|www\.[^\s]+")
    project_list = []
    current = None

    for stripped in lines:
        url_match = url_re.search(stripped)
        is_link_label = stripped.lower().startswith(
            ("github:", "repo:", "live:", "link:", "url:")
        )

        if url_match or is_link_label:
            if current is not None and not current["link"]:
                current["link"] = (
                    url_match.group(0) if url_match
                    else stripped.split(":", 1)[1].strip()
                )
            continue

        is_bullet = stripped.startswith(("•", "-", "*", "·", "◦"))
        is_title = len(stripped) < 80 and not stripped.endswith(".") and not is_bullet

        if is_title:
            if current is not None:
                project_list.append(current)
            current = {"name": stripped, "description": "", "link": ""}
        else:
            if current is None:
                current = {"name": "Project", "description": "", "link": ""}
            current["description"] += stripped.lstrip("•-*·◦ ") + " "

    if current is not None:
        project_list.append(current)

    return project_list


# ---------------------------------------------------------------------------
# Resume data parser
# ---------------------------------------------------------------------------

def parse_resume_data(text):
    data = {
        "name": "Not Found",
        "email": "Not Found",
        "phone": "Not Found",
        "summary": "No summary provided.",
        "skills": [],
        "projects": "No projects detailed.",
        "education": "No education detailed.",
        "github_links": [],
        "all_urls": [],
        "extra_sections": {},
    }

    if not text:
        return data

    # ---- URLs ---------------------------------------------------------------
    url_pattern = r"https?://[^\s]+|www\.[^\s]+"
    data["all_urls"] = re.findall(url_pattern, text)
    for url in data["all_urls"]:
        if "github.com" in url.lower() and url not in data["github_links"]:
            data["github_links"].append(url)

    # ---- Contact & Name -----------------------------------------------------
    email_match = re.search(r"[\w\.-]+@[\w\.-]+", text)
    if email_match:
        data["email"] = email_match.group(0)

    phone_match = re.search(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text)
    if phone_match:
        data["phone"] = phone_match.group(0)

    lines = text.strip().split("\n")
    for line in lines:
        clean = line.strip()
        if 2 < len(clean) < 30:
            data["name"] = clean
            break

    # ---- Skills (full-text keyword scan) ------------------------------------
    SKILL_KEYWORDS = [
        "python", "java", "c++", "javascript", "typescript", "react", "vue",
        "angular", "html", "css", "node", "sql", "flask", "django", "fastapi",
        "git", "aws", "azure", "gcp", "docker", "kubernetes", "linux", "spring",
        "pandas", "numpy", "tensorflow", "pytorch", "mongodb", "postgresql",
        "redis", "graphql",
    ]
    text_lower = text.lower()
    found = [s for s in SKILL_KEYWORDS if s in text_lower]
    if found:
        data["skills"] = [s.capitalize() for s in found]

    # ---- Split into sections and process each -------------------------------
    sections = _split_into_sections(lines)

    for heading, content_lines in sections:
        if heading == "_header" or not content_lines:
            continue

        key = _canonical_key(heading)

        if key == "summary":
            data["summary"] = " ".join(content_lines)

        elif key == "education":
            data["education"] = " ".join(content_lines)

        elif key == "skills":
            raw = " ".join(content_lines)
            tokens = re.split(r"[,•|\n]+", raw)
            extra = [t.strip() for t in tokens if 1 < len(t.strip()) < 30]
            combined = list({s.lower(): s for s in data["skills"] + extra}.values())
            if combined:
                data["skills"] = combined

        elif key == "projects":
            parsed = _parse_projects(content_lines)
            if parsed:
                data["projects"] = parsed

        else:
            # Unknown / extra section — store by title-cased heading
            nice = heading.title()
            if nice not in data["extra_sections"]:
                data["extra_sections"][nice] = content_lines
            else:
                data["extra_sections"][nice].extend(content_lines)
    return data

from collections import Counter

def generate_analytics(data):
    """Generate basic analytics for the dashboard."""
    # Score
    review = score_resume(data)
    score = review.get("score", 0)

    # Counts
    skills = data.get("skills", [])
    skills_count = len(skills) if isinstance(skills, list) else 0

    projects = data.get("projects", [])
    projects_count = len(projects) if isinstance(projects, list) else 0

    # Top Keywords (basic tokenization of summary + education + projects)
    text_corpus = data.get("summary", "") + " " + data.get("education", "")
    if isinstance(projects, list):
        for p in projects:
            text_corpus += " " + p.get("name", "") + " " + p.get("description", "")
            
    words = re.findall(r'\b[a-zA-Z]{4,}\b', text_corpus.lower())
    stop_words = {"this", "that", "with", "from", "your", "have", "been", "were", "they", "their", "what", "which", "when", "about", "project", "used", "using", "developed", "built", "created", "under", "over"}
    filtered = [w for w in words if w not in stop_words]
    
    top_keywords = [word for word, count in Counter(filtered).most_common(5)]

    score_percentage = (score / 10.0) * 100

    # Skill Categorization
    frontend_kws = {"react", "javascript", "js", "html", "css", "vue", "angular", "typescript", "tailwind"}
    backend_kws = {"python", "java", "c++", "node", "express", "flask", "django", "fastapi", "spring"}
    data_kws = {"sql", "pandas", "numpy", "tensorflow", "pytorch", "mongodb", "postgresql", "mysql"}
    tools_kws = {"git", "aws", "docker", "kubernetes", "linux", "azure", "gcp"}

    skill_categories = {"Frontend": 0, "Backend": 0, "Data": 0, "Tools": 0, "Other": 0}
    if isinstance(skills, list):
        for s in skills:
            s_low = s.lower()
            if s_low in frontend_kws: skill_categories["Frontend"] += 1
            elif s_low in backend_kws: skill_categories["Backend"] += 1
            elif s_low in data_kws: skill_categories["Data"] += 1
            elif s_low in tools_kws: skill_categories["Tools"] += 1
            else: skill_categories["Other"] += 1

    # Missing Sections & Suggestions
    missing_sections = []
    suggestions = []
    
    if not data.get("github_links"):
        missing_sections.append("GitHub Links")
        suggestions.append("Add your GitHub profile to showcase your code.")
        
    summary = data.get("summary", "")
    if not summary or summary == "No summary provided." or len(summary) < 50:
        missing_sections.append("Strong Summary")
        suggestions.append("Write a professional summary (50+ characters) at the top of your resume.")
        
    if projects_count < 2:
        missing_sections.append("Projects")
        suggestions.append("Include at least 2 detailed projects with links.")
        
    if not data.get("education") or data.get("education") == "No education detailed.":
        missing_sections.append("Education")
        suggestions.append("Add your educational background.")

    # Only keep top 3 suggestions
    suggestions = suggestions[:3]

    return {
        "skills_count": skills_count,
        "projects_count": projects_count,
        "score": score,
        "score_percentage": score_percentage,
        "top_keywords": top_keywords,
        "skill_categories": skill_categories,
        "missing_sections": missing_sections,
        "suggestions": suggestions
    }
