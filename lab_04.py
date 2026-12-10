import re

_NUMBER_PATTERN = re.compile(
    r"(?<!\w)(?:\d{1,3}(?:[\s\u00a0,]\d{3})+|\d+)(?:[.,]\d+)?(?!\w)"
)


def _extract_raw_numbers(s: str) -> list[str]:
    """Повертає числові фрагменти з урахуванням валютних суфіксів/префіксів."""
    results: list[str] = []
    for match in _NUMBER_PATTERN.finditer(s):
        token = match.group(0)
        tail = s[match.end() : match.end() + 6].lstrip()
        # Відсікаємо типові одиниці не-ціни, якщо вони стоять одразу після числа
        if re.match(r"^(?:шт|кг|г|м|см|мм|л|мл)\b", tail, flags=re.IGNORECASE):
            continue
        results.append(token)
    return results


def _parse_float(token: str) -> float | None:
    cleaned = re.sub(r"[\s\u00a0]+", "", token.strip())
    if not cleaned:
        return None

    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts) == 2 and len(parts[1]) == 3 and parts[0] != "0":
            cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(",", ".")

    if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
        return None

    try:
        return float(cleaned)
    except ValueError:
        return None


def _to_int(val: float | None) -> int | None:
    if val is None:
        return None
    return int(val) if val.is_integer() else round(val)


def clean_price(text, kind: str):
    """kind "uah" повертає float або None; kind "range" повертає {"min": int | None, "max": int | None}."""
    if kind not in {"uah", "range"}:
        raise ValueError(f"Непідтримуваний kind: {kind!r}")

    if not isinstance(text, str):
        return None if kind == "uah" else {"min": None, "max": None}

    s = text.strip()
    if not s:
        return None if kind == "uah" else {"min": None, "max": None}

    if kind == "uah":
        tokens = _extract_raw_numbers(s)
        if not tokens:
            return None
        return _parse_float(tokens[0])

    # kind == "range"
    sep_match = re.search(r"\s*(?:[-–—]|\bдо\b)\s*", s, flags=re.IGNORECASE)
    if sep_match:
        left_tokens = _extract_raw_numbers(s[: sep_match.start()])
        right_tokens = _extract_raw_numbers(s[sep_match.end() :])

        min_val = _to_int(_parse_float(left_tokens[0])) if left_tokens else None
        max_val = _to_int(_parse_float(right_tokens[0])) if right_tokens else None
        return {"min": min_val, "max": max_val}

    tokens = _extract_raw_numbers(s)
    if not tokens:
        return {"min": None, "max": None}

    num = _to_int(_parse_float(tokens[0]))
    if re.search(r"\bвід\b", s, flags=re.IGNORECASE):
        return {"min": num, "max": None}
    if re.search(r"\bдо\b", s, flags=re.IGNORECASE):
        return {"min": None, "max": num}

    return {"min": num, "max": None}