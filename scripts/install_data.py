import duckdb

con = duckdb.connect()

# Kích hoạt module TPC-H
con.execute("INSTALL tpch; LOAD tpch;")

# Sinh dữ liệu: sf = 0.01 (~15MB dev/test), sf = 0.1 (~80-120MB demo), hoặc sf = 1 (~1GB dữ liệu chuẩn)
con.execute("CALL dbgen(sf = 0.1);")

# Xuất dữ liệu ra định dạng PARQUET vào thư mục 'data' để nạp nhanh vào kho dữ liệu khi cần
con.execute("EXPORT DATABASE 'data' (FORMAT PARQUET);")

print("Đã tạo xong 8 bảng dữ liệu TPC-H dạng PARQUET trong thư mục 'data'!")
