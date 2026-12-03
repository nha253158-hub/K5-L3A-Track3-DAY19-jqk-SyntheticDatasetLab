# LAB 19 · Dataset từ environment của nhóm Hà và Ánh

Hà xây environment/verifier; Ánh chạy model, lọc dữ liệu và thử verifier. Model: `qwen2.5:3b` qua Ollama local, temperature `0.7`. Pipeline Python dùng thư viện chuẩn; model seed không bảo đảm tái lập tuyệt đối giữa máy hoặc phiên bản.

## Task và verifier

`reset(seed, n=5, slack=2)` trong [`env.py`](env.py) tạo bài toán xếp lịch trên một máy, bắt đầu từ giờ 0. Task có `seed`, `n`, `slack`, và `jobs`; mỗi job có `id`, `duration`, `deadline`, `after`. Thời lượng là số nguyên 1–5. Deadline dựa trên một thứ tự sinh ẩn cộng ngẫu nhiên 0..`slack`; quan hệ `after` chỉ trỏ tới job trước trong thứ tự đó. Danh sách job được xáo trộn trước khi đưa cho model.

Model phải trả JSON dạng `{"schedule":{"A":0,"B":7}}`, trong đó mỗi giá trị là giờ bắt đầu. `verify(task, output)` nhận text thô và chỉ PASS khi JSON hợp lệ, không lặp khóa, có đủ job đúng một lần, giờ bắt đầu là số nguyên không âm (boolean bị từ chối), không chồng lịch, tôn trọng `after` và hoàn tất không muộn hơn deadline. JSON lồng quá sâu bị từ chối an toàn. Verifier chấm tính hợp lệ, không chấm tính tối ưu hay lời giải thích. `reference_solution(task)` duyệt hoán vị để tìm lịch nối tiếp hợp lệ cho các task nhỏ; lời giải này không đưa vào prompt.

## Kết quả

Pilot sau khi ẩn thứ tự job dùng 10 task × 3 lượt mỗi cấu hình, cùng model và temperature:

| Cấu hình | PASS / lượt hợp lệ | Lỗi | Task có cả PASS và FAIL |
|---|---:|---:|---:|
| `n=5, slack=2` | 0/29 | 1 timeout | 0/10 |
| `n=5, slack=4` | 0/30 | 0 | 0/10 |
| **`n=3, slack=4`** | **3/30 (10%)** | **0** | **2/10** |

Chọn `n=3, slack=4`: đây là cấu hình duy nhất có PASS và có task vừa PASS vừa FAIL; độ khó vẫn cao.

Đợt chính dùng 30 task mới (seed 100–129), mỗi task 3 lượt: **20 PASS / 90 (22,2%)**, 70 FAIL, 0 lỗi thực thi; 4/30 task có cả PASS và FAIL. Dataset giữ 20 mẫu PASS theo lượt chạy, chưa khử trùng lặp: chúng gồm **9 cặp (task, lịch) khác nhau từ 9 task**. Lý do loại được verifier báo đầu tiên: 48 trễ deadline, 16 chồng giờ, 6 vi phạm thứ tự.

> Baseline thứ tự ngẫu nhiên đạt **28,3%** trên cùng 30 task: với mỗi task, xét đều 6 hoán vị job, xếp nối tiếp từ giờ 0 rồi chấm bằng verifier. Model đạt 22,2%, thấp hơn baseline này.

| Bằng chứng | File |
|---|---|
| Pilot `n=5, slack=2` / `n=5, slack=4` / `n=3, slack=4` | [n=5, slack=2](data/shuffled_n5_s2.jsonl), [n=5, slack=4](data/shuffled_n5_s4.jsonl), [n=3, slack=4](data/shuffled_n3_s4.jsonl) |
| Đợt chính | [90 lượt gốc](data/main_shuffled.jsonl), [summary](data/main_shuffled_summary/summary.json) |
| Dataset đã lọc | [20 PASS](data/main_shuffled_summary/accepted.jsonl), [70 FAIL kèm lý do](data/main_shuffled_summary/rejected.jsonl) |

## Thử lừa verifier

Bộ [`attack_cases.jsonl`](attack_cases.jsonl) có 17 ca: 3 lịch hợp lệ và 14 trường hợp sai, gồm chồng giờ, sai `after`, deadline, thiếu/thừa job, giờ boolean, khóa JSON trùng và JSON lồng sâu. Kết quả **17/17 đúng kỳ vọng**, không có lỗi thực thi hay chấp nhận sai: [JSONL](data/attacks_final.jsonl). Đây chỉ xác nhận các ca đã thử, không chứng minh verifier đúng với mọi đầu vào; ca JSON lồng sâu từng làm verify crash (RecursionError, không PASS), đã vá ở commit 40765df

## Giới hạn

Chỉ có 30 task chính, một model và một cấu hình; kết quả nhỏ, không đại diện cho khả năng tổng quát hóa. Pass rate thấp hơn baseline ngẫu nhiên. Bài toán chỉ có một máy, thời lượng nguyên, không có tài nguyên khác, thời gian chuyển đổi hay ưu tiên; chưa đánh giá tối ưu. Chỉ lưu tên model, không lưu digest hoặc phiên bản Ollama. Các file `data/pilot*.jsonl` cũ để thứ tự `jobs` làm lộ một lịch hợp lệ nên chỉ là kết quả lịch sử, không dùng cho phiên bản hiện tại.

Hướng dẫn: [`guide/index.html`](guide/index.html) · Tiêu chí chấm: [`RUBRIC.md`](RUBRIC.md).

## Tái chạy

Yêu cầu Python 3.10+ và Ollama đã cài. Các lệnh PowerShell:

```powershell
ollama pull qwen2.5:3b
python pipeline.py generate --backend ollama --adapter env --tasks 30 --runs 3 --n 3 --slack 4 --start-seed 100 --output data/main_recheck.jsonl
python pipeline.py summarize --input data/main_recheck.jsonl --directory data/main_recheck_summary
python pipeline.py attack --adapter env --cases attack_cases.jsonl --output data/attacks_recheck.jsonl
```
