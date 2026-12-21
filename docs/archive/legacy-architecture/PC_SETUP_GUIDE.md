# HƯỚNG DẪN THIẾT LẬP VÀ VẬN HÀNH HỆ THỐNG TRÊN MÁY TÍNH MỚI (PC SETUP GUIDE)

> **Mục tiêu**: Hướng dẫn chi tiết từng bước để clone repository từ branch `feature/tpc-h`, phục hồi đầy đủ các AI Agent Skills, cấu hình môi trường, khởi tạo cơ sở dữ liệu TPC-H 8 bảng, và khởi chạy hoàn chỉnh toàn bộ pipeline Full-stack (Backend FastAPI + Frontend Next.js + Benchmark Testing) trên PC Windows 10/11.

---

## 1. YÊU CẦU TIÊN QUYẾT TRÊN PC (PREREQUISITES)

Trước khi bắt đầu, đảm bảo PC của bạn đã cài đặt các công cụ sau:

1. **Git for Windows**:
   - Tải từ: [git-scm.com](https://git-scm.com/)
   - Khi cài đặt, chọn tùy chọn tích hợp Git Bash / Command Prompt / PowerShell.
2. **Python 3.11.x (Khuyến nghị 3.11.9)**:
   - Tải từ: [python.org](https://www.python.org/downloads/)
   - **CỰC KỲ QUAN TRỌNG**: Tích chọn checkbox **"Add python.exe to PATH"** trước khi nhấn Install.
   - Mở PowerShell kiểm tra:
     ```powershell
     python --version
     # Kết quả: Python 3.11.x
     ```
3. **Node.js (v18.x hoặc v20.x LTS)**:
   - Tải từ: [nodejs.org](https://nodejs.org/)
   - Mở PowerShell kiểm tra:
     ```powershell
     node -v
     npm -v
     ```
4. **Visual Studio Code (VS Code)**:
   - Tiện ích mở rộng khuyến nghị: *Python*, *Pylance*, *Ruff*, *Tailwind CSS IntelliSense*, *GitLens*.
5. **(Khuyến nghị) Visual C++ Redistributable**:
   - Một số thư viện C-extension như `duckdb` hoặc `pyarrow` có thể cần: tải Microsoft Visual C++ 2015-2022 Redistributable (x64).

---

## 2. CLONE REPOSITORY & CHUYỂN BRANCH

Mở **PowerShell** trên PC, điều hướng đến thư mục làm việc mong muốn (ví dụ `D:\Projects` hoặc `C:\Projects`):

```powershell
# 1. Clone repository về PC
git clone https://github.com/Bonkaaa/Text2SQL-AI-Agent.git

# 2. Di chuyển vào thư mục dự án
cd Text2SQL-AI-Agent

# 3. Kiểm tra các remote branch và checkout sang branch feature/tpc-h
git checkout feature/tpc-h

# 4. Xác nhận trạng thái branch
git status
# On branch feature/tpc-h
# Your branch is up to date with 'origin/feature/tpc-h'.
```

---

## 3. PHỤC HỒI AGENT SKILLS (.AGENTS/SKILLS) TỪ LAPTOP SANG PC

Vì thư mục `.agents/` (chứa 23 workspace skills gồm *academic-vietnamese*, *thesis-writing*, *ui-ux-pro-max*, *ponytail*, v.v.) được cấu hình bảo mật trong `.gitignore` và không đẩy lên Git public:

1. **Từ máy Laptop**:
   - File nén `agents_skills_backup.zip` đã được đóng gói sẵn ở thư mục gốc của repository trên Laptop (khoảng 1.6 MB).
   - Hãy copy file `agents_skills_backup.zip` từ Laptop sang PC thông qua **USB**, **Google Drive**, **Zalo**, hoặc mạng nội bộ (LAN).
2. **Trên PC**:
   - Đặt file `agents_skills_backup.zip` vào ngay **thư mục gốc** của repo (`Text2SQL-AI-Agent/agents_skills_backup.zip`).
   - Mở PowerShell tại thư mục gốc và chạy lệnh giải nén tự động:
     ```powershell
     python scripts/package_skills.py --unpack
     ```
   - Lệnh trên sẽ tự động giải nén và tái lập chính xác thư mục `.agents/skills` với đầy đủ 23 skills.
   - *(Lưu ý: 10 core skills phát triển hệ thống nằm trong thư mục `.agent/skills` đã được đồng bộ tự động qua Git)*.

---

## 4. THIẾT LẬP MÔI TRƯỜNG ẢO PYTHON VÀ CÀI ĐẶT THƯ VIỆN

Trên PowerShell tại thư mục gốc của dự án:

```powershell
# 1. Cho phép PowerShell chạy script (nếu gặp lỗi ExecutionPolicy)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

# 2. Tạo môi trường ảo Python 3.11
python -m venv .venv

# 3. Kích hoạt môi trường ảo
.venv\Scripts\Activate.ps1

# (Khi kích hoạt thành công, đầu dòng lệnh sẽ có tiền tố (.venv))

# 4. Nâng cấp pip và wheel lên phiên bản mới nhất
python -m pip install --upgrade pip setuptools wheel

# 5. Cài đặt toàn bộ dependencies backend
pip install -r requirements.txt

# 6. Cài đặt package ở chế độ Editable mode
pip install -e .
```

---

## 5. CẤU HÌNH BIẾN MÔI TRƯỜNG (.ENV)

Tạo file `.env` từ file mẫu `.env.example`:

```powershell
Copy-Item .env.example .env
```

Mở file `.env` bằng VS Code hoặc Notepad và cập nhật các thông số cần thiết:

```ini
# -------------------------------------------------------------
# 1. CHỌN LLM PROVIDER CHÍNH (gemini | openai | deepseek | mistral)
# -------------------------------------------------------------
LLM_PROVIDER=gemini

# Cấu hình Google Gemini (Khuyến nghị cho dự án hiện tại)
GEMINI_API_KEY=AIzaSy...your-actual-api-key...
GEMINI_TIER1_MODEL=gemini-1.5-pro
GEMINI_TIER2_MODEL=gemini-1.5-flash

# (Nếu dùng OpenAI)
# OPENAI_API_KEY=sk-...
# OPENAI_TIER1_MODEL=gpt-4o
# OPENAI_TIER2_MODEL=gpt-4o-mini

# (Nếu dùng DeepSeek)
# DEEPSEEK_API_KEY=sk-...
# DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
# DEEPSEEK_TIER1_MODEL=deepseek-reasoner
# DEEPSEEK_TIER2_MODEL=deepseek-chat

# -------------------------------------------------------------
# 2. CẤU HÌNH CƠ SỞ DỮ LIỆU & KHO DỮ LIỆU TPC-H
# -------------------------------------------------------------
DATABASE_URL=sqlite+aiosqlite:///./data/app.db
DUCKDB_PATH=./data/tpch.duckdb

# -------------------------------------------------------------
# 3. BẢO MẬT & JWT AUTHENTICATION
# -------------------------------------------------------------
JWT_SECRET_KEY=dev_super_secret_jwt_key_2026_change_in_prod
ADMIN_API_KEY=admin_secret_token_2026

# -------------------------------------------------------------
# 4. QUẢN TRỊ & GUARDRAILS (TPC-H GOVERNANCE)
# -------------------------------------------------------------
DEFAULT_ROW_LIMIT=1000
MAX_RETRIES=3
MAX_BYTES_SCANNED=1073741824
QUERY_TIMEOUT_SECONDS=30

# -------------------------------------------------------------
# 5. OBSERVABILITY & TRACING (Tùy chọn)
# -------------------------------------------------------------
LANGCHAIN_TRACING_V2=false
# LANGCHAIN_API_KEY=your-langsmith-key
# LANGCHAIN_PROJECT=text2sql-agent
```

### Kiểm tra kết nối LLM:
Sau khi lưu file `.env`, kiểm tra LLM đã nhận diện và hoạt động trơn tru:
```powershell
python scripts/test_llm.py
```

---

## 6. KHỞI TẠO CSDL CHUẨN TPC-H (DUCKDB) & PARQUET

Chạy script khởi tạo cơ sở dữ liệu TPC-H với 8 bảng chuẩn (Scale Factor = 0.1 cho môi trường Dev/Demo, dung lượng khoảng ~80-120MB):

```powershell
# Khởi tạo CSDL DuckDB TPC-H 8 bảng vào ./data/tpch.duckdb
python scripts/init_db.py --sf 0.1
```

Sau khi script hoàn tất, terminal sẽ in ra bảng thống kê số lượng dòng của 8 bảng TPC-H:
```text
[+] Khởi tạo thành công 8 bảng TPC-H!
==================================================
Tên bảng                                 Số dòng
--------------------------------------------------
  - nation                    :              25
  - region                    :               5
  - part                      :          20,000
  - supplier                  :           1,000
  - partsupp                  :          80,000
  - customer                  :          15,000
  - orders                    :         150,000
  - lineitem                  :         600,572
==================================================
Tổng cộng                     :         866,602
```

*(Tùy chọn)* Nếu muốn xuất thêm các file `.parquet` lưu trữ tĩnh vào thư mục `data/`:
```powershell
python scripts/install_data.py
```

---

## 7. THIẾT LẬP VÀ CÀI ĐẶT FRONTEND (NEXT.JS)

Hệ thống cung cấp giao diện Web người dùng hiện đại viết bằng Next.js (App Router), Tailwind CSS, Lucide icons và Recharts:

```powershell
# 1. Di chuyển vào thư mục frontend
cd src/frontend

# 2. Cài đặt các thư viện npm
npm install

# 3. Tạo file cấu hình biến môi trường frontend
# Nội dung file .env.local:
Set-Content -Path .env.local -Value "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1"

# 4. Quay lại thư mục gốc dự án
cd ../..
```

---

## 8. HƯỚNG DẪN KHỞI CHẠY TOÀN BỘ HỆ THỐNG FULL-STACK

Để vận hành đầy đủ hệ thống, mở **2 cửa sổ PowerShell riêng biệt**:

### Cửa sổ 1: Khởi chạy FastAPI Backend Server
```powershell
# Kích hoạt venv
.venv\Scripts\Activate.ps1

# Chạy server FastAPI qua uvicorn
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```
- **Backend API URL**: `http://localhost:8000`
- **Swagger UI Interactive Docs**: `http://localhost:8000/docs`
- **ReDoc API Spec**: `http://localhost:8000/redoc`

*(Lưu ý: Khi backend khởi chạy lần đầu tiên, file SQLite `data/app.db` sẽ tự động được sinh kèm tài khoản Admin mặc định: `admin` / mật khẩu cấu hình hoặc tạo mới qua `/api/v1/auth/register`)*.

### Cửa sổ 2: Khởi chạy Next.js Frontend Dev Server
```powershell
cd src/frontend
npm run dev
```
- **Giao diện Web UI**: `http://localhost:3000`
- Mở trình duyệt web truy cập `http://localhost:3000` để bắt đầu trò chuyện phân tích dữ liệu tự phục vụ với AI Agent.

---

## 9. KIỂM THỬ VÀ ĐÁNH GIÁ (VERIFICATION & EVALS)

### 9.1. Chạy bộ kiểm thử từng thành phần (Component Tests)
Hệ thống đã chuẩn hóa bộ kiểm thử 8 thành phần trọng yếu:
```powershell
python scripts/test_components/run_all.py
```
Bộ script sẽ kiểm tra lần lượt theo kiến trúc Agent:
1. `01_test_api_endpoints.py`: Cổng giao tiếp & các API endpoints FastAPI (kèm chế độ In-Memory TestClient).
2. `02_test_preflight_gatekeeper.py`: Vành đai phòng vệ cửa vào (Tier 1 Regex Guard & Tier 2 LLM Clarification).
3. `03_test_supervisor_orchestrator.py`: Điều phối tổng thể Master Deep Agent Supervisor (TodoList & Memory).
4. `04_test_consultation_agent.py`: Nhánh tác tử tư vấn metadata, schema từ điển và xã giao (0 SQL).
5. `05_test_analytics_subgraph.py`: Nhánh đồ thị phân tích dữ liệu đa nhiệm tự trị LangGraph (Planning & Hydration).
6. `06_test_schema_retriever.py`: Cắt tỉa lược đồ 8 bảng TPC-H, BFS Bridge Tables và đối soát literal.
7. `07_test_sql_generator.py`: Tác tử sinh truy vấn SQL chuẩn DuckDB TPC-H và tự sửa lỗi khi có feedback.
8. `08_test_control_pipeline.py`: Vành đai kiểm duyệt tất định (AST sqlglot, RBAC PII Masking, Cost Guard, Warehouse DuckDB).

### 9.2. Chạy toàn bộ Unit Tests với Pytest
```powershell
# Chạy tất cả unit tests
pytest tests/ -v

# Chạy có báo cáo độ phủ mã nguồn (coverage)
pytest tests/ --cov=src --cov-report=term-missing
```

### 9.3. Chạy bộ đánh giá Spider-like Benchmark
Đo lường các chỉ số cốt lõi: **VSR** (Valid SQL Rate), **EX** (Execution Accuracy), và tỷ lệ tự sửa lỗi **Self-Correction Rate**:
```powershell
python -m evals.benchmark_runner --dataset evals/datasets/benchmark_vi.json
```

---

## 10. XỬ LÝ LỖI THƯỜNG GẶP TRÊN WINDOWS (TROUBLESHOOTING)

### 10.1. Lỗi `Activate.ps1 cannot be loaded because running scripts is disabled`
- **Nguyên nhân**: Chính sách bảo mật ExecutionPolicy mặc định của PowerShell chặn chạy script `.ps1`.
- **Khắc phục**: Mở PowerShell và chạy:
  ```powershell
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
  ```

### 10.2. Lỗi xung đột tiến trình / Port 8000 hoặc Port 3000 đang bận
- Tìm tiến trình đang chiếm cổng:
  ```powershell
  Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess
  ```
- Dừng tiến trình đó nếu cần:
  ```powershell
  Stop-Process -Id <PID> -Force
  ```

### 10.3. Lỗi DuckDB File Locked (`duckdb.IOException: Could not set lock on file`)
- **Nguyên nhân**: Có một tiến trình Python hoặc công cụ ngoài (DBeaver, DuckDB CLI) đang giữ khóa ghi độc quyền trên file `data/tpch.duckdb`.
- **Khắc phục**: Đóng các tiến trình Python cũ hoặc chuyển sang chế độ `read_only=True` khi kết nối.

### 10.4. Lỗi thiếu Microsoft C++ Build Tools khi cài đặt gói Python
- Tải bộ công cụ cài đặt nhanh từ Microsoft: [Visual Studio C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/).
- Chọn workload **"Desktop development with C++"** và cài đặt.

---

Chúc bạn thiết lập thành công và tiếp tục phát triển mượt mà trên PC mới! Nếu cần hỗ trợ thêm bất kỳ chi tiết nào, hãy kích hoạt Antigravity Agent trong IDE.
