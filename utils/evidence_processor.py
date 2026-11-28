
import re


# ============================================================
# 1. INDICATOR DEFINITIONS
# ============================================================

INDICATORS = {
    "UR": [
        "unemployment rate",
        "unemployment",
        "ur"
    ],
    "LFPR": [
        "labour force participation rate",
        "labor force participation rate",
        "labour force participation",
        "labor force participation",
        "lfpr"
    ],
    "WPR": [
        "worker population ratio",
        "wpr"
    ]
}


# ============================================================
# 2. TEXT NORMALIZATION
# ============================================================

def normalize_text(text):
    text = str(text).lower()
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    return re.sub(r"\s+", " ", text).strip()


# ============================================================
# 3. INDICATOR DETECTION
# ============================================================

def detect_indicators(text):
    text = normalize_text(text)
    detected = []

    for indicator, keywords in INDICATORS.items():
        for keyword in keywords:

            if keyword in ("ur", "lfpr", "wpr"):
                if re.search(rf"\b{keyword}\b", text):
                    detected.append(indicator)
                    break

            elif keyword in text:
                detected.append(indicator)
                break

    return detected


# ============================================================
# 4. SURVEY YEAR EXTRACTION
# ============================================================

def extract_years(text):
    pattern = (
        r"\b(20\d{2})\s*[-/]\s*"
        r"(?:20)?(\d{2})\b"
    )

    matches = re.findall(pattern, str(text))
    years = []

    for start_year, end_year in matches:
        year = f"{start_year}-{end_year}"

        if year not in years:
            years.append(year)

    return years


# ============================================================
# 5. GEOGRAPHY DETECTION
# ============================================================

def detect_geographies(text):
    text = normalize_text(text)
    detected = []

    if (
        "all-india" in text
        or "all india" in text
        or "rural+urban" in text
        or "rural + urban" in text
        or "rural-urban" in text
    ):
        detected.append("All India")

    if re.search(r"\brural\b", text):
        detected.append("Rural")

    if re.search(r"\burban\b", text):
        detected.append("Urban")

    if re.search(r"\bindia\b", text) and "All India" not in detected:
        detected.append("India")

    return detected


def detect_geography(text):
    geographies = detect_geographies(text)
    return geographies[0] if geographies else None
# ============================================================
# 6. AGE GROUP DETECTION
# ============================================================

def detect_age_groups(text):
    text = normalize_text(text)
    detected = []

    age_patterns = {
        "15-29 years": r"\b15\s*-\s*29\s*(?:years)?\b",
        "15-59 years": r"\b15\s*-\s*59\s*(?:years)?\b",
        "15-24 years": r"\b15\s*-\s*24\s*(?:years)?\b",
        "15 years and above": (
            r"\b15\s+years\s+(?:and|or)\s+above\b"
            r"|\b15\s*\+\s*(?:years)?\b"
        ),
    }

    for age_group, pattern in age_patterns.items():
        if re.search(pattern, text):
            detected.append(age_group)

    if re.search(r"\ball ages\b|\ball age groups\b", text):
        detected.append("All ages")

    return detected


def detect_age_group(text):
    age_groups = detect_age_groups(text)
    return age_groups[0] if age_groups else None


# ============================================================
# 7. POPULATION DETECTION
# ============================================================

def detect_populations(text):
    text = normalize_text(text)
    detected = []

    if re.search(r"\bpersons?\b", text):
        detected.append("Persons")

    if re.search(r"\bfemales?\b|\bwomen\b", text):
        detected.append("Female")

    if re.search(r"\bmales?\b|\bmen\b", text):
        detected.append("Male")

    if "educated" in text:
        detected.append("Educated persons")

    if "youth" in text:
        detected.append("Youth")

    return detected


def detect_population(text):
    populations = detect_populations(text)
    return populations[0] if populations else None


# ============================================================
# 8. STATISTICAL STATUS DETECTION
# ============================================================

def detect_statuses(text):
    text = normalize_text(text)
    detected = []

    if "usual status" in text:
        detected.append("Usual Status")

    if (
        "current weekly status" in text
        or re.search(r"\bcws\b", text)
    ):
        detected.append("Current Weekly Status")

    if (
        "current daily status" in text
        or re.search(r"\bcds\b", text)
    ):
        detected.append("Current Daily Status")

    return detected


def detect_status(text):
    statuses = detect_statuses(text)
    return statuses[0] if statuses else None

def normalize_status(status):
    if not status:
        return None

    status = normalize_text(status)

    if "usual status" in status:
        return "Usual Status"

    if "current weekly status" in status or status == "cws":
        return "Current Weekly Status"

    if "current daily status" in status or status == "cds":
        return "Current Daily Status"

    return status
# ============================================================
# 9. EVIDENCE DEDUPLICATION
# ============================================================

def deduplicate_evidence(results):
    unique_results = []
    seen_content = set()

    for result in results:
        content = normalize_text(result.get("content", ""))

        if not content or content in seen_content:
            continue

        seen_content.add(content)
        unique_results.append(result)

    return unique_results


# ============================================================
# 10. EVIDENCE PROCESSING AND RANKING
# ============================================================

def process_evidence(
    results,
    claim,
    requested_year=None,
    requested_indicator=None,
    claim_details=None
):

    processed = []

    # Extract claim details if not supplied.
    if claim_details is None:
        from utils.claim_parser import parse_claim
        claim_details = parse_claim(claim)

    if requested_year is None:
        requested_year = claim_details.get("year")

    if requested_indicator is None:
        requested_indicator = claim_details.get("indicator")

    if requested_year:
        requested_year = requested_year.replace("–", "-")

    claim_geography = claim_details.get("geography")
    claim_age_group = claim_details.get("age_group")
    claim_population = claim_details.get("population")
    claim_status = claim_details.get("status")

    claim_indicators = (
        [requested_indicator.upper()]
        if requested_indicator
        else detect_indicators(claim)
    )

    # Process unique evidence chunks.
    for result in deduplicate_evidence(results):

        content = result.get("content", "")
        normalized_content = normalize_text(content)

        detected_indicators = detect_indicators(content)
        years = extract_years(content)

        evidence_geographies = detect_geographies(content)
        evidence_geography = detect_geography(content)

        evidence_age_groups = detect_age_groups(content)
        evidence_populations = detect_populations(content)

        evidence_statuses = detect_statuses(content)
        evidence_status = detect_status(content)
        # Start with semantic similarity.
        score = float(result.get("rrf_score",result.get("similarity_score", 0.0)))
        reasons = []

        # ----------------------------------------------------
        # INDICATOR MATCHING
        # ----------------------------------------------------

        if claim_indicators:
            if any(
                indicator in detected_indicators
                for indicator in claim_indicators
            ):
                score += 0.20
                reasons.append("Indicator matched")
            else:
                score -= 0.20
                reasons.append("Indicator mismatch")

        # ----------------------------------------------------
        # SURVEY YEAR MATCHING
        # ----------------------------------------------------

        if requested_year:
            if requested_year in years:
                score += 0.25
                reasons.append("Survey year matched")
            else:
                score -= 0.15
                reasons.append("Survey year not confirmed")

        # ----------------------------------------------------
        # GEOGRAPHY MATCHING
        # ----------------------------------------------------

        if claim_geography:

            claim_geo = claim_geography.lower()

            if claim_geo == "rural":

                if "Rural" in evidence_geographies:
                    score += 0.15
                    reasons.append("Rural geography matched")
                else:
                    score -= 0.10
                    reasons.append("Rural geography not confirmed")

            elif claim_geo == "urban":

                if "Urban" in evidence_geographies:
                    score += 0.15
                    reasons.append("Urban geography matched")
                else:
                    score -= 0.10
                    reasons.append("Urban geography not confirmed")

            elif claim_geo in ("india", "all india"):

                if (
                    "All India" in evidence_geographies
                    or "India" in evidence_geographies
                ):
                    score += 0.15
                    reasons.append("India geography matched")
                else:
                    score -= 0.05
                    reasons.append("India geography not confirmed")

        # ----------------------------------------------------
        # AGE GROUP MATCHING
        # ----------------------------------------------------

        if claim_age_group:

            if claim_age_group in evidence_age_groups:
                score += 0.15
                reasons.append("Age group matched")

            elif not evidence_age_groups:
                reasons.append("Age group not confirmed")

            else:
                score -= 0.15
                reasons.append("Age group mismatch")

        # ----------------------------------------------------
        # POPULATION MATCHING
        # ----------------------------------------------------

        if claim_population:

            if claim_population in evidence_populations:
                score += 0.15
                reasons.append("Population matched")

            elif not evidence_populations:
                reasons.append("Population not confirmed")

            else:
                score -= 0.15
                reasons.append("Population mismatch")

        # ----------------------------------------------------
        # STATISTICAL STATUS MATCHING
        # ----------------------------------------------------

        if claim_status:

            normalized_claim_status = normalize_status(claim_status)

            normalized_evidence_statuses = [
                normalize_status(status)
                for status in evidence_statuses
            ]

            if normalized_claim_status in normalized_evidence_statuses:
                score += 0.15
                reasons.append("Statistical status matched")

            elif not evidence_statuses:
                reasons.append(
                    "Statistical status not confirmed"
                )

            else:
                score -= 0.15
                reasons.append(
                    "Statistical status mismatch"
                )


        # ----------------------------------------------------
        # SUBGROUP DETECTION
        # ----------------------------------------------------

        subgroup_patterns = [
            r"\beducated persons?\b",
            r"\beducated\s*\(highest",
            r"\bsecondary and above\b",
            r"\byouth persons?\b",
            r"\byouth\b",
            r"\bpersons of age 15\s*-\s*29\b",
            r"\bhighest level of education\b",
            r"\beducation successfully completed\b",
            r"\bdifferent highest level of education\b",
        ]

        # Detect genuinely subgroup-specific evidence.
        is_subgroup = any(
            re.search(pattern, normalized_content)
            for pattern in subgroup_patterns
        )

        # Gender columns alone do not make a table subgroup-specific.
        # Tables may contain Male, Female and overall Persons values.

        # "For each State/UT" alone does not indicate subgroup evidence.
        # Such tables may also contain an All India aggregate row.

        # Identify an overall population claim.
        is_overall_claim = (
            claim_population == "Persons"
            and claim_age_group == "15 years and above"
        )

        # Detect an explicit overall population row.
        overall_row_patterns = [
            r"\ball population\b",
            r"\ball persons\b",
            r"\boverall population\b",
            r"\btotal persons\b",
            r"\bfor persons of age 15 years and above in india\s*:",
        ]

        has_overall_row = any(
            re.search(pattern, normalized_content)
            for pattern in overall_row_patterns
        )

        if (
            is_overall_claim
            and is_subgroup
            and not has_overall_row
        ):
            score -= 0.35
            reasons.append("Subgroup-specific evidence")

        elif is_overall_claim and has_overall_row:
            score += 0.10
            reasons.append("Overall population row found")

        # ----------------------------------------------------
        # STORE EXTRACTED METADATA
        # ----------------------------------------------------

        result["evidence_score"] = round(score, 4)

        result["detected_indicators"] = detected_indicators
        result["detected_years"] = years

        result["detected_geography"] = evidence_geography
        result["detected_age_groups"] = evidence_age_groups
        result["detected_populations"] = evidence_populations
        result["detected_status"] = evidence_status

        result["is_subgroup"] = is_subgroup
        result["ranking_reasons"] = reasons
        result["detected_geographies"] = evidence_geographies
        result["detected_statuses"] = evidence_statuses
        processed.append(result)

    # Sort evidence from highest score to lowest score.
    processed.sort(
        key=lambda item: item["evidence_score"],
        reverse=True
    )

    return processed


# ============================================================
# 11. TESTING
# ============================================================

if __name__ == "__main__":

    sample_results = [

        {
            "similarity_score": 0.91,
            "content": (
                "The unemployment rate under Usual Status "
                "was 3.2% during 2022-23."
            )
        },

        {
            "similarity_score": 0.88,
            "content": (
                "The unemployment rate for educated persons "
                "aged 15 years and above was 7.3% in 2022-23."
            )
        },

        {
            "similarity_score": 0.85,
            "content": (
                "The Labour Force Participation Rate "
                "was reported for 2022-23."
            )
        },

        {
            "similarity_score": 0.89,
            "content": (
                "All-India unemployment rates for persons "
                "aged 15 years and above under Usual Status "
                "(ps+ss) during 2022-23. "
                "The all population row reports 3.2%."
            )
        },

        {
            "similarity_score": 0.90,
            "content": (
                "UR Rural+Urban Persons 15 years and above "
                "Usual Status (ps+ss) 2022-23."
            )
        }
    ]

    claim = (
        "According to PLFS 2022-23, the all-India "
        "unemployment rate for persons aged 15 years "
        "and above under usual status (ps+ss) was 3.2%."
    )

    final_results = process_evidence(
        sample_results,
        claim
    )

    print("\n========== PROCESSED EVIDENCE ==========")

    for index, result in enumerate(final_results, start=1):

        print(f"\nEvidence {index}")

        print("Score:", result["evidence_score"])
        print("Indicators:", result["detected_indicators"])
        print("Years:", result["detected_years"])
        print("Geography:", result["detected_geography"])
        print("Age group:", result["detected_age_groups"])
        print("Population:", result["detected_populations"])
        print("Status:", result["detected_status"])
        print("Subgroup:", result["is_subgroup"])
        print("Reasons:", result["ranking_reasons"])
        print("Content:", result["content"])

        print("-" * 60)
