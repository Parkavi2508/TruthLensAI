
import re
import unicodedata


def normalize_text(text):
    """Normalize text and common Unicode dash characters."""
    text = unicodedata.normalize("NFKC", str(text))
    text = text.replace("\u2013", "-")
    text = text.replace("\u2014", "-")
    text = text.replace("\u2212", "-")
    return re.sub(r"\s+", " ", text).strip()


def extract_year(text):
    pattern = r"\b(20\d{2})\s*[-/]\s*(?:20)?(\d{2})\b"
    match = re.search(pattern, text)

    if not match:
        return None

    return f"{match.group(1)}-{match.group(2)}"


def extract_indicators(text):
    """Identify all statistical indicators mentioned."""
    patterns = {
        "LFPR": (
            r"\blfpr\b",
            r"labou?r force participation(?: rate)?",
        ),
        "WPR": (
            r"\bwpr\b",
            r"worker population ratio",
        ),
        "UR": (
            r"\bur\b",
            r"unemployment(?: rate)?",
        ),
    }

    matches = []

    for indicator, expressions in patterns.items():
        for expression in expressions:
            match = re.search(expression, text)
            if match:
                matches.append((match.start(), indicator))
                break

    # Preserve the order in which indicators appear.
    matches.sort(key=lambda item: item[0])

    return list(dict.fromkeys(
        indicator for _, indicator in matches
    ))


def extract_geography(text):
    if re.search(r"\ball[\s-]+india\b|\bpan[\s-]+india\b", text):
        return "All India"

    if re.search(r"\brural\b", text):
        return "Rural"

    if re.search(r"\burban\b", text):
        return "Urban"

    if re.search(r"\bindia\b", text):
        return "India"

    return None


def extract_age_group(text):
    patterns = [
        r"\b15\s*years?\s*(?:and|or)\s*above\b",
        r"\baged?\s*15\s*(?:years?\s*)?(?:and|or)\s*above\b",
        r"\b15\s*years?\s*(?:and|or)\s*older\b",
        r"\b15\s*\+\s*years?\b",
    ]

    for pattern in patterns:
        if re.search(pattern, text):
            return "15 years and above"

    return None


def extract_population(text):
    if re.search(r"\bfemales?\b|\bwomen\b", text):
        return "Female"

    if re.search(r"\bmales?\b|\bmen\b", text):
        return "Male"

    if re.search(r"\bpersons?\b|\bpeople\b", text):
        return "Persons"

    return None


def extract_status(text):
    if re.search(
        r"\bcurrent weekly status\b|\bcws\b",
        text
    ):
        return "Current Weekly Status"

    if re.search(r"\busual status\b", text):
        if re.search(r"\bps\s*\+\s*ss\b", text):
            return "Usual Status (ps+ss)"

        return "Usual Status"

    return None


def extract_claimed_value(text):
    # Only extract an explicitly stated percentage.
    pattern = (
    r"(?<![\w.])"
    r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?)"
    r"\s*(?:%|percent\b|per\s+cent\b)"
    )

    match = re.search(pattern, text)

    if not match:
        return None

    try:
        value = float(match.group(1).replace(",", ""))

        if 0 <= value <= 100:
            return value

    except ValueError:
        pass

    return None


def extract_all_years(text):
    """Extract all survey years with their character start positions."""
    pattern = r"\b(20\d{2})\s*[-/]\s*(?:20)?(\d{2})\b"
    matches = list(re.finditer(pattern, text))
    years = []
    for m in matches:
        yr = f"{m.group(1)}-{m.group(2)}"
        years.append((m.start(), yr))
    seen = set()
    dedup = []
    for pos, yr in years:
        if yr not in seen:
            seen.add(yr)
            dedup.append((pos, yr))
    return dedup


def extract_trend_direction(text):
    """Detect direction of change in claim text."""
    if re.search(r"\b(increas(?:ed|ing|es)?|ros(?:e|en)|gr(?:ew|own|owing)|climb(?:ed|ing)?|higher|up|surged?)\b", text, re.I):
        return "INCREASING"
    if re.search(r"\b(decreas(?:ed|ing|es)?|f(?:ell|allen)|drop(?:ped|ping)?|declin(?:ed|ing)?|lower|down|reduced?)\b", text, re.I):
        return "DECREASING"
    if re.search(r"\b(unchanged|stagnant|constant|remained (?:at |the )?same|no change)\b", text, re.I):
        return "CONSTANT"
    return None


def extract_claimed_delta(text):
    """Extract claimed change and distinguish percentage points from percentage change."""
    # Pattern: by/of X percentage points / pp
    pp_match = re.search(r"\b(?:by|of|margin of)?\s*([+-]?\d+(?:\.\d+)?)\s*(?:percentage\s*points?|pp\b)", text, re.I)
    if pp_match:
        try:
            return {"delta": float(pp_match.group(1)), "delta_type": "percentage_points"}
        except ValueError:
            pass

    # Pattern: by/of X% / percent (when framed as a delta)
    pct_match = re.search(r"\b(?:by|increased by|decreased by|rose by|fell by)\s*([+-]?\d+(?:\.\d+)?)\s*(?:%|percent\b)", text, re.I)
    if pct_match:
        try:
            return {"delta": float(pct_match.group(1)), "delta_type": "percent"}
        except ValueError:
            pass
    return None


def extract_all_claimed_values(text):
    """Extract all explicitly stated percentage numbers in text, excluding deltas."""
    pattern = r"(?<![\w.])(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:%|percent\b|per\s+cent\b)"
    values = []
    for m in re.finditer(pattern, text, re.I):
        prefix = text[max(0, m.start() - 15):m.start()].lower()
        if re.search(r"\b(by|points?)\s*$", prefix):
            continue
        try:
            val = float(m.group(1).replace(",", ""))
            if 0 <= val <= 100:
                values.append((m.start(), val))
        except ValueError:
            pass
    return values


def parse_multi_year_dimensions(text):
    """Identify composite multi-year dimensions and pair values with years."""
    years_with_pos = extract_all_years(text)
    years = [yr for _, yr in years_with_pos]
    if len(years) < 2:
        return None

    y1, y2 = years[0], years[1]
    baseline_year, end_year = (y1, y2) if y1 <= y2 else (y2, y1)

    trend = extract_trend_direction(text)
    delta_info = extract_claimed_delta(text)
    val_tuples = extract_all_claimed_values(text)

    baseline_val = None
    end_val = None

    if len(val_tuples) >= 2:
        v1 = val_tuples[0][1]
        v2 = val_tuples[1][1]
        if y1 <= y2:
            baseline_val = v1
            end_val = v2
        else:
            baseline_val = v2
            end_val = v1
    elif len(val_tuples) == 1 and not delta_info:
        val_pos, val = val_tuples[0]
        d1 = abs(val_pos - years_with_pos[0][0])
        d2 = abs(val_pos - years_with_pos[1][0])
        if d1 <= d2:
            if y1 == baseline_year:
                baseline_val = val
            else:
                end_val = val
        else:
            if y2 == end_year:
                end_val = val
            else:
                baseline_val = val

    return {
        "is_multi_year": True,
        "baseline_year": baseline_year,
        "baseline_claimed_value": baseline_val,
        "end_year": end_year,
        "end_claimed_value": end_val,
        "trend_direction": trend,
        "claimed_delta": delta_info["delta"] if delta_info else None,
        "delta_type": delta_info["delta_type"] if delta_info else None,
        "all_years": years,
    }


def parse_claim(claim):

    text = normalize_text(claim).lower()

    indicators = extract_indicators(text)
    geography = extract_geography(text)
    population = extract_population(text)
    claimed_value = extract_claimed_value(text)
    multi_dims = parse_multi_year_dimensions(text)

    result = {
        "indicator": indicators[0] if indicators else None,
        "indicators": indicators,
        "year": extract_year(text),
        "geography": geography,
        "geography_label": geography,
        "age_group": extract_age_group(text),
        "population": population,
        "gender": population,
        "status": extract_status(text),
        "claimed_value": claimed_value,
        "unit": "percent" if claimed_value is not None else None,
        "is_multi_year": False,
        "multi_year": None,
    }

    if multi_dims:
        result["is_multi_year"] = True
        result["multi_year"] = multi_dims
        result["baseline_year"] = multi_dims["baseline_year"]
        result["baseline_claimed_value"] = multi_dims["baseline_claimed_value"]
        result["end_year"] = multi_dims["end_year"]
        result["end_claimed_value"] = multi_dims["end_claimed_value"]
        result["trend_direction"] = multi_dims["trend_direction"]
        result["claimed_delta"] = multi_dims["claimed_delta"]
        result["delta_type"] = multi_dims["delta_type"]
        # Primary year and claimed_value default to end-year for backward compatibility
        result["year"] = multi_dims["end_year"]
        if multi_dims["end_claimed_value"] is not None:
            result["claimed_value"] = multi_dims["end_claimed_value"]
        elif multi_dims["baseline_claimed_value"] is not None:
            result["claimed_value"] = multi_dims["baseline_claimed_value"]

    return result


if __name__ == "__main__":

    test_claims = [
        "According to PLFS 2022-23, the all-India "
        "unemployment rate for persons aged 15 years "
        "and above under usual status (ps+ss) was 3.2%.",

        "The unemployment rate in India was 5.2% in 2022-23.",

        "According to PLFS 2023-24, the rural unemployment "
        "rate for females was 4.4%.",

        "The LFPR for males in urban India was 75.6% in 2023-24.",

        "The WPR for persons was 56.0% in 2023-24.",

        "The LFPR under CWS for persons aged 15 years "
        "and above was 58.9% in 2023-24.",

        "The unemployment rate was 3.2 percent in 2022/23.",

        "The LFPR and WPR were 60.1% and 56.0% respectively "
        "in 2022-23.",
    ]

    for index, claim in enumerate(test_claims, start=1):

        print("\n" + "=" * 60)
        print(f"TEST CASE {index}")
        print("CLAIM:", claim)

        result = parse_claim(claim)

        print("\nEXTRACTED DETAILS:")

        for key, value in result.items():
            print(f"{key}: {value}")
