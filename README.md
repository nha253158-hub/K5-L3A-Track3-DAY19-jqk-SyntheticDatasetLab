# LAB 19 · Dataset từ environment của bạn

## Phần của Chử Thị Ánh: gọi model, dữ liệu, thống kê và thử lừa

Đã có `pipeline.py` (Python 3.10+, chỉ dùng thư viện chuẩn). Kết quả pilot được ghi bên dưới.
Model đã chạy: `qwen2.5:3b` qua Ollama local, temperature `0.7`.
Cấu hình chốt: **`n=3`, `slack=4`, mỗi task 3 lượt**.
Không coi model seed là bảo đảm tái lập tuyệt đối giữa các phiên bản/phần cứng.

### Giao diện ghép với đồng đội

[`env.py`](env.py) cung cấp hai hàm:

```python
reset(seed: int, n: int = 5, slack: int = 2) -> dict  # task JSON-serializable, không đưa lời giải mẫu vào task
verify(task: dict, output: str) -> tuple[bool, str]  # (passed, reason)
```

`output` là chuỗi nguyên gốc model trả về. Adapter chịu trách nhiệm parse và gọi verifier.
Nếu API thực tế khác, viết wrapper với hai hàm trên. Mỗi lượt verify phải độc lập,
không thay đổi task dùng chung. Pipeline tự tạo prompt từ task.

### Chạy

```powershell
# Cài Ollama trước; tải model (chỉ cần tải một lần)
ollama pull qwen2.5:3b
# Chạy lại cấu hình chốt vào file mới, không ghi đè bằng chứng đã nộp
python pipeline.py generate --backend ollama --adapter env --tasks 10 --runs 3 --n 3 --slack 4 --output data/recheck.jsonl
python pipeline.py summarize --input data/recheck.jsonl --directory data/recheck_summary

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
Verifier giả hiện trả `(False, "stub")`. Các file `data/mock*` là kiểm tra tích hợp
ở các phiên bản khác nhau, không tính vào số liệu hoặc dataset thật.

```powershell
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_recheck.jsonl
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


## Environment của nhóm Hà và Ánh

### Task

Đây là bài toán xếp lịch trên một máy. `reset(seed, n=5, slack=2)` trong
[`env.py`](env.py) tạo task có dạng `{"seed", "n", "slack", "jobs"}`.
Mỗi job có `id`, `duration`, `deadline` và danh sách `after`; output model cần
là JSON `{"schedule":{"A":0,"B":7}}`, trong đó giá trị là giờ bắt đầu.
Seed cố định cho task cố định. Danh sách job được xáo trộn độc lập sau khi sinh;
deadline được tính theo thứ tự ẩn rồi cộng ngẫu nhiên từ 0 đến `slack`.
Thời lượng được lấy từ 1 đến 5; quan hệ `after` chỉ trỏ tới job đứng trước
trong thứ tự ẩn.

### Verifier

`verify(task, output)` nhận text thô và trả `(passed, reason)`. PASS yêu cầu JSON
hợp lệ với đúng khóa `schedule`, đủ ID job, giờ bắt đầu là số nguyên không âm,
không trùng/thiếu/thừa job, không chồng lịch, tôn trọng `after` và hoàn thành
trước hoặc đúng deadline. `reference_solution(task)` tạo lịch nối tiếp theo thứ
tự sinh để làm lời giải tham chiếu. Task này hữu ích để đo khả năng model tuân thủ
đồng thời các ràng buộc có thể kiểm chứng bằng code.

### Giới hạn

Task nhỏ, thời lượng nguyên và chỉ có một máy; chưa mô hình hóa tài nguyên khác,
thời gian chuyển đổi, ưu tiên hay nhiều nghiệm tối ưu. Lời giải tham chiếu không
được đưa trực tiếp vào prompt, nhưng thứ tự `jobs` được giữ theo thứ tự sinh và
cũng tạo thành một lịch nối tiếp hợp lệ. Vì danh sách này có trong prompt, model
có thể suy ra lời giải từ thứ tự; chưa có thử nghiệm xáo trộn để loại bỏ gợi ý này.
Chỉ lưu tên model, chưa lưu digest model hay phiên bản Ollama; chưa bảo đảm tái lập
chính xác trên máy khác. Verifier kiểm tra tính hợp lệ của lịch, không đánh giá
tính tối ưu hoặc chất lượng giải thích; JSON sai định dạng bị loại.

Hướng dẫn gốc: mở [`guide/index.html`](guide/index.html) bằng trình duyệt (offline).
Tiêu chí chấm: [`RUBRIC.md`](RUBRIC.md).
