"""
Analysis Engine — Computes ATS keyword coverage estimates, NLP/ML similarity scores,
section diagnostics, formatting feedback, role recommendations, and 3-stage learning roadmaps.
"""

from courses import get_recommended_courses, get_resource_for_skill
from nlp_engine import (
    compute_role_nlp_scores,
    extract_top_terms,
    generate_improvement_suggestions,
    match_resume_to_jd,
)
from skills_db import COURSE_CATALOG, JOB_ROLES

ATS_DISCLAIMER = (
    "Note: These scores are algorithmic estimates based on keyword coverage, section structure, "
    "TF-IDF textual similarity, and semantic similarity—not guaranteed scores from commercial ATS platforms."
)


def compute_ats_score(parsed_data):
    """Compute keyword coverage estimate as % of role ATS keywords detected."""
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    ats_keywords = set(role_data.get("ats_keywords", []))
    if not ats_keywords:
        return 0
    found = set(parsed_data["found_skills"]) & ats_keywords
    return min(int(round((len(found) / len(ats_keywords)) * 100)), 100)


def compute_skills_match_percentage(parsed_data):
    """Compute percentage of target role technical + soft skills present."""
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    required = set(role_data.get("technical_skills", [])) | set(role_data.get("soft_skills", []))
    if not required:
        return 0
    found = set(parsed_data["found_skills"]) & required
    return min(int(round((len(found) / len(required)) * 100)), 100)


def compute_section_scores(parsed_data):
    """Compute ATS compatibility scores per resume section."""
    sections = parsed_data["sections"]
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    tech_skills = set(role_data.get("technical_skills", []))
    found_skills = set(parsed_data["found_skills"])
    structure = parsed_data.get("structure", {})

    skills_content = sections.get("Skills", "").lower()
    if "Skills" in sections:
        skills_mentioned = sum(1 for s in tech_skills if s.lower() in skills_content)
        skills_score = min(int((skills_mentioned / max(len(tech_skills) * 0.4, 1)) * 100), 100)
        skills_score = max(skills_score, 45)
    else:
        skills_score = 25

    projects_content = sections.get("Projects", "").lower()
    if projects_content:
        proj_mentions = sum(1 for s in found_skills if s.lower() in projects_content)
        projects_score = min(int((proj_mentions / max(len(tech_skills) * 0.2, 1)) * 100), 100)
        projects_score = max(projects_score, 45)
    else:
        projects_score = 20

    exp_content = sections.get("Experience", "").lower()
    if exp_content:
        exp_mentions = sum(1 for s in found_skills if s.lower() in exp_content)
        experience_score = min(int((exp_mentions / max(len(tech_skills) * 0.2, 1)) * 100), 100)
        experience_score = max(experience_score, 40)
    else:
        experience_score = 20

    edu_content = sections.get("Education", "").strip()
    education_score = 85 if len(edu_content) >= 20 else (55 if edu_content else 25)

    total_mentions = sum(parsed_data["keyword_counts"].values())
    keyword_score = min(int((total_mentions / max(len(tech_skills), 1)) * 55), 100)
    keyword_score = max(keyword_score, 20)

    # Formatting score: sections + bullets + contact + length check
    fmt_points = 0
    fmt_points += min(len(sections) * 12, 60)
    if structure.get("bullet_count", 0) >= 3:
        fmt_points += 15
    if structure.get("has_email"):
        fmt_points += 10
    if 180 <= structure.get("word_count", 0) <= 1100:
        fmt_points += 15
    formatting_score = max(min(fmt_points, 100), 30)

    def status_label(score):
        if score >= 80:
            return "Strong"
        if score >= 60:
            return "Moderate"
        if score >= 40:
            return "Needs Improvement"
        return "Limited"

    def status_color(score):
        if score >= 80:
            return "green"
        if score >= 50:
            return "yellow"
        return "red"

    return [
        {"section": "Skills Section", "score": skills_score, "status": status_label(skills_score), "color": status_color(skills_score), "prefix": "+" if skills_score >= 60 else "-"},
        {"section": "Projects", "score": projects_score, "status": status_label(projects_score), "color": status_color(projects_score), "prefix": "+" if projects_score >= 70 else "-"},
        {"section": "Experience", "score": experience_score, "status": status_label(experience_score), "color": status_color(experience_score), "prefix": "+" if experience_score >= 70 else "-"},
        {"section": "Education", "score": education_score, "status": status_label(education_score), "color": status_color(education_score), "prefix": "+" if education_score >= 60 else "-"},
        {"section": "Keywords Density", "score": keyword_score, "status": status_label(keyword_score), "color": status_color(keyword_score), "prefix": "+" if keyword_score >= 60 else "-"},
        {"section": "Formatting", "score": formatting_score, "status": status_label(formatting_score), "color": status_color(formatting_score), "prefix": "+" if formatting_score >= 60 else "-"},
    ]


def compute_formatting_recommendations(parsed_data):
    """Generate concrete formatting and ATS readability recommendations."""
    sections = parsed_data.get("sections", {})
    structure = parsed_data.get("structure", {})
    recs = []

    missing_core = [s for s in ("Summary", "Skills", "Experience", "Projects", "Education") if s not in sections]
    if missing_core:
        recs.append(f"Add standard section headings for: {', '.join(missing_core)}.")

    if structure.get("bullet_count", 0) < 4:
        recs.append("Use concise bullet points (• or -) for experience and project achievements instead of dense paragraphs.")

    if not structure.get("has_email") or not structure.get("has_phone"):
        recs.append("Ensure plain-text email and phone number appear in the document body (avoid putting contact info only inside images).")

    if not structure.get("has_links"):
        recs.append("Add links to your GitHub, LinkedIn, or portfolio site.")

    wc = structure.get("word_count", 0)
    if wc < 180:
        recs.append(f"Expand resume detail (currently ~{wc} words; aim for 350–700 words).")
    elif wc > 1100:
        recs.append(f"Trim older details for readability (currently ~{wc} words; aim for 1–2 pages).")

    if structure.get("quantified_metrics_count", 0) < 2:
        recs.append("Quantify impact with numbers, percentages, or scale metrics in your project and work bullets.")

    if not recs:
        recs.append("Formatting and section structure look clean and ATS-friendly.")
    return recs


def compute_risk_assessment(ats_score):
    """Compute estimated ATS filtering risk based on keyword coverage."""
    rejection_pct = 100 - ats_score
    if rejection_pct <= 25:
        level = "Low"
        message = "Strong estimated keyword alignment with ATS criteria."
    elif rejection_pct <= 45:
        level = "Moderate"
        message = "Moderate estimated risk due to missing role-specific ATS keywords."
    else:
        level = "High"
        message = "High estimated risk of filtering out; add missing core keywords and demonstrate them in bullets."

    return {
        "rejection_pct": rejection_pct,
        "level": level,
        "message": message,
        "pointer_position": rejection_pct,
    }


def compute_keyword_density(parsed_data):
    """Compute keyword counts for top ATS keywords."""
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    ats_keywords = role_data.get("ats_keywords", [])
    keyword_counts = parsed_data["keyword_counts"]

    results = []
    for keyword in ats_keywords[:15]:
        count = keyword_counts.get(keyword, 0)
        results.append({
            "keyword": keyword,
            "count": count,
            "status": "Good" if count > 0 else "Missing",
            "color": "green" if count > 0 else "red",
            "bar_class": "good" if count > 0 else "bad",
        })

    results.sort(key=lambda x: (x["count"] == 0, x["keyword"]))
    missing_keywords = [r["keyword"] for r in results if r["count"] == 0]
    return results, missing_keywords[:8]


def compute_role_matches(parsed_data):
    """Compute keyword + NLP similarity scores against all job roles."""
    all_detected = set(parsed_data.get("all_detected_skills", parsed_data["found_skills"]))
    resume_text = parsed_data.get("raw_text", "")
    results = []

    for role_name, role_data in JOB_ROLES.items():
        ats_keywords = set(role_data.get("ats_keywords", []))
        if not ats_keywords:
            continue
        matched = all_detected & ats_keywords
        kw_score = min(int(round((len(matched) / len(ats_keywords)) * 100)), 100)
        nlp_scores = compute_role_nlp_scores(resume_text, role_name)

        # Combined fit score (60% keyword coverage + 20% TF-IDF + 20% semantic)
        combined = int(
            round(0.60 * kw_score + 0.20 * nlp_scores["tfidf_similarity"] + 0.20 * nlp_scores["semantic_similarity"])
        )

        icon = "✔" if kw_score >= 70 else ("⚠" if kw_score >= 45 else "✖")
        results.append({
            "role": role_name,
            "score": kw_score,
            "combined_fit_score": combined,
            "tfidf_similarity": nlp_scores["tfidf_similarity"],
            "semantic_similarity": nlp_scores["semantic_similarity"],
            "matched_count": len(matched),
            "total_keywords": len(ats_keywords),
            "icon": icon,
        })

    results.sort(key=lambda x: (x["combined_fit_score"], x["score"]), reverse=True)
    return results


def compute_ats_simulator(ats_score, missing_keywords):
    """Estimate potential keyword coverage gain if top missing keywords are added."""
    top_missing = missing_keywords[:3]
    simulated_boost = min(len(top_missing) * 5, 20)
    simulated_score = min(ats_score + simulated_boost, 98)
    keywords_text = " + ".join(top_missing) if top_missing else "N/A"
    return {
        "original_score": ats_score,
        "simulated_score": simulated_score,
        "keywords_added": keywords_text,
        "insight": (
            f"Incorporating {keywords_text} naturally inside your Skills and Projects sections "
            "could raise your estimated ATS keyword coverage."
            if top_missing
            else "Your resume already covers the top tracked ATS keywords for this role."
        ),
    }


def compute_skill_comparison(parsed_data):
    """Compute skill breakdown comparing resume against role requirements and industry benchmarks."""
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    industry_avg = role_data.get("industry_avg", {"technical": 75, "soft": 70, "projects": 72})

    tech_skills = set(role_data.get("technical_skills", []))
    soft_skills = set(role_data.get("soft_skills", []))
    found_tech = set(parsed_data["found_technical"])
    found_soft = set(parsed_data["found_soft"])

    tech_score = int(round((len(found_tech) / max(len(tech_skills), 1)) * 100))
    soft_score = int(round((len(found_soft) / max(len(soft_skills), 1)) * 100))

    sections = parsed_data["sections"]
    if "Projects" in sections and sections["Projects"]:
        projects_content = sections["Projects"].lower()
        proj_skills = sum(1 for s in found_tech if s.lower() in projects_content)
        projects_score = min(int((proj_skills / max(len(tech_skills) * 0.15, 1)) * 100), 100)
        projects_score = max(projects_score, 40)
    else:
        projects_score = 25

    strengths_list = []
    weaknesses_list = []

    if found_tech:
        strengths_list.append(f"Technical skills detected: {', '.join(sorted(found_tech)[:5])}")
    if tech_score >= industry_avg["technical"]:
        strengths_list.append("Above benchmark technical skill coverage")
    else:
        weaknesses_list.append(f"Technical coverage ({tech_score}%) below role benchmark ({industry_avg['technical']}%)")

    if found_soft and soft_score >= 40:
        strengths_list.append(f"Soft skills highlighted: {', '.join(sorted(found_soft)[:3])}")
    else:
        weaknesses_list.append("Few soft skills explicitly demonstrated")

    if "Projects" in sections:
        strengths_list.append("Dedicated Projects section present")
    else:
        weaknesses_list.append("Missing dedicated Projects section")

    missing_areas = parsed_data["missing_technical"][:3]
    if missing_areas:
        weaknesses_list.append(f"Key missing technical skills: {', '.join(missing_areas)}")

    profile = parsed_data["job_role"] if tech_score >= 40 else f"Aspiring {parsed_data['job_role']}"

    return {
        "technical": {"resume": tech_score, "industry": industry_avg["technical"]},
        "soft": {"resume": soft_score, "industry": industry_avg["soft"]},
        "projects": {"resume": projects_score, "industry": industry_avg["projects"]},
        "profile": profile,
        "experience_level": parsed_data["experience_level"],
        "strengths": "; ".join(strengths_list[:3]) if strengths_list else "Foundational profile detected",
        "weaknesses": "; ".join(weaknesses_list[:3]) if weaknesses_list else "No major gaps detected",
        "strengths_list": strengths_list,
        "weaknesses_list": weaknesses_list,
    }


def compute_recommended_role(parsed_data, role_matches):
    """Determine best-fit role with explicit match reasoning and clearly labeled sample profiles."""
    if not role_matches:
        return None

    best_role = role_matches[0]
    role_name = best_role["role"]
    role_data = JOB_ROLES.get(role_name, {})

    all_detected = set(parsed_data.get("all_detected_skills", parsed_data["found_skills"]))
    tech_skills = set(role_data.get("technical_skills", []))
    ats_keywords = set(role_data.get("ats_keywords", []))

    matched_tech = sorted(all_detected & tech_skills)
    missing_from_ats = sorted(ats_keywords - all_detected)

    reasons = [
        f"Matched {best_role['matched_count']} of {best_role['total_keywords']} core ATS keywords ({best_role['score']}% keyword coverage).",
        f"TF-IDF textual similarity to {role_name} profile: {best_role['tfidf_similarity']}%; semantic similarity: {best_role['semantic_similarity']}%.",
    ]
    if matched_tech:
        reasons.append(f"Demonstrated technical skills: {', '.join(matched_tech[:6])}.")
    if "Projects" in parsed_data["sections"]:
        reasons.append("Includes practical project experience supporting applied role readiness.")
    if "Experience" in parsed_data["sections"]:
        reasons.append("Includes prior work or internship experience.")

    return {
        "role": role_name,
        "description": role_data.get("description", ""),
        "score": best_role["score"],
        "combined_fit_score": best_role["combined_fit_score"],
        "tfidf_similarity": best_role["tfidf_similarity"],
        "semantic_similarity": best_role["semantic_similarity"],
        "reasons": reasons[:5],
        "matched_skills": matched_tech[:10],
        "missing_tags": missing_from_ats[:8],
        "sample_jobs": role_data.get("sample_jobs", []),
        "sample_data_notice": (
            "Sample role profiles below are static illustrative examples, not live job vacancies. "
            "Use the search buttons to look up live openings on job boards."
        ),
        "all_matches": role_matches,
    }


def compute_learning_roadmap(parsed_data, jd_missing_skills=None):
    """
    Generate a personalized 3-stage learning roadmap (Beginner, Intermediate, Advanced)
    with learning resources and course links for every stage.
    """
    found_skills = set(parsed_data["found_skills"])
    missing_technical = list(parsed_data["missing_technical"])
    missing_soft = list(parsed_data["missing_soft"])
    keyword_counts = parsed_data["keyword_counts"]

    # Merge JD missing skills first for personalization
    prioritized_missing = []
    for s in (jd_missing_skills or []) + missing_technical:
        if s not in prioritized_missing:
            prioritized_missing.append(s)

    def skill_level(skill):
        if skill in COURSE_CATALOG:
            return COURSE_CATALOG[skill].get("level", "intermediate")
        return "intermediate"

    def skill_progress(skill):
        count = keyword_counts.get(skill, 0)
        if count >= 4:
            return 90
        if count >= 2:
            return 70
        if count == 1:
            return 45
        return 0

    beginner_items = []
    intermediate_items = []
    advanced_items = []

    # Include up to 2 strong existing skills in Beginner/Foundations for context
    role_data = JOB_ROLES.get(parsed_data["job_role"], {})
    role_tech = set(role_data.get("technical_skills", []))
    strong_found = [s for s in sorted(found_skills & role_tech) if keyword_counts.get(s, 0) >= 2][:2]
    for s in strong_found:
        res = get_resource_for_skill(s)
        beginner_items.append({
            "skill": s,
            "status": "done",
            "progress": skill_progress(s),
            "stage": "Beginner",
            "resource_title": res["title"],
            "platform": res["platform"],
            "url": res["url"],
            "docs_url": res.get("docs_url", res["url"]),
        })

    # Bucket missing skills by difficulty level
    for s in prioritized_missing[:12]:
        lvl = skill_level(s)
        res = get_resource_for_skill(s)
        item = {
            "skill": s,
            "status": "pending",
            "progress": skill_progress(s),
            "stage": lvl.capitalize(),
            "resource_title": res["title"],
            "platform": res["platform"],
            "url": res["url"],
            "docs_url": res.get("docs_url", res["url"]),
        }
        if lvl == "beginner" and len(beginner_items) < 4:
            beginner_items.append(item)
        elif lvl == "advanced" and len(advanced_items) < 4:
            advanced_items.append(item)
        elif len(intermediate_items) < 4:
            intermediate_items.append(item)
        elif len(advanced_items) < 4:
            advanced_items.append(item)

    if not beginner_items:
        for s in prioritized_missing[:2]:
            res = get_resource_for_skill(s)
            beginner_items.append({
                "skill": s, "status": "pending", "progress": 0, "stage": "Beginner",
                "resource_title": res["title"], "platform": res["platform"],
                "url": res["url"], "docs_url": res.get("docs_url", res["url"]),
            })

    if not intermediate_items:
        for s in missing_soft[:2]:
            res = get_resource_for_skill(s)
            intermediate_items.append({
                "skill": s, "status": "pending", "progress": 10, "stage": "Intermediate",
                "resource_title": res["title"], "platform": res["platform"],
                "url": res["url"], "docs_url": res.get("docs_url", res["url"]),
            })

    if not advanced_items:
        advanced_items.append({
            "skill": f"End-to-End {parsed_data['job_role']} Portfolio Project",
            "status": "pending",
            "progress": 0,
            "stage": "Advanced",
            "resource_title": "Build & Deploy Capstone with Tests and CI/CD",
            "platform": "GitHub Guide",
            "url": "https://docs.github.com/en/get-started",
            "docs_url": "https://docs.github.com/en/actions",
        })

    def avg_prog(items):
        return int(round(sum(i["progress"] for i in items) / max(len(items), 1)))

    stage_beginner = {
        "stage": "Beginner",
        "title": "Stage 1: Beginner",
        "subtitle": "Foundations & Core Tools",
        "items": beginner_items,
        "overall_progress": avg_prog(beginner_items),
    }
    stage_intermediate = {
        "stage": "Intermediate",
        "title": "Stage 2: Intermediate",
        "subtitle": "Role Frameworks & Applied Skills",
        "items": intermediate_items,
        "overall_progress": avg_prog(intermediate_items),
    }
    stage_advanced = {
        "stage": "Advanced",
        "title": "Stage 3: Advanced",
        "subtitle": "Production, Scaling & Capstone",
        "items": advanced_items,
        "overall_progress": avg_prog(advanced_items),
    }

    return {
        "beginner": stage_beginner,
        "intermediate": stage_intermediate,
        "advanced": stage_advanced,
        # Preserve backward-compatible keys
        "phase_1": stage_beginner,
        "phase_2": stage_intermediate,
        "phase_3": stage_advanced,
    }


def generate_ai_insight(parsed_data, ats_score, nlp_scores, jd_match):
    """Generate a clear, honest summary insight combining ATS and NLP metrics."""
    missing = parsed_data["missing_technical"][:3]
    if jd_match and jd_match.get("has_job_description"):
        jd_score = jd_match["overall_match_score"]
        jd_missing = ", ".join(jd_match.get("missing_skills", [])[:3]) or "tailored domain phrasing"
        return (
            f"Estimated ATS keyword coverage is {ats_score}% and job description match is {jd_score}% "
            f"(TF-IDF: {jd_match['tfidf_similarity']}%, Semantic: {jd_match['semantic_similarity']}%). "
            f"Focus on demonstrating {jd_missing} in your project and experience bullets."
        )

    if ats_score >= 75:
        return (
            f"Strong estimated keyword alignment ({ats_score}%) with {nlp_scores['semantic_similarity']}% semantic fit. "
            f"Strengthening {', '.join(missing[:2]) or 'quantified impact metrics'} will make your profile even more competitive."
        )
    if ats_score >= 50:
        return (
            f"Moderate estimated keyword alignment ({ats_score}%). Adding {', '.join(missing[:2]) or 'core role tools'} "
            "and quantifying project results will significantly improve match quality."
        )
    return (
        f"Low estimated keyword alignment ({ats_score}%). Prioritize building hands-on experience with "
        f"{', '.join(missing[:3]) or 'core role skills'} and adding structured Skills/Projects sections."
    )


def run_full_analysis(parsed_data, job_description=""):
    """Run the complete NLP, ML, ATS, and recommendation pipeline."""
    ats_score = compute_ats_score(parsed_data)
    skills_match_pct = compute_skills_match_percentage(parsed_data)
    section_scores = compute_section_scores(parsed_data)
    formatting_recs = compute_formatting_recommendations(parsed_data)
    risk = compute_risk_assessment(ats_score)
    keyword_density, missing_keywords = compute_keyword_density(parsed_data)
    nlp_scores = compute_role_nlp_scores(parsed_data["raw_text"], parsed_data["job_role"])
    nlp_scores["top_resume_terms"] = extract_top_terms(parsed_data["raw_text"], top_n=10)

    jd_match = match_resume_to_jd(parsed_data, job_description)
    jd_missing = jd_match.get("missing_skills", []) if jd_match.get("has_job_description") else []

    role_matches = compute_role_matches(parsed_data)
    simulator = compute_ats_simulator(ats_score, missing_keywords)
    skill_comparison = compute_skill_comparison(parsed_data)
    recommended_role = compute_recommended_role(parsed_data, role_matches)
    roadmap = compute_learning_roadmap(parsed_data, jd_missing_skills=jd_missing)
    courses = get_recommended_courses(parsed_data, jd_missing_skills=jd_missing)
    suggestions = generate_improvement_suggestions(parsed_data, jd_match=jd_match)
    insight = generate_ai_insight(parsed_data, ats_score, nlp_scores, jd_match)

    return {
        "ats_score": ats_score,
        "skills_match_percentage": skills_match_pct,
        "ats_disclaimer": ATS_DISCLAIMER,
        "nlp_scores": nlp_scores,
        "jd_match": jd_match,
        "section_scores": section_scores,
        "formatting_recommendations": formatting_recs,
        "risk_assessment": risk,
        "keyword_density": keyword_density,
        "missing_keywords": missing_keywords,
        "role_matches": role_matches,
        "simulator": simulator,
        "skill_comparison": skill_comparison,
        "recommended_role": recommended_role,
        "learning_roadmap": roadmap,
        "courses": courses,
        "improvement_suggestions": suggestions,
        "ai_insight": insight,
        "parsed_data": {
            "raw_text": parsed_data["raw_text"],
            "found_skills": parsed_data["found_skills"],
            "missing_skills": parsed_data["missing_skills"],
            "found_technical": parsed_data["found_technical"],
            "found_soft": parsed_data["found_soft"],
            "missing_technical": parsed_data["missing_technical"],
            "missing_soft": parsed_data["missing_soft"],
            "extra_skills": parsed_data.get("extra_skills", []),
            "all_detected_skills": parsed_data.get("all_detected_skills", parsed_data["found_skills"]),
            "keyword_counts": parsed_data.get("keyword_counts", {}),
            "skill_context": parsed_data.get("skill_context", {}),
            "structure": parsed_data.get("structure", {}),
            "experience_level": parsed_data["experience_level"],
            "job_role": parsed_data["job_role"],
            "sections_detected": list(parsed_data["sections"].keys()),
            "sections": parsed_data["sections"],
        },
    }
