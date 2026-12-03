# LAB 19 · Dataset từ environment của bạn

## Tổng quan và phân công nhóm

Đã có `pipeline.py` (Python 3.10+, chỉ dùng thư viện chuẩn). Kết quả pilot và đợt chính được ghi bên dưới.
Phân công: Hà làm environment, verifier và lời giải mẫu; Chử Thị Ánh làm phần gọi
model, dữ liệu, thống kê và thử lừa. Nhóm dùng Codex hỗ trợ viết code, kiểm tra
dữ liệu và biên soạn README; các thành viên chịu trách nhiệm kiểm tra kết quả.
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

# Tái chạy đợt chính vào file mới: 30 task × 3 lượt, seed 100–129
python pipeline.py generate --backend ollama --adapter env --tasks 30 --runs 3 --n 3 --slack 4 --start-seed 100 --output data/main_shuffled_recheck.jsonl
python pipeline.py summarize --input data/main_shuffled_recheck.jsonl --directory data/main_shuffled_recheck_summary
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
python pipeline.py reverify --adapter env --input data/main_shuffled.jsonl --output data/main_reverified.jsonl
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

### Pilot sau khi sửa lộ thứ tự job

Commit `fbbc1ab` xáo trộn danh sách `jobs` sau khi sinh task. Chạy lại ba pilot
trên seed 0–9, mỗi cấu hình 10 task × 3 lượt, cùng model và temperature.

| Cấu hình | Tổng lượt | PASS | FAIL | Lỗi | Tỷ lệ PASS | Task có cả PASS/FAIL |
|---|---:|---:|---:|---:|---:|---:|
| `n=5, slack=2` | 30 | 0 | 29 | 1 | 0% (0/29) | 0 |
| `n=5, slack=4` | 30 | 0 | 30 | 0 | 0% | 0 |
| **`n=3, slack=4` (chốt)** | **30** | **3** | **27** | **0** | **10%** | **2** |

Lỗi duy nhất là timeout khi gọi model, không tính là đáp án FAIL. Chốt `n=3,
slack=4` vì đây là cấu hình duy nhất trong ba cấu hình có PASS và task cho cả
PASS lẫn FAIL; độ khó vẫn cao. Không dùng kết quả đợt chính để chọn lại cấu hình.

### Kết quả đợt chính và dataset nộp

Đợt chính dùng **30 task mới, seed 100–129**, mỗi task 3 lượt: **90 lượt**,
**20 PASS (22,22%)**, **70 FAIL**, **0 lỗi thực thi**. Có **4/30 task** xuất hiện
cả PASS và FAIL. Các lý do loại gồm **48 trễ deadline**, **16 chồng giờ** và
**6 vi phạm thứ tự**. Đây là lỗi đầu tiên verifier báo, không phải mọi lỗi trong đáp án.

Dataset nộp gồm **20 mẫu PASS theo lượt chạy, chưa khử trùng lặp**, lấy riêng từ
đợt chính; 70 mẫu FAIL kèm lý do được lưu để đối chiếu. Không gộp pilot hoặc mock
vào số liệu đợt chính.

| Bằng chứng | File |
|---|---|
| Pilot `n=5, slack=2` mới | [JSONL](data/shuffled_n5_s2.jsonl), [thống kê](data/shuffled_n5_s2_summary/summary.json), [lỗi timeout](data/shuffled_n5_s2_summary/errors.jsonl) |
| Pilot `n=5, slack=4` mới | [JSONL](data/shuffled_n5_s4.jsonl), [thống kê](data/shuffled_n5_s4_summary/summary.json) |
| Pilot `n=3, slack=4` mới | [JSONL](data/shuffled_n3_s4.jsonl), [thống kê](data/shuffled_n3_s4_summary/summary.json) |
| Đợt chính | [90 lượt gốc](data/main_shuffled.jsonl), [thống kê](data/main_shuffled_summary/summary.json) |
| Dataset nộp | [20 mẫu PASS](data/main_shuffled_summary/accepted.jsonl), [70 mẫu FAIL](data/main_shuffled_summary/rejected.jsonl) |
| Thử verifier hiện tại | [16 kết quả](data/attacks_shuffled.jsonl) |

Đã đối chiếu task với `reset`, chấm lại các output có trạng thái hợp lệ bằng
`env.py` tại commit `fbbc1ab`, và kiểm tra dataset lọc, lý do loại, số task có cả
PASS/FAIL của 180 lượt mới; kết quả khớp dữ liệu đã lưu.

Bộ thử verifier chạy lại đạt **16/16 đúng kỳ vọng**: chấp nhận 3 lịch đối chứng,
từ chối 13 ca không hợp lệ, không có lỗi thực thi hoặc chấp nhận sai trong bộ ca.
Kết quả chỉ xác nhận các ca đã thử, không chứng minh verifier đúng với mọi đầu vào.
Không có bằng chứng trước/sau một bản vá verifier, nên không kết luận đã vá lỗi
verifier từ bộ thử này; bản sửa thứ tự job là thay đổi bộ sinh task.

### Lịch sử trước khi sửa (không dùng để chốt cấu hình hoặc làm dataset nộp)

Các file `data/pilot*.jsonl` cũ dùng thứ tự `jobs` làm lộ một lịch hợp lệ.
Ba cấu hình `n=5, slack=2`; `n=5, slack=4`; `n=3, slack=4` từng đạt lần lượt
3/30 (10%), 3/30 (10%), 12/30 (40%). Đây là số liệu lịch sử có gợi ý lời giải,
không so sánh như kết quả trên cùng một phiên bản environment với đợt mới.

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
Các file `data/pilot*.jsonl` là kết quả lịch sử, được tạo trước khi xáo trộn
danh sách job. Dùng các file `data/shuffled_*` để chọn cấu hình cho phiên bản hiện tại.

### Verifier

`verify(task, output)` nhận text thô và trả `(passed, reason)`. PASS yêu cầu JSON
hợp lệ với đúng khóa `schedule`, đủ ID job, giờ bắt đầu là số nguyên không âm,
không trùng/thiếu/thừa job, không chồng lịch, tôn trọng `after` và hoàn thành
trước hoặc đúng deadline. `reference_solution(task)` duyệt các hoán vị để tìm
một lịch nối tiếp hợp lệ làm lời giải tham chiếu. Task này hữu ích để đo khả năng model tuân thủ
đồng thời các ràng buộc có thể kiểm chứng bằng code.

### Giới hạn

Task nhỏ, thời lượng nguyên và chỉ có một máy; chưa mô hình hóa tài nguyên khác,
thời gian chuyển đổi, ưu tiên hay nhiều nghiệm tối ưu. Lời giải tham chiếu không
được đưa vào prompt; thứ tự `jobs` hiện được xáo trộn để bỏ gợi ý trực tiếp từ
thứ tự sinh. Deadline và quan hệ `after` vẫn có thể cung cấp tín hiệu về thứ tự,
đây là thông tin hợp lệ của bài toán. Số task còn nhỏ, chưa đánh giá tổng quát hóa
trên bài toán thực tế hoặc các họ ràng buộc khác.
Chỉ lưu tên model, chưa lưu digest model hay phiên bản Ollama; chưa bảo đảm tái lập
chính xác trên máy khác. Verifier kiểm tra tính hợp lệ của lịch, không đánh giá
tính tối ưu hoặc chất lượng giải thích; JSON sai định dạng bị loại.
Chạy lại bộ 16 ca sau khi xáo trộn thứ tự jobs: [kết quả](data/attacks_after_order_shuffle.jsonl), 16/16 đúng kỳ vọng.

Hướng dẫn gốc: mở [`guide/index.html`](guide/index.html) bằng trình duyệt (offline).
Tiêu chí chấm: [`RUBRIC.md`](RUBRIC.md).
