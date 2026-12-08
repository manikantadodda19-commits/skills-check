"""
Course & Learning Resource Recommendation Engine — Suggests courses and documentation
based on missing skills, JD gaps, and learning stage.
"""

import urllib.parse

from skills_db import COURSE_CATALOG, JOB_ROLES


def get_resource_for_skill(skill):
    """Return a catalog course or a safe curated search resource for any skill."""
    if skill in COURSE_CATALOG:
        entry = COURSE_CATALOG[skill].copy()
        entry["skill"] = skill
        return entry

    q = urllib.parse.quote_plus(f"{skill} course tutorial")
    return {
        "skill": skill,
        "title": f"{skill} Fundamentals & Practice",
        "platform": "Coursera / Docs",
        "level": "intermediate",
        "description": f"Explore structured tutorials and documentation to build proficiency in {skill}.",
        "icon": "📘",
        "url": f"https://www.coursera.org/search?query={q}",
        "docs_url": f"https://www.google.com/search?q={urllib.parse.quote_plus(skill + ' official documentation')}",
    }


def get_recommended_courses(parsed_data, jd_missing_skills=None, max_courses=9):
    """
    Return recommended courses prioritized by:
      1. Missing JD skills (if JD provided)
      2. Missing ATS-critical technical skills
      3. Other missing role technical skills
      4. Low-mention skills for reinforcement
    """
    job_role = parsed_data["job_role"]
    missing_skills = parsed_data["missing_skills"]
    missing_technical = parsed_data["missing_technical"]
    keyword_counts = parsed_data["keyword_counts"]

    role_data = JOB_ROLES.get(job_role, {})
    ats_keywords = set(role_data.get("ats_keywords", []))

    ordered_skills = []
    seen_skills = set()

    for skill in (jd_missing_skills or []):
        if skill not in seen_skills:
            ordered_skills.append((skill, "high", "Required in target job description"))
            seen_skills.add(skill)

    for skill in missing_technical:
        if skill in ats_keywords and skill not in seen_skills:
            ordered_skills.append((skill, "high", f"Missing ATS keyword — critical for {job_role}"))
            seen_skills.add(skill)

    for skill in missing_technical:
        if skill not in seen_skills:
            ordered_skills.append((skill, "high", f"Missing role skill for {job_role}"))
            seen_skills.add(skill)

    for skill in missing_skills:
        if skill in ats_keywords and skill not in seen_skills:
            ordered_skills.append((skill, "medium", f"Recommended ATS keyword for {job_role}"))
            seen_skills.add(skill)

    low_mention_skills = [
        skill
        for skill in parsed_data["found_skills"]
        if keyword_counts.get(skill, 0) <= 1 and skill in COURSE_CATALOG and skill not in seen_skills
    ]
    for skill in low_mention_skills:
        ordered_skills.append(
            (skill, "medium", f"Mentioned only {keyword_counts.get(skill, 0)} time(s) — strengthen depth")
        )

    courses = []
    seen_titles = set()

    for skill, priority, reason in ordered_skills:
        if len(courses) >= max_courses:
            break
        if skill not in COURSE_CATALOG and priority != "high":
            continue
        course = get_resource_for_skill(skill)
        if course["title"] in seen_titles:
            continue
        course["priority"] = priority
        course["reason"] = reason
        courses.append(course)
        seen_titles.add(course["title"])

    return courses
