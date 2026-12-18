"""Automated verification of rubric-check scoring & grade boundaries."""
import re
from pathlib import Path

HTML = Path(__file__).resolve().parents[1].joinpath("index.html").read_text(encoding="utf-8")


def extract_ratios():
    m = re.search(r"var LEVELS\s*=\s*\[(.*?)\];", HTML, re.S)
    assert m, "LEVELS definition not found in index.html"
    ratios = [float(x) for x in re.findall(r"ratio:\s*([0-9.]+)", m.group(1))]
    assert len(ratios) == 4, f"Expected 4 levels, got {ratios}"
    return ratios


def extract_grade_thresholds():
    m = re.search(r"function gradeOf\(score\)\s*\{(.*?)\}", HTML, re.S)
    assert m, "gradeOf definition not found in index.html"
    body = m.group(1)
    pairs = re.findall(r'score\s*>=\s*(\d+)\)\s*return\s*\{\s*label:\s*"([^"]+)"', body)
    if not pairs:
        pairs = re.findall(r'if\s*\(score\s*>=\s*(\d+)\)\s*return\s*\{\s*label:\s*"([^"]+)"', body)
    return [(int(s), lbl) for s, lbl in pairs]


def rubric_score(criteria, ratios):
    got = 0.0
    max_assessed = 0.0
    for points, level in criteria:
        if level is None:
            continue
        got += points * ratios[level]
        max_assessed += points
    return round(got / max_assessed * 100) if max_assessed > 0 else None


def grade_of(score, thresholds):
    if score is None:
        return "미평가"
    for cutoff, label in thresholds:
        if score >= cutoff:
            return label
    return "E 예상"


def main():
    ratios = extract_ratios()
    thresholds = extract_grade_thresholds()
    assert thresholds == [(90, "A 예상"), (80, "B 예상"), (70, "C 예상"), (60, "D 예상")], thresholds

    assert rubric_score([(30, None), (70, None)], ratios) is None
    assert grade_of(None, thresholds) == "미평가"

    # All top level -> 100 (A)
    s_top = rubric_score([(40, 0), (60, 0)], ratios)
    assert s_top == 100 and grade_of(s_top, thresholds) == "A 예상", s_top

    # Weighted partial assessment
    s_mix = rubric_score([(50, 0), (50, 1), (20, None)], ratios)
    expected = round((50 * ratios[0] + 50 * ratios[1]) / 100 * 100)
    assert s_mix == expected, (s_mix, expected)

    # Boundary checks
    for sc, exp in [(90, "A 예상"), (89, "B 예상"), (80, "B 예상"), (79, "C 예상"), (70, "C 예상"), (69, "D 예상"), (60, "D 예상"), (59, "E 예상")]:
        assert grade_of(sc, thresholds) == exp, (sc, exp)

    print("rubric-check scoring tests passed:", ratios, thresholds)


if __name__ == "__main__":
    main()
