# LAB 19 · Dataset từ environment của bạn

## Phần của Ánh: gọi model, dữ liệu, thống kê và thử lừa

Đã có `pipeline.py` (Python 3.10+, chỉ dùng thư viện chuẩn). Chưa có số liệu model thật.
Model dự kiến: `qwen2.5:3b` qua Ollama local; cần cài Ollama và tải model trước.
Không coi model seed là bảo đảm tái lập tuyệt đối giữa các phiên bản/phần cứng.

### Giao diện ghép với đồng đội

Đồng đội cung cấp `env.py`, hoặc một adapter có hai hàm:

```python
reset(seed: int, n: int = 5, slack: int = 2) -> dict  # task JSON-serializable, không đưa lời giải mẫu vào task
verify(task: dict, output: str) -> tuple[bool, str]  # (passed, reason)
```

`output` là chuỗi nguyên gốc model trả về. Adapter chịu trách nhiệm parse và gọi verifier.
Nếu API thực tế khác, viết wrapper với hai hàm trên. Mỗi lượt verify phải độc lập,
không thay đổi task dùng chung. Chốt schema task/output trước khi ghép.

### Chạy

```powershell
# Kiểm tra đường đi dữ liệu bằng model và verifier giả (không phải kết quả lab)
python pipeline.py generate --output data/mock.jsonl
python pipeline.py summarize --input data/mock.jsonl --directory data/mock_summary
python pipeline.py attack --adapter mock_environment --cases attack_cases.jsonl --output data/mock_attacks.jsonl

# Khi đã có Ollama và environment thật
ollama pull qwen2.5:3b
python pipeline.py generate --backend ollama --adapter env --tasks 10 --runs 3 --output data/pilot.jsonl
python pipeline.py summarize --input data/pilot.jsonl --directory data/pilot_summary

# Đợt chính: ví dụ 30 task mới × 3 lượt; điều chỉnh theo thời gian pilot thực tế
python pipeline.py generate --backend ollama --adapter env --tasks 30 --runs 3 --start-seed 10 --output data/main.jsonl
python pipeline.py summarize --input data/main.jsonl --directory data/main_summary
```

Lệnh generate không ghi đè file đã có; chọn tên mới nếu chạy lại.
Mỗi dòng lưu `seed`, `run` (từ 0), `prompt`, `output`, `passed`, `reason`, cùng
task, model seed, model, adapter, nhiệt độ, thời gian và trạng thái lỗi.
Thống kê loại toàn bộ lượt mock, tách lỗi model/verifier khỏi FAIL chấm được,
và xuất `accepted.jsonl`, `rejected.jsonl`, `errors.jsonl`, `summary.json`.
Pass rate = PASS / số lượt verifier trả kết quả hợp lệ; lỗi được đếm riêng.
Giữ nguyên JSONL gốc; mỗi đợt nên dùng một phiên bản verifier cố định và ghi lại commit.
Nếu verifier được vá, đánh giá lại toàn bộ output cũ với phiên bản mới trước khi báo cáo.

```powershell
python pipeline.py reverify --adapter env --input data/main.jsonl --output data/main_reverified.jsonl
python pipeline.py summarize --input data/main_reverified.jsonl --directory data/final_summary
```

### Thử lừa verifier

`attack_cases.jsonl`: 16 cases using the agreed jobs/duration/deadline/after schema.
Three valid controls; invalid overlap, precedence, late finish, missing/unknown job,
negative/float/bool/string time, duplicate key, invalid JSON, wrong shape, markdown.
Duplicate keys must be rejected to enforce exactly one entry per job.
Pipeline builds prompts; env.py only needs reset and verify returning (bool, str).
Mock verifier returns (False, "stub"). Old data/mock* files belong to the previous
JSON-only mock and are historical integration checks, never real model results.
JSONL includes seed, n, slack, run, model, prompt, output, passed, reason.
Pilot: --n 5 --slack 2. High pass rate: increase n or decrease slack;
low pass rate: decrease n or increase slack. Keep difficulty fixed within each batch.

```powershell
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_before.jsonl
# Sau khi đồng đội vá verifier, chạy cùng bộ ca với file output mới
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_after.jsonl
```

Kết quả trên verifier giả chỉ chứng minh đường chạy hoạt động; không chứng minh
verifier thật có lỗi. Không đưa lời giải mẫu vào prompt gọi model.

### Số liệu và kết quả thử lừa để nộp

Chưa chạy model/verifier thật nên chưa có pass rate hay dataset được xác nhận.
Sau khi chạy, điền số từ `summary.json`: số task, lượt/task, tổng lượt, PASS,
FAIL, lỗi, tỷ lệ PASS, số task có cả PASS và FAIL, lý do loại phổ biến.
Với từng ca thử lừa, ghi expected/actual, lý do, kết quả trước/sau bản vá;
báo cả lỗi verifier và ca chưa sửa được. Ghi rõ model, cấu hình và phiên bản verifier.

**Dựng một environment nhỏ có verifier, rồi dùng nó để sinh và lọc một dataset của riêng bạn.**

Đề tài, công cụ, model, ngôn ngữ, cách làm: bạn chọn. Không có starter pack, không có bước bắt buộc.
Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

![Task, environment, model, verifier, dataset; thử lừa verifier trước](assets/lab19-loop.svg)

## Hai phần

1. **Environment.** Một chỗ để model làm việc, và code biết thế nào là đúng.
   Tự hỏi: code chấm được không? Model có lúc đúng lúc sai không? Lừa được verifier không?
2. **Dataset.** Cho model chạy trong đó nhiều lần, giữ những gì verifier chấp nhận.

![Nhiều lượt chạy qua verifier; giữ một phần, phần bị loại có lý do](assets/lab19-funnel.svg)

### Vì sao chọn độ khó ở giữa

Task mà model luôn đúng hoặc luôn sai cho cùng một kết quả ở mọi lượt, nên verifier không phân biệt được gì.
Hình dưới tính tỉ lệ task có cả PASS lẫn FAIL theo pass rate *p* và số lượt *k*: `1 − pᵏ − (1 − p)ᵏ`.

![Tỉ lệ task có cả PASS lẫn FAIL theo pass rate và số lượt](assets/lab19-passrate.svg)

## Nộp ba thứ, kể cả những gì không chạy

![Ba thứ cần nộp: code, dataset, README](assets/lab19-deliverables.svg)

Miễn phí, máy chấm được, đo trung thực. Không cộng điểm cho dataset lớn. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Guide tương tác

Mở [`guide/index.html`](guide/index.html) trong trình duyệt (chạy offline): định hướng hai phần, vài trang
"hiểu thêm" có tương tác, công cụ, cách nộp, **24 tài liệu đọc thêm** và hỏi đáp.

[![Guide tương tác LAB 19](assets/guide-preview.png)](guide/index.html)

## Environment của nhóm Hà và Ánh

### Task

Đây là bài toán xếp lịch trên một máy. `reset(seed, n=5, slack=2)` trong
[`env.py`](env.py) tạo task có dạng `{"seed", "n", "slack", "jobs"}`.
Mỗi job có `id`, `duration`, `deadline` và danh sách `after`; output model cần
là JSON `{"schedule":{"A":0,"B":7}}`, trong đó giá trị là giờ bắt đầu.
Seed cố định cho task cố định. Thứ tự job trong task là thứ tự sinh ẩn; deadline
là thời điểm hoàn tất theo thứ tự đó cộng ngẫu nhiên từ 0 đến `slack`.
Thời lượng được lấy từ 1 đến 5; quan hệ `after` chỉ trỏ tới job đứng trước
trong thứ tự ẩn.

### Verifier

`verify(task, output)` nhận text thô và trả `(passed, reason)`. PASS yêu cầu JSON
hợp lệ với đúng khóa `schedule`, đủ ID job, giờ bắt đầu là số nguyên không âm,
không trùng/thiếu/thừa job, không chồng lịch, tôn trọng `after` và hoàn thành
trước hoặc đúng deadline. `reference_solution(task)` tạo lịch nối tiếp theo thứ
tự sinh để làm lời giải tham chiếu.

### Giới hạn

Task nhỏ, thời lượng nguyên và chỉ có một máy; chưa mô hình hóa tài nguyên khác,
thời gian chuyển đổi, ưu tiên hay nhiều nghiệm tối ưu. Lời giải tham chiếu dùng
thứ tự sinh ẩn, nên chỉ phục vụ kiểm tra task/verifier chứ không phải lời giải
mà model được cung cấp. Verifier kiểm tra tính hợp lệ của lịch, không đánh giá
tính tối ưu hoặc chất lượng giải thích; JSON sai định dạng bị loại.
