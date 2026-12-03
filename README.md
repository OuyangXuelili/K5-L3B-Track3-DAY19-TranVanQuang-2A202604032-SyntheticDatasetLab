# Day 19 · Chọn hãng vận chuyển cho đơn hàng

Trần Văn Quang · 2A202604032 · L3B · Nhóm `TranVanQuang`

Một đơn hàng có khối lượng, yêu cầu giữ lạnh và ba báo giá giả lập. Mình chọn bài toán này vì hãng có giá niêm yết thấp nhất đôi khi không chở được đơn. Model nhận bảng báo giá rồi chọn `A`, `B`, `C` hoặc `X` nếu cả ba hãng đều không đáp ứng. Mỗi lượt gồm một hành động. Dữ liệu đơn hàng và giá do chương trình sinh từ seed, không dùng thông tin khách hàng. [Environment và verifier](shipping.py)

## Kết quả

| Đơn | Lượt mỗi đơn | Tổng lượt | PASS | FAIL | PASS trùng bị bỏ | Mẫu giữ |
|---:|---:|---:|---:|---:|---:|---:|
| 24 | 4 | 96 | 27 | 69 | 13 | 14 |

Tỷ lệ PASS là **27/96 = 28,125%**. Có 13 đơn thu được cả PASS lẫn FAIL, một đơn đúng cả bốn lượt và 10 đơn sai cả bốn lượt. Một đơn có thể có hai hãng đồng giá cùng đạt. Bước lọc giữ lần PASS đầu tiên cho từng cặp *(seed đơn, hãng chọn)*. Trong 69 lượt FAIL, 41 lượt chọn hãng thiếu tải trọng, 11 lượt thiếu giữ lạnh và 17 lượt chọn hãng đủ điều kiện nhưng đắt hơn. [Cấu hình và số đếm](data/manifest.json) · [Toàn bộ lượt](data/runs.jsonl) · [Mẫu giữ](data/accepted.jsonl) · [Mẫu loại và lý do](data/rejected.jsonl)

## Verifier kiểm gì?

`reset(seed)` sinh đơn và xáo thứ tự ba hãng. `step(order, action)` kiểm tra toàn bộ câu trả lời, tải trọng, giữ lạnh rồi so giá giữa những hãng đủ điều kiện. Tải trọng bằng đúng khối lượng vẫn đạt. Hai hãng đồng giá thấp nhất đều được chấp nhận. Chỉ cho phép `X` khi tập hãng phù hợp rỗng. Verifier tự tính từ trạng thái ban đầu. Model chỉ nhận đặc tả, bảng báo giá và bốn ký hiệu hành động.

**Ca thử lừa.** Ở seed 101, đơn 12 kg cần giữ lạnh. B nhận đúng 12 kg với giá 22 nhưng không giữ lạnh. Nếu chỉ kiểm giá thấp nhất, B lọt. Khi thử trực tiếp, verifier trả `FAIL / cold_storage_missing`, chấp nhận A có giá 23. Test riêng còn thử gửi chuỗi `A or B or C or X` để xem liệu chỉ cần chứa ký hiệu đúng là qua. Verifier trả `invalid_action`. Đây là ca kiểm tra bộ chấm độc lập với lượt sinh của model. [Test](test_shipping.py)

## Chạy lại

Từ thư mục gốc, dùng Python 3.13. Hai lệnh sau chạy offline với thư viện chuẩn. Audit chấm lại 96 hành động, đối chiếu với lời giải tham chiếu, kiểm từng mẫu giữ/loại và tính lại bảng.

```sh
python -m unittest -v
python dataset.py audit
```

Muốn sinh dữ liệu mới, tải file `qwen2.5-0.5b-instruct-q4_k_m.gguf` ở revision được liên kết, dùng bản CPU của llama.cpp b12939, rồi chạy hai lệnh dưới trong hai terminal. Lệnh đầu giả định `llama-server` nằm trong PATH và file GGUF ở thư mục hiện tại. Lệnh sau cần một thư mục đầu ra chưa tồn tại. Không cần API key. [Model và giấy phép Apache-2.0](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) · [llama.cpp b12939](https://github.com/ggml-org/llama.cpp/releases/tag/b12939)

```sh
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf -a qwen-shipping --host 127.0.0.1 --port 18919 -t 4 -c 2048 -np 1 --no-webui
python dataset.py generate --first 100 --tasks 24 --trials 4 --data data-new
```

**Giới hạn.** Mỗi dạng đơn có sáu seed. Trong 24 lượt trên sáu đơn không có hãng phù hợp, model không chọn `X` lần nào. Vì vậy, 14 mẫu giữ lại chưa có ví dụ đúng để học cách từ chối đơn. Kết quả chỉ đo khả năng chọn một ký hiệu của một model 0,5B với prompt tiếng Anh. Bài chưa xét thời gian giao, phụ phí hoặc hành trình nhiều chặng.

Mình dùng Codex để triển khai, kiểm thử và tổng hợp kết quả chạy. Qwen chạy local sinh các hành động trong dataset. [Thông tin nhóm](TEAM.md) · [Rubric của lớp](RUBRIC.md)
