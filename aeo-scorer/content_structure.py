"""Analyze crawled markdown for AEO-friendly content structure."""

import re


def analyze_structure(markdown):
    """Score content structure 0-100 from crawled markdown."""
    paragraphs = [p.strip() for p in markdown.split("\n\n") if p.strip()]
    headings = re.findall(r"^#{1,6}\s+.+", markdown, re.MULTILINE)
    lists = re.findall(r"^[\-\*\d]+[\.\)]\s+", markdown, re.MULTILINE)
    tables = re.findall(r"\|.+\|", markdown)

    # Average paragraph length (words)
    para_lengths = [len(p.split()) for p in paragraphs if not p.startswith("#")]
    avg_para_len = sum(para_lengths) / max(len(para_lengths), 1)

    # Check if answers appear early in sections (first 50 words after heading)
    sections = re.split(r"^#{1,6}\s+.+", markdown, flags=re.MULTILINE)
    early_answer_count = 0
    for section in sections[1:]:  # skip content before first heading
        words = section.strip().split()[:50]
        text = " ".join(words).lower()
        # Heuristic: section starts with a direct statement (not a question)
        if words and not text.endswith("?"):
            early_answer_count += 1

    total_sections = max(len(sections) - 1, 1)
    early_answer_ratio = early_answer_count / total_sections

    # Heading quality: descriptive (>3 words) is better
    good_headings = [h for h in headings if len(h.split()) >= 3]
    heading_quality = len(good_headings) / max(len(headings), 1)

    # Scoring
    score = 0
    # Paragraph size: ideal 40-80 words (+30)
    if 40 <= avg_para_len <= 80:
        score += 30
    elif 20 <= avg_para_len <= 120:
        score += 15

    # Headings present (+20)
    score += min(20, len(headings) * 3)

    # Heading quality (+15)
    score += int(heading_quality * 15)

    # Lists/tables used (+15)
    score += min(15, (len(lists) + len(tables)) * 2)

    # Early answers (+20)
    score += int(early_answer_ratio * 20)

    score = max(0, min(100, score))
    return {
        "score": score,
        "details": {
            "avg_paragraph_words": round(avg_para_len, 1),
            "heading_count": len(headings),
            "heading_quality_ratio": round(heading_quality, 2),
            "list_count": len(lists),
            "table_count": len(tables),
            "early_answer_ratio": round(early_answer_ratio, 2),
        },
    }
