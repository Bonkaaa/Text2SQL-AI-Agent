"""Create a fresh C03 holdout after retiring v4 for development."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evals/datasets/self_service_holdout_v4_vi.json"
DEST = ROOT / "evals/datasets/self_service_holdout_v5_vi.json"

# Dataset authoring substitutions. Runtime resolution never reads this mapping.
VALUES = {
    "EUROPE": "ASIA",
    "ASIA": "AMERICA",
    "AMERICA": "AFRICA",
    "GERMANY": "FRANCE",
    "SMALL POLISHED COPPER": "MEDIUM BURNISHED TIN",
    "Brand#23": "Brand#42",
    "MAIL": "SHIP",
    "3-MEDIUM": "4-NOT SPECIFIED",
    "R4": "R5",
}

# Rephrase the recently investigated prompts while retaining their scope.
PARAPHRASES = {
    "Với khách thuộc ASIA, mỗi phân khúc có bao nhiêu đơn trong năm 1996?":
        "Trong năm 1996, hãy đếm số đơn theo từng phân khúc của khách ở ASIA.",
    "Tồn kho hiện tại của loại MEDIUM BURNISHED TIN có giá trị bao nhiêu theo nước nhà cung cấp?":
        "Với mặt hàng thuộc loại MEDIUM BURNISHED TIN, giá trị tồn kho hiện tại ở từng nước nhà cung cấp là bao nhiêu?",
    "Năm 1995, hàng xuất bằng SHIP mang lại doanh thu thuần bao nhiêu theo quốc gia khách?":
        "Cộng doanh thu thuần theo nước khách cho các dòng hàng xuất trong năm 1995 bằng phương thức SHIP.",
}


def rotate(value: object) -> object:
    """Apply the same substitutions to questions and oracle specifications."""
    if isinstance(value, str):
        pattern = r"199[3-7]|" + "|".join(
            re.escape(key) for key in sorted(VALUES, key=len, reverse=True)
        )
        return re.sub(
            pattern,
            lambda match: str(int(match.group()) + 1)
            if match.group().isdigit()
            else VALUES[match.group()],
            value,
        )
    if isinstance(value, list):
        return [rotate(item) for item in value]
    if isinstance(value, dict):
        return {key: rotate(item) for key, item in value.items()}
    return value


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    data = rotate(source)
    assert isinstance(data, dict)
    data["reference_date"] = source["reference_date"]
    for case in data["cases"]:
        case["question"] = PARAPHRASES.get(case["question"], case["question"])
    data["name"] = "self-service-holdout-v5"
    DEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
