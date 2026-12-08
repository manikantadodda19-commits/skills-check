"""
NLP & Machine Learning Engine — Genuine text vectorization, cosine similarity,
semantic similarity (SentenceTransformer / HF API with LSA fallback), JD matching,
and context-aware improvement suggestions.
"""

import json
import os
import re
from functools import lru_cache

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resume_parser import _find_skill_matches_in_text, normalize_text
from skills_db import JOB_ROLES, SKILL_ALIASES, get_all_known_skills

_LOCAL_MODEL = None
_LOCAL_MODEL_TRIED = False


def _expand_synonyms_for_nlp(text):
    """
    Append canonical skill names next to recognized aliases/abbreviations so
    statistical & LSA models bridge vocabulary gaps (e.g., 'k8s' <-> 'kubernetes').
    """
    normalized = normalize_text(text or "")
    extra_tokens = []
    for alias, canonical in SKILL_ALIASES.items():
        if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", normalized):
            extra_tokens.append(canonical.lower())
    if extra_tokens:
        return normalized + " " + " ".join(extra_tokens)
    return normalized


@lru_cache(maxsize=1)
def _get_domain_corpus():
    """Build a domain reference corpus from all role profiles for LSA semantic space."""
    docs = []
    for role_name, data in JOB_ROLES.items():
        doc = " ".join(
            [role_name, data.get("description", "")]
            + data.get("technical_skills", [])
            + data.get("soft_skills", [])
            + data.get("ats_keywords", [])
        )
        docs.append(_expand_synonyms_for_nlp(doc))
    return tuple(docs)


def compute_tfidf_similarity(text_a, text_b):
    """
    Compute TF-IDF (1-2 gram) cosine similarity between two texts.
    Returns float in [0.0, 100.0].
    """
    a = normalize_text(text_a or "")
    b = normalize_text(text_b or "")
    if not a or not b:
        return 0.0

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    try:
        matrix = vectorizer.fit_transform([a, b])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(max(0.0, min(sim * 100.0, 100.0)), 1)
    except ValueError:
        return 0.0


def _try_local_sentence_transformer(text_a, text_b):
    """Attempt local SentenceTransformer only if explicitly enabled and installed."""
    global _LOCAL_MODEL, _LOCAL_MODEL_TRIED

    if os.environ.get("ENABLE_LOCAL_SEMANTIC_MODEL", "false").lower() != "true":
        return None

    if not _LOCAL_MODEL_TRIED:
        _LOCAL_MODEL_TRIED = True
        try:
            from sentence_transformers import SentenceTransformer

            model_name = os.environ.get("SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2")
            _LOCAL_MODEL = SentenceTransformer(model_name)
        except Exception:
            _LOCAL_MODEL = None

    if _LOCAL_MODEL is None:
        return None

    try:
        embeddings = _LOCAL_MODEL.encode([text_a[:4000], text_b[:4000]])
        sim = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])
        model_name = os.environ.get("SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2")
        return {
            "score": round(max(0.0, min(sim * 100.0, 100.0)), 1),
            "method": f"SentenceTransformer ({model_name})",
            "is_neural_model": True,
        }
    except Exception:
        return None


def _try_hf_inference_embeddings(text_a, text_b):
    """Attempt serverless semantic similarity via Hugging Face Inference API if token is set."""
    hf_token = (os.environ.get("HF_API_TOKEN") or "").strip()
    if not hf_token:
        return None

    import requests

    model_id = os.environ.get(
        "SENTENCE_TRANSFORMER_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    if "/" not in model_id:
        model_id = f"sentence-transformers/{model_id}"

    url = f"https://router.huggingface.co/hf-inference/models/{model_id}/pipeline/feature-extraction"
    headers = {"Authorization": f"Bearer {hf_token}"}

    try:
        resp = requests.post(
            url,
            headers=headers,
            json={"inputs": [text_a[:2500], text_b[:2500]]},
            timeout=5,
        )
        if resp.status_code != 200:
            return None
        vectors = resp.json()
        if not isinstance(vectors, list) or len(vectors) != 2:
            return None

        v1 = np.array(vectors[0], dtype=float)
        v2 = np.array(vectors[1], dtype=float)
        if v1.ndim > 1:
            v1 = v1.mean(axis=0)
        if v2.ndim > 1:
            v2 = v2.mean(axis=0)
        denom = np.linalg.norm(v1) * np.linalg.norm(v2)
        if denom == 0:
            return None
        sim = float(np.dot(v1, v2) / denom)
        return {
            "score": round(max(0.0, min(sim * 100.0, 100.0)), 1),
            "method": f"HuggingFace Inference API ({model_id})",
            "is_neural_model": True,
        }
    except Exception:
        return None


def compute_semantic_similarity(text_a, text_b):
    """
    Compute semantic similarity between two texts:
    1. Optional local SentenceTransformer (when ENABLE_LOCAL_SEMANTIC_MODEL=true)
    2. Optional HuggingFace Inference API (when HF_API_TOKEN is set)
    3. Built-in fallback: Synonym-Expanded TF-IDF + TruncatedSVD (LSA) cosine similarity.
    """
    a = (text_a or "").strip()
    b = (text_b or "").strip()
    if not a or not b:
        return {
            "score": 0.0,
            "method": "TF-IDF + LSA Semantic Fallback",
            "is_neural_model": False,
        }

    local_res = _try_local_sentence_transformer(a, b)
    if local_res is not None:
        return local_res

    hf_res = _try_hf_inference_embeddings(a, b)
    if hf_res is not None:
        return hf_res

    # Reliable zero-download fallback: LSA in concept space with synonym expansion
    corpus = list(_get_domain_corpus())
    exp_a = _expand_synonyms_for_nlp(a)
    exp_b = _expand_synonyms_for_nlp(b)
    docs = corpus + [exp_a, exp_b]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    try:
        tfidf_matrix = vectorizer.fit_transform(docs)
        n_components = min(5, tfidf_matrix.shape[0] - 1, tfidf_matrix.shape[1] - 1)
        if n_components >= 2:
            svd = TruncatedSVD(n_components=n_components, random_state=42)
            lsa_matrix = svd.fit_transform(tfidf_matrix)
            sim = float(cosine_similarity(lsa_matrix[-2:-1], lsa_matrix[-1:])[0][0])
        else:
            sim = float(cosine_similarity(tfidf_matrix[-2:-1], tfidf_matrix[-1:])[0][0])

        # Clamp negative cosines from low-dimensional SVD to 0
        score = round(max(0.0, min(sim * 100.0, 100.0)), 1)
    except ValueError:
        score = 0.0

    return {
        "score": score,
        "method": "TF-IDF + LSA Semantic Fallback (Synonym-Expanded)",
        "is_neural_model": False,
    }


def extract_top_terms(text, top_n=12):
    """Extract top NLP terms from a document using TF-IDF weighting."""
    cleaned = normalize_text(text or "")
    if not cleaned:
        return []
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=200,
    )
    try:
        matrix = vectorizer.fit_transform([cleaned])
        feature_names = vectorizer.get_feature_names_out()
        scores = matrix.toarray()[0]
        ranked = sorted(
            zip(feature_names, scores), key=lambda item: item[1], reverse=True
        )
        return [
            {"term": term, "weight": round(float(score), 3)}
            for term, score in ranked[:top_n]
            if len(term) > 2
        ]
    except ValueError:
        return []


def build_role_reference_text(job_role):
    """Construct a representative reference text for a target job role."""
    role_data = JOB_ROLES.get(job_role, {})
    if not role_data:
        return job_role
    parts = [
        job_role,
        role_data.get("description", ""),
        "Technical skills: " + ", ".join(role_data.get("technical_skills", [])),
        "ATS keywords: " + ", ".join(role_data.get("ats_keywords", [])),
        "Soft skills: " + ", ".join(role_data.get("soft_skills", [])),
    ]
    return "\n".join(parts)


def compute_role_nlp_scores(resume_text, job_role):
    """Compute TF-IDF textual similarity and semantic similarity against a target role profile."""
    ref_text = build_role_reference_text(job_role)
    tfidf_sim = compute_tfidf_similarity(resume_text, ref_text)
    semantic_res = compute_semantic_similarity(resume_text, ref_text)
    return {
        "tfidf_similarity": tfidf_sim,
        "semantic_similarity": semantic_res["score"],
        "semantic_method": semantic_res["method"],
        "is_neural_model": semantic_res["is_neural_model"],
    }


def match_resume_to_jd(parsed_data, job_description_text):
    """
    Compare a parsed resume against a user-supplied job description.
    Clearly separates:
      - skill_coverage (% of skills extracted from JD found in resume)
      - tfidf_similarity (TF-IDF cosine similarity)
      - semantic_similarity (SentenceTransformer / HF / LSA fallback)
      - overall_match_score (weighted composite score)
    """
    jd_text = (job_description_text or "").strip()
    if not jd_text:
        return {"has_job_description": False}

    resume_text = parsed_data.get("raw_text", "")
    resume_skills = set(parsed_data.get("all_detected_skills", parsed_data.get("found_skills", [])))

    all_known = get_all_known_skills()
    jd_norm = normalize_text(jd_text)
    jd_skills, _ = _find_skill_matches_in_text(jd_norm, all_known)

    matched_skills = sorted(jd_skills & resume_skills)
    missing_skills = sorted(jd_skills - resume_skills)

    # Also extract top JD n-gram terms not in skill catalog
    jd_top_terms = [item["term"] for item in extract_top_terms(jd_text, top_n=18)]
    resume_norm = normalize_text(resume_text)
    matched_terms = [t for t in jd_top_terms if t in resume_norm]
    missing_terms = [t for t in jd_top_terms if t not in resume_norm]

    if jd_skills:
        skill_coverage = round((len(matched_skills) / len(jd_skills)) * 100.0, 1)
    else:
        skill_coverage = round(
            (len(matched_terms) / max(len(jd_top_terms), 1)) * 100.0, 1
        )

    tfidf_sim = compute_tfidf_similarity(resume_text, jd_text)
    semantic_res = compute_semantic_similarity(resume_text, jd_text)
    semantic_sim = semantic_res["score"]

    # Transparent composite match score: 45% skill coverage + 30% TF-IDF + 25% semantic
    overall = round(0.45 * skill_coverage + 0.30 * tfidf_sim + 0.25 * semantic_sim)
    overall = int(max(0, min(overall, 100)))

    if overall >= 75:
        verdict = "Strong Job Match"
    elif overall >= 50:
        verdict = "Moderate Job Match"
    else:
        verdict = "Low Job Match"

    jd_suggestions = []
    if missing_skills:
        jd_suggestions.append(
            f"Add or demonstrate missing job-specific skills: {', '.join(missing_skills[:6])}."
        )
    if missing_terms:
        jd_suggestions.append(
            f"Align resume phrasing with JD terminology such as: {', '.join(missing_terms[:5])}."
        )
    if tfidf_sim < 35:
        jd_suggestions.append(
            "Tailor your Summary and Experience bullets to mirror the exact responsibilities described in the job posting."
        )
    if not jd_suggestions:
        jd_suggestions.append(
            "Your resume aligns closely with this job description. Emphasize measurable outcomes in your top bullets."
        )

    return {
        "has_job_description": True,
        "jd_preview": jd_text[:300] + ("..." if len(jd_text) > 300 else ""),
        "jd_word_count": len(jd_text.split()),
        "overall_match_score": overall,
        "verdict": verdict,
        "skill_coverage": skill_coverage,
        "tfidf_similarity": tfidf_sim,
        "semantic_similarity": semantic_sim,
        "semantic_method": semantic_res["method"],
        "is_neural_model": semantic_res["is_neural_model"],
        "scoring_formula": "45% JD Skill Coverage + 30% TF-IDF Cosine Similarity + 25% Semantic Similarity",
        "jd_skills_detected": sorted(jd_skills),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "matched_jd_terms": matched_terms[:10],
        "missing_jd_terms": missing_terms[:10],
        "suggestions": jd_suggestions,
    }


def _try_llm_suggestions(parsed_data, jd_match):
    """
    Optionally enrich improvement suggestions using OpenAI or Gemini API via env vars.
    Never hardcodes keys; fails silently to deterministic NLP suggestions.
    """
    openai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    gemini_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not openai_key and not gemini_key:
        return None

    import requests

    role = parsed_data.get("job_role", "Target Role")
    found = ", ".join(parsed_data.get("found_technical", [])[:12])
    missing = ", ".join(parsed_data.get("missing_technical", [])[:8])
    sections = ", ".join(parsed_data.get("sections", {}).keys()) or "None detected"
    jd_missing = ", ".join((jd_match or {}).get("missing_skills", [])[:6])

    prompt = (
        f"You are a technical resume reviewer. Target role: {role}. "
        f"Detected sections: {sections}. Found skills: {found}. "
        f"Missing role skills: {missing}. Missing JD skills: {jd_missing or 'N/A'}. "
        "Provide exactly 4 concise, actionable bullet-point improvements as a JSON array of strings."
    )

    try:
        if openai_key:
            model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.4,
                    "max_tokens": 350,
                },
                timeout=6,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content[content.find("["):content.rfind("]") + 1])
                if isinstance(parsed, list) and parsed:
                    return {"provider": f"OpenAI ({model})", "items": [str(x) for x in parsed[:5]]}

        if gemini_key:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=6,
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(text[text.find("["):text.rfind("]") + 1])
                if isinstance(parsed, list) and parsed:
                    return {"provider": "Google Gemini", "items": [str(x) for x in parsed[:5]]}
    except Exception:
        return None

    return None


def generate_improvement_suggestions(parsed_data, jd_match=None):
    """
    Generate structured, actionable resume improvement suggestions across:
      - section_improvements
      - missing_skill_recommendations
      - project_suggestions
      - content_weaknesses
      - optional llm_enhanced_tips (if OPENAI_API_KEY / GEMINI_API_KEY configured)
    """
    sections = parsed_data.get("sections", {})
    structure = parsed_data.get("structure", {})
    job_role = parsed_data.get("job_role", "Software Engineer")
    found_tech = parsed_data.get("found_technical", [])
    missing_tech = parsed_data.get("missing_technical", [])
    skill_context = parsed_data.get("skill_context", {})

    section_improvements = []
    content_weaknesses = []

    if "Summary" not in sections:
        section_improvements.append(
            f"Add a 2–3 line Professional Summary at the top highlighting your {job_role} focus and core stack ({', '.join(found_tech[:3]) or 'key technologies'})."
        )
    if "Skills" not in sections:
        section_improvements.append(
            "Create a dedicated Technical Skills section grouped by Languages, Frameworks, Cloud/DevOps, and Databases for fast ATS parsing."
        )
    if "Experience" not in sections:
        section_improvements.append(
            "Include an Experience or Internship section detailing real-world engineering tasks, collaboration, and delivery outcomes."
        )
    if "Projects" not in sections:
        section_improvements.append(
            "Add 2–3 technical Projects with architecture details, tools used, and measurable results."
        )
    if "Certifications" not in sections:
        section_improvements.append(
            f"Consider adding relevant certifications (e.g., AWS, TensorFlow, or Coursera specializations) to strengthen {job_role} credibility."
        )

    word_count = structure.get("word_count", 0)
    if word_count < 180:
        content_weaknesses.append(
            f"Resume text is brief ({word_count} words). Expand project and experience bullet points to 350–650 words for stronger context."
        )
    elif word_count > 1100:
        content_weaknesses.append(
            f"Resume is lengthy ({word_count} words). Condense older or repetitive bullets to keep it crisp (1–2 pages)."
        )

    if structure.get("quantified_metrics_count", 0) < 2:
        content_weaknesses.append(
            "Few quantified achievements detected. Add numbers, percentages, latency reductions, or dataset sizes (e.g., 'Reduced API latency by 35%')."
        )

    if len(structure.get("action_verbs_found", [])) < 4:
        content_weaknesses.append(
            "Start bullets with strong action verbs such as Architected, Automated, Built, Deployed, Optimized, or Evaluated."
        )

    if not structure.get("has_links"):
        content_weaknesses.append(
            "Include clickable GitHub, LinkedIn, or portfolio links so recruiters can inspect your code and deployed work."
        )

    # Skills listed only in Skills section but not demonstrated in Projects/Experience
    unbacked_skills = [
        skill
        for skill in found_tech
        if skill_context.get(skill) == ["Skills"]
    ]
    if unbacked_skills:
        content_weaknesses.append(
            f"These skills appear in your Skills list without project/experience evidence: {', '.join(unbacked_skills[:4])}. Mention them inside project or work bullets."
        )

    # Prioritized missing skills (merge JD missing skills if JD was provided)
    jd_missing = (jd_match or {}).get("missing_skills", [])
    priority_missing = []
    for s in jd_missing + missing_tech:
        if s not in priority_missing:
            priority_missing.append(s)

    missing_skill_recs = []
    for skill in priority_missing[:5]:
        missing_skill_recs.append(
            f"Learn and showcase '{skill}' in a hands-on project or work bullet relevant to {job_role}."
        )

    # Concrete project description upgrade suggestions
    anchor_skill = found_tech[0] if found_tech else "Python"
    target_gap_1 = priority_missing[0] if len(priority_missing) > 0 else "Docker"
    target_gap_2 = priority_missing[1] if len(priority_missing) > 1 else "REST API"

    project_suggestions = [
        f"Upgrade a project bullet using Problem → Action → Impact format: 'Built a {job_role} service using {anchor_skill} and {target_gap_2}, improving processing throughput by 30% with automated unit tests.'",
        f"Build a portfolio project integrating {target_gap_1} and deploy it with CI/CD + README architecture diagrams to address top skill gaps.",
    ]

    llm_tips = _try_llm_suggestions(parsed_data, jd_match)

    return {
        "section_improvements": section_improvements,
        "missing_skill_recommendations": missing_skill_recs,
        "project_suggestions": project_suggestions,
        "content_weaknesses": content_weaknesses,
        "llm_enhanced": llm_tips,
        "generation_mode": (
            f"NLP Analysis + {llm_tips['provider']}"
            if llm_tips
            else "NLP & Rule-Based Context Analysis"
        ),
    }
