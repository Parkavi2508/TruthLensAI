
import re


# ============================================================
# 1. REGULAR EXPRESSIONS
# ============================================================

NUMBER_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?$")


# ============================================================
# 2. YEAR NORMALIZATION
# ============================================================

def normalize_year(year):
    """
    Normalize survey-year formats such as:
    2022-23, 2022–23, 2022/23, 2022-2023.
    """

    if year is None:
        return None

    match = re.fullmatch(
        r"\s*(20\d{2})\s*[-–/]\s*(?:20)?(\d{2})\s*",
        str(year)
    )

    if not match:
        return None

    return f"{match.group(1)}-{match.group(2)}"


# ============================================================
# 3. EXTRACT NINE VALUES FROM THE ALL ROW
# ============================================================

def extract_all_row_values(section):
    """
    Find the exact 'all' row and extract its nine numeric values.

    Column order:
    1. Rural Male
    2. Rural Female
    3. Rural Person
    4. Urban Male
    5. Urban Female
    6. Urban Person
    7. Rural+Urban Male
    8. Rural+Urban Female
    9. Rural+Urban Person
    """

    lines = section.splitlines()

    for index, line in enumerate(lines):

        parts = line.strip().lower().split()

        if not parts or parts[0] != "all":
            continue

        values = []

        # Collect numbers appearing after the word 'all'.
        for token in parts[1:]:

            if not NUMBER_PATTERN.fullmatch(token):
                break

            values.append(float(token))

        # Continue collecting from subsequent numeric-only lines.
        for next_line in lines[index + 1:]:

            tokens = next_line.strip().split()

            if not tokens:
                continue

            if not all(
                NUMBER_PATTERN.fullmatch(token)
                for token in tokens
            ):
                break

            values.extend(float(token) for token in tokens)

            if len(values) >= 9:
                break

        if len(values) == 9:
            return values

    return None


# ============================================================
# 4. EXTRACT UNEMPLOYMENT RATE BY YEAR AND POPULATION
# ============================================================

def extract_all_person_rate(
    content,
    requested_year,
    requested_population="Persons"
):
    """
    Extract the All-India Rural+Urban unemployment rate
    for Male, Female, or Persons aged 15 years and above.

    Column order:
    1-3: Rural Male, Female, Person
    4-6: Urban Male, Female, Person
    7-9: Rural+Urban Male, Female, Person
    """

    normalized_year = normalize_year(requested_year)

    if not normalized_year:
        return None

    # Select the correct population column.
    population = str(
        requested_population or "Persons"
    ).strip().lower()

    if "female" in population:

        column_index = 7
        population_name = "Female"
        column_name = "Rural+Urban Female"

    elif "male" in population:

        column_index = 6
        population_name = "Male"
        column_name = "Rural+Urban Male"

    elif "person" in population:

        column_index = 8
        population_name = "Persons"
        column_name = "Rural+Urban Person"

    else:

        # Unsupported population: do not guess.
        return None

    # Find PLFS year headings.
    heading_pattern = re.compile(
        r"PLFS\s*\(\s*(20\d{2}\s*[-–/]\s*(?:20)?\d{2})\s*\)",
        re.IGNORECASE
    )

    year_matches = list(heading_pattern.finditer(content))

    if not year_matches:
        return None

    for index, year_match in enumerate(year_matches):

        heading_year = normalize_year(year_match.group(1))

        if heading_year != normalized_year:
            continue

        start = year_match.end()

        # Stop at the next PLFS year heading.
        if index + 1 < len(year_matches):
            end = year_matches[index + 1].start()
        else:
            end = len(content)

        section = content[start:end]

        values = extract_all_row_values(section)

        if values is None or len(values) != 9:
            continue

        official_value = values[column_index]

        return {
            "year": normalized_year,
            "indicator": "UR",
            "geography": "All India (Rural + Urban)",
            "population": (
                f"{population_name} aged 15 years and above"
            ),
            "status": "Usual Status (ps+ss)",
            "value": official_value,
            "unit": "percent",
            "column": column_name
        }

    return None


# ============================================================
# 5. EXTRACT CLAIMED NUMERICAL VALUE
# ============================================================

def extract_claimed_value(claim):
    """
    Extract a percentage value from a user's claim.
    """

    pattern = r"(\d+(?:\.\d+)?)\s*%"

    match = re.search(pattern, claim)

    if match:
        return float(match.group(1))

    return None


# ============================================================
# 6. VALIDATE CLAIM DIMENSIONS
# ============================================================


def validate_claim_dimensions(claim_details, official_data):
    """
    Validate the claim dimensions against a structured official record.
    """

    def normalize_indicator(value):
        return str(value).strip().upper() if value is not None else None

    def normalize_geography(value):
        if value is None:
            return None

        text = str(value).strip().lower()
        text = text.replace(" ", "").replace("-", "").replace("_", "")

        if (
            "allindia" in text
            or "rural+urban" in text
            or "ruralurban" in text
            or text == "india"
        ):
            return "rural+urban"

        if text == "rural":
            return "rural"

        if text == "urban":
            return "urban"

        return text

    def normalize_population(value):
        if value is None:
            return None

        text = str(value).strip().lower()

        if "female" in text or "woman" in text or "women" in text:
            return "female"

        if "male" in text or "man" in text or "men" in text:
            return "male"

        if "person" in text or "people" in text:
            return "persons"

        return text

    def normalize_status(value):
        if value is None:
            return None

        text = str(value).strip().lower()

        if "usual" in text:
            return "usual status"

        if "cws" in text or "current weekly" in text:
            return "cws"

        return text

    def normalize_age_group(value):
        if value is None:
            return None

        text = str(value).strip().lower()
        text = text.replace("+", " and above")

        if "15" in text and ("above" in text or "older" in text):
            return "15 years and above"

        return text

    def normalize_unit(value):
        if value is None:
            return None

        text = str(value).strip().lower()

        if text in ("%", "percent", "percentage"):
            return "percent"

        return text

    comparisons = {
        "indicator": (
            normalize_indicator(claim_details.get("indicator")),
            normalize_indicator(official_data.get("indicator"))
        ),

        "year": (
            normalize_year(claim_details.get("year"))
            if claim_details.get("year") else None,
            normalize_year(official_data.get("year"))
            if official_data.get("year") else None
        ),

        "geography": (
            normalize_geography(claim_details.get("geography")),
            normalize_geography(official_data.get("geography"))
        ),

        "age_group": (
            normalize_age_group(claim_details.get("age_group")),
            normalize_age_group(official_data.get("age_group"))
        ),

        "population": (
            normalize_population(claim_details.get("population")),
            normalize_population(official_data.get("population"))
        ),

        "status": (
            normalize_status(claim_details.get("status")),
            normalize_status(official_data.get("status"))
        ),

        "unit": (
            normalize_unit(claim_details.get("unit")),
            normalize_unit(official_data.get("unit"))
        )
    }

    matched_dimensions = []
    unspecified_dimensions = []
    mismatches = []

    for dimension, (claimed, official) in comparisons.items():

        if claimed is None:
            unspecified_dimensions.append(dimension)
            continue

        if official is None:
            mismatches.append(dimension)
            continue

        if claimed == official:
            matched_dimensions.append(dimension)
        else:
            mismatches.append(dimension)

    return {
        "valid": len(mismatches) == 0,
        "matched_dimensions": matched_dimensions,
        "not_specified": unspecified_dimensions,
        "mismatches": mismatches
    }



# ============================================================
# 7. COMPARE CLAIMED VALUE WITH OFFICIAL VALUE
# ============================================================

def compare_claimed_value(claimed_value, official_value, tolerance=0.05):
    """
    Compare the claimed percentage with the official percentage.
    """

    if claimed_value is None or official_value is None:

        return {
            "status": "UNVERIFIABLE",
            "claimed_value": claimed_value,
            "official_value": official_value,
            "difference": None,
            "message": "A numerical comparison could not be performed."
        }

    difference = abs(claimed_value - official_value)

    if difference <= tolerance:

        status = "MATCH"
        message = "The claimed value matches the official statistic."

    else:

        status = "MISMATCH"
        message = "The claimed value does not match the official statistic."

    return {
        "status": status,
        "claimed_value": claimed_value,
        "official_value": official_value,
        "difference": round(difference, 4),
        "message": message
    }


# ============================================================
# 8. MULTI-YEAR COMPOSITE STATISTICAL VERIFIER
# ============================================================

def verify_multi_year_claim(claim_details, compare_documents_fn):
    """
    Perform composite verification of a multi-year statistical claim.
    Calculates actual percentage point difference and percent change,
    validates claimed values, trend direction, and deltas.
    """
    indicator = claim_details.get("indicator") or "UR"
    population = claim_details.get("population") or "Persons"
    status = claim_details.get("status") or "Usual Status"
    geography = claim_details.get("geography") or "All India"
    age_group = claim_details.get("age_group") or "15 years and above"

    base_year = claim_details.get("baseline_year")
    end_year = claim_details.get("end_year")
    base_claimed = claim_details.get("baseline_claimed_value")
    end_claimed = claim_details.get("end_claimed_value")
    claimed_direction = claim_details.get("trend_direction")
    claimed_delta = claim_details.get("claimed_delta")
    delta_type = claim_details.get("delta_type")

    # Fetch official records for both years
    comp_base = compare_documents_fn(
        requested_year=base_year,
        requested_indicator=indicator,
        requested_status=status,
        requested_geography=geography,
        requested_population=population,
        requested_age_group=age_group,
    )
    comp_end = compare_documents_fn(
        requested_year=end_year,
        requested_indicator=indicator,
        requested_status=status,
        requested_geography=geography,
        requested_population=population,
        requested_age_group=age_group,
    )

    sources_base = comp_base.get("sources", [])
    sources_end = comp_end.get("sources", [])

    base_result = {
        "is_multi_year": True,
        "indicator": indicator,
        "geography": geography,
        "population": population,
        "status": status,
        "age_group": age_group,
        "baseline_year": base_year,
        "end_year": end_year,
        "baseline": None,
        "end_year_data": None,
        "change": None,
        "source_documents": sources_base + sources_end,
        "caveats": [],
    }

    if not sources_base and not sources_end:
        msg = f"No official statistical evidence found for {base_year} or {end_year}."
        base_result.update({
            "verdict": "INSUFFICIENT EVIDENCE",
            "overall_verdict": "INSUFFICIENT EVIDENCE",
            "reason": msg,
            "explanation": msg,
        })
        return base_result

    if not sources_base:
        msg = f"Official statistical evidence unavailable for baseline year {base_year}."
        base_result.update({
            "verdict": "INSUFFICIENT EVIDENCE",
            "overall_verdict": "INSUFFICIENT EVIDENCE",
            "reason": msg,
            "explanation": msg,
        })
        return base_result

    if not sources_end:
        msg = f"Official statistical evidence unavailable for end year {end_year}."
        base_result.update({
            "verdict": "INSUFFICIENT EVIDENCE",
            "overall_verdict": "INSUFFICIENT EVIDENCE",
            "reason": msg,
            "explanation": msg,
        })
        return base_result

    if comp_base.get("status") == "DISAGREEMENT" or comp_end.get("status") == "DISAGREEMENT":
        msg = "Official reports contain conflicting values for the requested years."
        base_result.update({
            "verdict": "CONFLICTING SOURCES",
            "overall_verdict": "CONFLICTING SOURCES",
            "reason": msg,
            "explanation": msg,
        })
        return base_result

    base_official = sources_base[0]["value"]
    end_official = sources_end[0]["value"]

    # Compute actual changes
    actual_delta_pp = round(end_official - base_official, 4)
    actual_pct_change = round(((end_official - base_official) / base_official) * 100, 2) if base_official != 0 else 0.0

    if actual_delta_pp > 0.05:
        actual_direction = "INCREASING"
    elif actual_delta_pp < -0.05:
        actual_direction = "DECREASING"
    else:
        actual_direction = "CONSTANT"

    # Year-level verdicts
    base_verdict = "UNSPECIFIED"
    if base_claimed is not None:
        base_verdict = "MATCH" if abs(base_claimed - base_official) <= 0.05 else "MISMATCH"

    end_verdict = "UNSPECIFIED"
    if end_claimed is not None:
        end_verdict = "MATCH" if abs(end_claimed - end_official) <= 0.05 else "MISMATCH"

    # Trend validation
    if claimed_direction:
        trend_supported = (claimed_direction.upper() == actual_direction)
    else:
        trend_supported = True

    # Delta validation
    delta_match = None
    if claimed_delta is not None:
        if delta_type == "percentage_points":
            delta_diff = abs(claimed_delta - abs(actual_delta_pp))
            delta_match = (delta_diff <= 0.05) and trend_supported
        elif delta_type == "percent":
            delta_diff = abs(claimed_delta - abs(actual_pct_change))
            delta_match = (delta_diff <= 0.5) and trend_supported

    # Overall verdict determination
    if base_claimed is not None and end_claimed is not None:
        if base_verdict == "MATCH" and end_verdict == "MATCH":
            if trend_supported:
                overall = "MATCH"
                explanation = (
                    f"Both baseline ({base_official}% in {base_year}) and end-year ({end_official}% in {end_year}) "
                    f"match official MoSPI reports, confirming the {actual_direction.lower()} trend "
                    f"({actual_delta_pp:+.1f} percentage points / {actual_pct_change:+.1f}%)."
                )
            else:
                overall = "MISMATCH"
                explanation = (
                    f"Values match ({base_official}% and {end_official}%), but claimed direction '{claimed_direction.lower()}' "
                    f"contradicts official trend '{actual_direction.lower()}'."
                )
        elif (base_verdict == "MATCH" and end_verdict == "MISMATCH") or (base_verdict == "MISMATCH" and end_verdict == "MATCH"):
            overall = "PARTIALLY SUPPORTED"
            explanation = (
                f"Partially supported: {base_year} official value is {base_official}% ({base_verdict.lower()}), "
                f"while {end_year} official value is {end_official}% ({end_verdict.lower()})."
            )
        else:
            overall = "MISMATCH"
            explanation = (
                f"Neither claimed value matches official MoSPI records: {base_year} was officially {base_official}%, "
                f"and {end_year} was officially {end_official}%."
            )
    elif claimed_delta is not None:
        if delta_match:
            overall = "MATCH"
            explanation = (
                f"Official MoSPI statistics confirm a change of {abs(actual_delta_pp):.1f} percentage points "
                f"({base_official}% in {base_year} to {end_official}% in {end_year}), matching the claim."
            )
        else:
            overall = "MISMATCH"
            explanation = (
                f"Claimed change of {claimed_delta} {delta_type.replace('_', ' ')} contradicts official change of "
                f"{abs(actual_delta_pp):.1f} percentage points ({base_official}% in {base_year} to {end_official}% in {end_year})."
            )
    elif claimed_direction:
        if trend_supported:
            overall = "MATCH"
            explanation = (
                f"Official MoSPI reports confirm the {actual_direction.lower()} trend for {indicator}: "
                f"{base_official}% in {base_year} to {end_official}% in {end_year} ({actual_delta_pp:+.1f} pp)."
            )
        else:
            overall = "MISMATCH"
            explanation = (
                f"Official MoSPI reports show {indicator} actually moved from {base_official}% in {base_year} "
                f"to {end_official}% in {end_year} ({actual_direction.lower()}), contradicting the claimed trend."
            )
    else:
        overall = "UNVERIFIABLE"
        explanation = f"Multi-year claim detected for {base_year} and {end_year}, but no specific values or trend were claimed."

    base_result.update({
        "verdict": overall,
        "overall_verdict": overall,
        "reason": explanation,
        "explanation": explanation,
        "claimed_value": end_claimed or base_claimed,
        "official_value": end_official,
        "difference": abs(actual_delta_pp),
        "baseline": {
            "year": base_year,
            "claimed_value": base_claimed,
            "official_value": base_official,
            "verdict": base_verdict,
            "sources": sources_base,
            "source_file": sources_base[0].get("source_file"),
            "page_number": sources_base[0].get("page_number"),
        },
        "end_year_data": {
            "year": end_year,
            "claimed_value": end_claimed,
            "official_value": end_official,
            "verdict": end_verdict,
            "sources": sources_end,
            "source_file": sources_end[0].get("source_file"),
            "page_number": sources_end[0].get("page_number"),
        },
        "change": {
            "actual_delta_pp": actual_delta_pp,
            "actual_pct_change": actual_pct_change,
            "claimed_delta": claimed_delta,
            "delta_type": delta_type,
            "claimed_direction": claimed_direction,
            "actual_direction": actual_direction,
            "trend_supported": trend_supported,
        },
        "official_record": sources_end[0],
    })

    return base_result


# ============================================================
# 9. TESTING
# ============================================================

if __name__ == "__main__":

    # --------------------------------------------------------
    # TEST 1: CLAIMED VALUE EXTRACTION
    # --------------------------------------------------------

    print("========== CLAIMED VALUE EXTRACTION ==========")

    test_claims = [
        "The unemployment rate was 3.2%",
        "The unemployment rate was 5.2%",
        "What was the unemployment rate?"
    ]

    for claim in test_claims:

        value = extract_claimed_value(claim)

        print("\nClaim:", claim)
        print("Extracted value:", value)

    # --------------------------------------------------------
    # TEST 2: YEAR-SPECIFIC EXTRACTION
    # --------------------------------------------------------

    print("\n========== YEAR-SPECIFIC EXTRACTION TEST ==========")

    sample_content = """
    Statement 15: Unemployment rates

    PLFS (2023-24)
    all
    2.7 2.1 2.5 4.4 7.1 5.1 3.2 3.2 3.4

    PLFS (2022-23)
    all
    2.7 1.8 2.4 4.7 7.5 5.4 3.3 2.9 3.2

    PLFS (2021-22)
    all
    3.8 2.1 3.2 5.0 8.0 6.0 4.0 3.0 3.6
    """

    for year in ["2021-22", "2022-23", "2023-24"]:

        result = extract_all_person_rate(
            sample_content,
            year
        )

        print(f"\nRequested year: {year}")
        print("Extraction result:", result)

    # --------------------------------------------------------
    # TEST 3: POPULATION EXTRACTION
    # --------------------------------------------------------

    print("\n========== POPULATION EXTRACTION TEST ==========")

    population_sample = """
    PLFS (2021-22)
    all
    3.8 2.1 3.2 5.8 7.9 6.3 4.4 3.3 4.1
    """

    test_populations = ["Male", "Female", "Persons"]

    for population in test_populations:

        result = extract_all_person_rate(
            population_sample,
            "2021-22",
            population
        )

        print(f"\nPopulation: {population}")

        print(
            "Extracted value:",
            result["value"] if result else None
        )

        print(
            "Selected column:",
            result["column"] if result else None
        )

    # --------------------------------------------------------
    # TEST 4: POPULATION DIMENSION VALIDATION
    # --------------------------------------------------------

    print("\n========== POPULATION VALIDATION TEST ==========")

    claim = {
        "indicator": "UR",
        "year": "2021-22",
        "geography": "All India",
        "age_group": "15 years and above",
        "population": "Female",
        "status": "Usual Status (ps+ss)",
        "unit": "percent"
    }

    official = {
        "indicator": "UR",
        "year": "2021-22",
        "geography": "All India (Rural + Urban)",
        "population": "Persons aged 15 years and above",
        "status": "Usual Status (ps+ss)",
        "unit": "percent"
    }

    validation_result = validate_claim_dimensions(
        claim,
        official
    )

    print("Validation result:", validation_result)

    # --------------------------------------------------------
    # TEST 5: NUMERICAL COMPARISON
    # --------------------------------------------------------

    print("\n========== NUMERICAL COMPARISON TEST ==========")

    comparison_result = compare_claimed_value(
        claimed_value=4.1,
        official_value=4.1
    )

    print("Comparison result:", comparison_result)

    comparison_result = compare_claimed_value(
        claimed_value=5.2,
        official_value=4.1
    )

    print("Incorrect claim result:", comparison_result)
