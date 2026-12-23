"""Author a new holdout after v5 was exposed during C03 development."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evals/datasets/self_service_holdout_v5_vi.json"
DEST = ROOT / "evals/datasets/self_service_holdout_v6_vi.json"

# Dataset authoring substitutions, never used by the runtime resolver.
VALUES = {
    "ASIA": "AFRICA",
    "AMERICA": "EUROPE",
    "AFRICA": "ASIA",
    "FRANCE": "UNITED KINGDOM",
    "MEDIUM BURNISHED TIN": "LARGE ANODIZED STEEL",
    "Brand#42": "Brand#15",
    "SHIP": "RAIL",
    "4-NOT SPECIFIED": "1-URGENT",
    "R5": "R6",
}


def audit_retired_cases(cases: list[dict]) -> None:
    """Reject exact question and oracle repetitions from exposed datasets."""
    def fingerprint(case: dict) -> tuple[str, tuple[str, ...]]:
        def normalize(text: str) -> str:
            return " ".join(text.casefold().split())

        return (
            normalize(case["question"]),
            tuple(normalize(query["sql"]) for query in case.get("oracle_queries", [])),
        )

    for path in sorted((ROOT / "evals/datasets").glob("self_service_*.json")):
        if path == DEST:
            continue
        previous = json.loads(path.read_text(encoding="utf-8-sig"))
        if "cases" not in previous:
            continue
        exposed = {fingerprint(case) for case in previous["cases"]}
        duplicates = [case["id"] for case in cases if fingerprint(case) in exposed]
        if duplicates:
            raise ValueError(f"Exposed cases in {path.name}: {duplicates}")


def rotate(value: object, year_shift: int) -> object:
    """Rotate questions and their oracle specifications together."""
    if isinstance(value, str):
        pattern = r"199\d|" + "|".join(
            re.escape(key) for key in sorted(VALUES, key=len, reverse=True)
        )
        return re.sub(
            pattern,
            lambda match: str(int(match.group()) + year_shift)
            if match.group().isdigit()
            else VALUES[match.group()],
            value,
        )
    if isinstance(value, list):
        return [rotate(item, year_shift) for item in value]
    if isinstance(value, dict):
        return {key: rotate(item, year_shift) for key, item in value.items()}
    return value


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    data = dict(source)
    data["cases"] = []
    shifts: dict[str, int] = {}
    for case in source["cases"]:
        years = re.findall(r"\b199\d\b", case["question"])
        if years and case["chain_id"] not in shifts:
            shifts[case["chain_id"]] = -3 if int(years[0]) >= 1997 else 2
    for case in source["cases"]:
        # Apply one offset to the entire conversation, including inherited scope.
        data["cases"].append(rotate(case, shifts.get(case["chain_id"], 2)))
    # Author new scopes for the three cases whose rotated inputs remain unchanged.
    for case in data["cases"]:
        if case["id"] == "R6-12":
            case["question"] = case["question"].replace("bảy", "tám")
            query = case["oracle_queries"][0]
            query["sql"] = query["sql"].replace("LIMIT 7", "LIMIT 8")
            query["rank_limit"] = 8
        elif case["id"] == "R6-26":
            case["question"] = "Doanh thu gồm thuế thay đổi thế nào so với kỳ liền trước?"
        elif case["id"] == "R6-C4-T2":
            case["question"] = "Giữ lọc thương hiệu, chuyển sang nhóm theo vùng nhà cung cấp."
            query = case["oracle_queries"][0]
            query["sql"] = (
                query["sql"].replace("sn.n_name AS supplier_nation", "sr.r_name AS supplier_region")
                .replace("GROUP BY sn.n_name", "WHERE p.p_brand='Brand#15' GROUP BY sr.r_name")
            )
            query["columns"][0]["name"] = "supplier_region"
    data["name"] = "self-service-holdout-v6"
    audit_retired_cases(data["cases"])
    DEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
