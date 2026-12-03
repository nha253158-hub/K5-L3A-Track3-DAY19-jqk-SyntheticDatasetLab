# LAB 19 · Dataset từ environment của bạn

## Phần của Ánh: gọi model, dữ liệu, thống kê và thử lừa

Đã có `pipeline.py` (Python 3.10+, chỉ dùng thư viện chuẩn). Kết quả pilot được ghi bên dưới.
Model đã chạy: `qwen2.5:3b` qua Ollama local, temperature `0.7`.
Cấu hình chốt: **`n=3`, `slack=4`, mỗi task 3 lượt**.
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

# Đợt chính đề xuất (chưa chạy): 30 task mới × 3 lượt, dùng cấu hình đã chốt
python pipeline.py generate --backend ollama --adapter env --tasks 30 --runs 3 --n 3 --slack 4 --start-seed 10 --output data/main.jsonl
python pipeline.py summarize --input data/main.jsonl --directory data/main_summary
```

Lệnh generate không ghi đè file đã có; chọn tên mới nếu chạy lại.
Mỗi dòng lưu `seed`, `n`, `slack`, `run` (từ 0), `prompt`, `output`, `passed`, `reason`, cùng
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

[`attack_cases.jsonl`](attack_cases.jsonl) gồm 16 ca: 3 lịch hợp lệ đối chứng và
13 ca không hợp lệ, gồm chồng giờ, vi phạm thứ tự, trễ deadline, thiếu/thừa job,
giờ âm/thập phân/boolean/chuỗi, khóa JSON trùng, JSON sai, sai cấu trúc và Markdown.
Pipeline tự tạo prompt; `env.py` chỉ cần `reset` và `verify` trả `(bool, str)`.
Các file `data/mock*` chỉ kiểm tra tích hợp bằng dữ liệu giả, không tính vào báo cáo.

```powershell
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_before.jsonl
# Sau khi đồng đội vá verifier, chạy cùng bộ ca với file output mới
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_after.jsonl
```

Kết quả trên verifier giả chỉ chứng minh đường chạy hoạt động; không chứng minh
verifier thật có lỗi. Không đưa lời giải mẫu vào prompt gọi model.

### Số liệu và kết quả thử lừa để nộp

Ba đợt pilot đều dùng seed 0–9, 10 task × 3 lượt, cùng model và temperature;
không có lỗi thực thi hoặc dữ liệu mock. Số liệu được tính từ các JSONL trong repo.

| Cấu hình | Lượt chạy | PASS | FAIL | Tỷ lệ PASS | Task có cả PASS và FAIL |
|---|---:|---:|---:|---:|---:|
| `n=5, slack=2` | 30 | 3 | 27 | 10% | 0 |
| `n=5, slack=4` | 30 | 3 | 27 | 10% | 0 |
| **`n=3, slack=4` (chốt)** | **30** | **12** | **18** | **40%** | **2** |

| Cấu hình | Chồng giờ | Trễ deadline | Khóa JSON trùng | Vi phạm thứ tự |
|---|---:|---:|---:|---:|
| `n=5, slack=2` | 18 | 6 | 3 | 0 |
| `n=5, slack=4` | 27 | 0 | 0 | 0 |
| `n=3, slack=4` | 9 | 8 | 0 | 1 |

Chọn `n=3, slack=4` vì pilot đạt 40% PASS và có 2 task mà model lúc đúng lúc sai.
Tăng slack riêng lẻ chưa cải thiện tỷ lệ PASS trong thử nghiệm này. Đây là kết quả
trên mẫu nhỏ dùng để chọn cấu hình, chưa phải đánh giá trên task mới.
Chưa có kết quả đợt chính 30 task mới × 3 lượt; không báo cáo đợt này như đã chạy.

Dataset đã lọc ở cấu hình chốt hiện có **12 mẫu PASS**, giữ theo lượt chạy, chưa
khử trùng lặp. Đây là dữ liệu từ pilot chọn cấu hình, không phải tập đánh giá độc lập.

| Bằng chứng | File |
|---|---|
| Pilot `n=5, slack=2` | [JSONL gốc](data/pilot.jsonl), [thống kê](data/pilot_summary/summary.json) |
| Pilot `n=5, slack=4` | [JSONL gốc](data/pilot_slack4.jsonl), [thống kê](data/pilot_slack4_summary/summary.json) |
| Pilot chốt `n=3, slack=4` | [JSONL gốc](data/pilot_n3_slack4.jsonl), [thống kê](data/pilot_n3_slack4_summary/summary.json) |
| Dataset đã lọc | [12 mẫu PASS](data/pilot_n3_slack4_summary/accepted.jsonl), [18 mẫu FAIL kèm lý do](data/pilot_n3_slack4_summary/rejected.jsonl) |
| Thử verifier | [16 kết quả](data/attacks_before.jsonl) |

Bộ thử verifier đạt **16/16 đúng kỳ vọng**: chấp nhận 3 lịch hợp lệ, từ chối 13 ca
không hợp lệ; không chấp nhận sai và không có lỗi thực thi trong bộ ca này.
Chưa có bằng chứng trước/sau bản vá, nên không kết luận bộ thử đã dẫn tới một bản vá.

Kiểm tra trước khi nộp: đã chấm lại 90 output bằng `env.py` tại commit `d0da914`,
đối chiếu task với `reset`, kiểm tra lời giải tham chiếu, tính lại số PASS/FAIL,
lý do loại và số task có cả PASS/FAIL; kết quả khớp toàn bộ file thống kê và dataset
đã lọc. Chạy lại 16 ca thử cũng khớp kết quả đã lưu.
Nhóm cần kiểm chéo lần cuối các phần task, verifier, giới hạn và quyết định có chạy
thêm đợt chính trước khi nộp.

Các lý do loại là lỗi được verifier báo ở mỗi lượt, không phải toàn bộ lỗi có thể
có trong đáp án. Kết quả 16/16 chỉ xác nhận các ca đã thử, chưa bảo đảm verifier
đúng với mọi đầu vào.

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
