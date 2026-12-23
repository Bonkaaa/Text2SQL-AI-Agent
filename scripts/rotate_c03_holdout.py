"""Create the rotated C03 holdout from the retired v3 development cases."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evals/datasets/self_service_holdout_v3_vi.json"
DEST = ROOT / "evals/datasets/self_service_holdout_v4_vi.json"

REPLACEMENTS = {
    "1993": "1995",
    "1995": "1996",
    "1996": "1993",
    "1997": "1994",
    "AFRICA": "EUROPE",
    "EUROPE": "ASIA",
    "ASIA": "AMERICA",
    "FRANCE": "GERMANY",
    "LARGE ANODIZED STEEL": "SMALL POLISHED COPPER",
    "Brand#34": "Brand#23",
    "TRUCK": "MAIL",
    "2-HIGH": "3-MEDIUM",
}
QUESTIONS = [
    "Phân bố trạng thái của đơn hàng năm 1994? Cho số đơn ở mỗi trạng thái.",
    "Với khách thuộc EUROPE, mỗi phân khúc có bao nhiêu đơn trong năm 1995?",
    "Soạn bảng doanh thu sau chiết khấu theo vùng khách, lấy ngày xuất kho quý 3/1996.",
    "Tháng 3/1994, tổng doanh thu gồm thuế theo quốc gia nhà cung cấp là bao nhiêu, xét ngày nhận hàng?",
    "Nhóm tiền chiết khấu của đơn đặt năm 1995 theo loại linh kiện.",
    "Trong nửa cuối 1996, theo ngày xuất kho, hãy cho từng vùng nhà cung cấp số dòng trễ, tổng dòng và tỷ lệ.",
    "Xét hàng nhận quý 3/1993, tỷ lệ dòng trả theo phương thức vận chuyển ra sao?",
    "Thống kê doanh thu thuần từng tháng năm 1994 theo ngày đặt đơn.",
    "Đơn đặt nửa cuối 1996 phân theo mức ưu tiên có bao nhiêu?",
    "Theo thương hiệu, tính giá trị tồn kho hiện tại của nhà cung cấp thuộc AMERICA.",
    "Tồn kho hiện tại của loại SMALL POLISHED COPPER có giá trị bao nhiêu theo nước nhà cung cấp?",
    "Xếp bảy thương hiệu có giá trị tồn kho hiện tại cao nhất.",
    "Năm 1994, hàng xuất bằng MAIL mang lại doanh thu thuần bao nhiêu theo quốc gia khách?",
    "Chia số đơn năm 1995 của khách tại GERMANY theo phân khúc.",
    "Tính doanh thu gồm thuế theo thương hiệu của loại SMALL POLISHED COPPER, dựa vào ngày đặt trong 1994.",
    "Dùng ngày nhận hàng quý 4/1996 để nhóm tiền chiết khấu theo phương thức vận chuyển.",
    "Tỷ lệ giao trễ của hàng nhận năm 1994 theo quốc gia nhà cung cấp, chỉ hiện nhóm từ 500 dòng.",
    "Các vùng khách hàng có tỷ lệ dòng trả bao nhiêu với đơn đặt năm 1995?",
    "So sánh doanh thu thuần từng quý năm 1994 theo ngày xuất kho và nêu quý đứng đầu.",
    "Theo ngày đặt, đếm đơn của từng tháng năm 1995.",
    "Chọn bốn vùng nhà cung cấp có doanh thu gồm thuế thấp nhất của hàng nhận nửa cuối 1996, xếp tăng dần.",
    "Quý 3/1994 theo ngày xuất: cho doanh thu thuần và số đơn khác nhau theo nước nhà cung cấp.",
    "Xếp năm loại linh kiện theo tổng chiết khấu giảm dần của đơn đặt năm 1994.",
    "Nhóm giá trị tồn kho hiện tại của Brand#23 theo vùng nhà cung cấp.",
    "Năm 1995, đếm đơn 3-MEDIUM theo nước khách hàng và cho biết mức hoàn thành chỉ tiêu được giao.",
    "So với kỳ trước, doanh thu sau chiết khấu thay đổi ra sao?",
    "Với khách thuộc ASIA, cho số đơn theo trạng thái trong 1994.",
    "Giữ năm và nhóm, chuyển vùng khách sang AMERICA.",
    "Theo ngày xuất kho quý 3/1996, doanh thu thuần theo phương thức vận chuyển là bao nhiêu?",
    "Giữ kỳ và nhóm vừa rồi, dùng ngày nhận hàng.",
    "Tiền chiết khấu của đơn đặt quý 1/1994 theo thương hiệu.",
    "Giữ chỉ tiêu và kỳ, nhóm theo loại linh kiện.",
    "Giá trị tồn kho hiện tại của Brand#23 theo nước nhà cung cấp.",
    "Giữ nhóm nước nhà cung cấp và bỏ lọc thương hiệu.",
    "Cho tỷ lệ giao trễ của hàng nhận năm 1995 theo vùng nhà cung cấp.",
    "Giữ ngày nhận và nhóm vùng, đổi năm sang 1994.",
    "Trong đơn đặt nửa cuối 1996, chọn bốn phương thức có tỷ lệ dòng trả cao nhất, hòa thì xếp tên A–Z.",
    "Giữ phạm vi và công thức, lấy sáu phương thức đứng đầu.",
]


def rotate(value: object, year_shift: int = 0) -> object:
    """Replace catalog values and identifiers consistently in case data."""
    if isinstance(value, str):
        mapping = {**REPLACEMENTS, "R3": "R4"}
        pattern = r"\d{4}-\d{2}-\d{2}|" + "|".join(
            re.escape(key) for key in sorted(mapping, key=len, reverse=True)
        )

        def replace(match: re.Match[str]) -> str:
            token = match.group()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", token):
                return f"{int(token[:4]) + year_shift:04d}{token[4:]}"
            return mapping[token]

        return re.sub(pattern, replace, value)
    if isinstance(value, list):
        return [rotate(item, year_shift) for item in value]
    if isinstance(value, dict):
        return {key: rotate(item, year_shift) for key, item in value.items()}
    return value


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    cases = []
    for source_case in data["cases"]:
        sql = " ".join(q["sql"] for q in source_case["oracle_queries"])
        match = re.search(r"(\d{4})-\d{2}-\d{2}", sql)
        year = match.group(1) if match else None
        shift = int(REPLACEMENTS.get(year, year)) - int(year) if year else 0
        cases.append(rotate(source_case, shift))
    if len(cases) != len(QUESTIONS):
        raise ValueError("Question count differs from source")
    for case, question in zip(cases, QUESTIONS, strict=True):
        case["question"] = question
    data["name"] = "self-service-holdout-v4"
    data["cases"] = cases
    DEST.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
