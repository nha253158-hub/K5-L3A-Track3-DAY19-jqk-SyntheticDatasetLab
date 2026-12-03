# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): jqk
- Lớp: `L3A`
- Nơi nộp: https://github.com/nha253158-hub/K5-L3A-Track3-DAY19-jqk-SyntheticDatasetLab
- Task nhóm chọn: xếp lịch trên một máy với deadline và quan hệ trước/sau

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên         | MSSV     | Vai                               |
| --: | ----------------- | -------- | --------------------------------- |
|   1 | Nguyễn Thị Thu Hà | 2A202603719 | Environment, verifier             |
|   2 | Chử Thị Ánh       | 2A202603360 | Dataset, thử lừa verifier, README |
|   3 |                   |          |                                   |

## Cá nhân

## NguyenThiThuHa-2A202603719

### Phần việc phụ trách

Phần 1 (environment, verifier): `env.py`.

### Đóng góp cụ thể

- `reset(seed, n, slack)` tạo task xếp lịch một máy; danh sách job được xáo trộn để không lộ thứ tự sinh. `reference_solution` tìm lịch hợp lệ.
- `verify(task, output)` kiểm: JSON đúng cấu trúc, không lặp khóa, đủ mỗi job một lần, giờ bắt đầu là số nguyên không âm, không chồng lịch, đúng `after`, kịp deadline.
- Ca thử lừa: JSON lồng quá sâu làm `verify` crash (`RecursionError`), không được PASS. Đã vá để trả FAIL kèm lý do (commit `40765df`).
- AI hỗ trợ: Codex (code, README), Claude (chia việc, rà soát, phát hiện ca JSON lồng sâu).

### Bằng chứng

- File: `env.py`, `attack_cases.jsonl`, `data/attacks_final.jsonl`.
- Commit: `d0da914`, `fbbc1ab`, `40765df`.
- Chạy lại (17/17 đúng kỳ vọng): `python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_team_check.jsonl`

## ChuThiAnh-2A202603360

### Phần việc phụ trách

Phần 2 (sinh, chấm, lọc) và thử lừa verifier: `pipeline.py`, `attack_cases.jsonl`, `data/`.

### Đóng góp cụ thể

- Viết pipeline gọi `qwen2.5:3b` qua Ollama, lưu JSONL, chấm bằng verifier, lọc và thống kê.
- Pilot 3 cấu hình, mỗi cấu hình 30 lượt (có 1 lỗi timeout); chọn `n=3, slack=4`.
- Đợt chính: sinh 90 lượt, giữ 20, loại 70 (48 trễ deadline, 16 chồng giờ, 6 sai thứ tự). 20 mẫu giữ lại gồm 9 cặp (task, lịch) khác nhau.
- Thử lừa verifier bằng 16 ca (chồng giờ, sai thứ tự, trễ deadline, thiếu/thừa job, sai kiểu, JSON lỗi): 16/16 đúng kỳ vọng.
- AI hỗ trợ: Codex (code, kiểm tra dữ liệu, README).

### Bằng chứng

- File: `pipeline.py`, `attack_cases.jsonl`, `data/main_shuffled.jsonl`, `data/main_shuffled_summary/`.
- Commit: `26f5c88`, `d6d192f`, `0ae5962`, `f2bba13`.
- Tính lại số liệu (90 lượt, giữ 20, loại 70): `python pipeline.py summarize --input data/main_shuffled.jsonl --directory data/team_check_summary`
