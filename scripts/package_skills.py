"""Script hỗ trợ đóng gói và giải nén các AI Agent Skills (.agents/skills)

Cách dùng:
    1. Trên Laptop (đóng gói):
       python scripts/package_skills.py --pack
       (Tạo ra file 'agents_skills_backup.zip' ở thư mục gốc)

    2. Trên PC (sau khi copy file zip sang thư mục repo):
       python scripts/package_skills.py --unpack
       (Tự động giải nén lại vào thư mục .agents/skills)
"""

import argparse
import os
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ZIP_NAME = "agents_skills_backup.zip"
ZIP_PATH = ROOT_DIR / ZIP_NAME
AGENTS_DIR = ROOT_DIR / ".agents"


def pack_skills(output_path: Path = ZIP_PATH) -> None:
    if not AGENTS_DIR.exists():
        print(f"[!] Thư mục {AGENTS_DIR} không tồn tại!")
        return

    print(f"[*] Đang đóng gói thư mục '{AGENTS_DIR.name}' vào '{output_path.name}'...")
    # Tạo zip lưu cấu trúc .agents/...
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(AGENTS_DIR):
            for file in files:
                full_path = Path(root) / file
                rel_path = full_path.relative_to(ROOT_DIR)
                zf.write(full_path, rel_path)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"[+] Đã đóng gói thành công: {output_path.name} ({size_mb:.2f} MB)")
    print(f"[+] Bạn có thể copy file '{output_path.name}' sang PC (qua USB/Drive/LAN).")


def unpack_skills(input_path: Path = ZIP_PATH) -> None:
    if not input_path.exists():
        print(f"[!] Không tìm thấy file '{input_path.name}' tại {ROOT_DIR}!")
        print(
            f"[!] Vui lòng copy file '{input_path.name}' vào thư mục gốc của repo rồi chạy lại."
        )
        return

    print(f"[*] Đang giải nén '{input_path.name}' vào {ROOT_DIR}...")
    with zipfile.ZipFile(input_path, "r") as zf:
        zf.extractall(ROOT_DIR)

    print(f"[+] Đã phục hồi thành công thư mục '{AGENTS_DIR.name}' trên máy mới!")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Đóng gói và phục hồi AI Agent Skills (.agents)"
    )
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument(
        "--pack", action="store_true", help="Đóng gói thư mục .agents thành file zip"
    )
    group.add_argument(
        "--unpack", action="store_true", help="Giải nén file zip vào repo"
    )

    args = parser.parse_args()

    if args.unpack:
        unpack_skills()
    else:
        pack_skills()


if __name__ == "__main__":
    main()
