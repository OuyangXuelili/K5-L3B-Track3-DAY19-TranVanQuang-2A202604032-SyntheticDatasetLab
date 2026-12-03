# Nhóm TranVanQuang · Day 19

- Lớp L3B, nhóm một thành viên.
- Đề tài: Chọn hãng vận chuyển rẻ nhất đủ tải trọng và đáp ứng yêu cầu giữ lạnh của đơn hàng.
- Nơi nộp: [Fork của nhóm](https://github.com/OuyangXuelili/K5-L3B-Track3-DAY19-TranVanQuang-SyntheticDatasetLab).

| Họ và tên | MSSV | Vai trò |
|---|---|---|
| Trần Văn Quang | 2A202604032 | Trưởng nhóm, phụ trách environment, verifier, dataset và README |

## TranVanQuang-2A202604032

### Phần việc phụ trách

Mình phụ trách bài toán chọn hãng giao hàng và bộ dữ liệu dùng để đánh giá các lựa chọn của Qwen. Với mỗi đơn, model xem ba báo giá rồi chọn một hãng, hoặc trả lời `X` nếu cả ba đều không chở được. [Môi trường và bộ chấm](shipping.py) · [Chương trình sinh dữ liệu](dataset.py)

### Đóng góp cụ thể

Ở đơn số 101, kiện hàng nặng 12 kg và cần giữ lạnh. Hãng B nhận đúng 12 kg, báo giá 22 nhưng không có khoang lạnh. Nếu chỉ so giá thì B sẽ thắng. Bộ chấm loại B với lý do `cold_storage_missing` và chấp nhận hãng A ở giá 23. Đây là lý do mình xét tải trọng và khả năng giữ lạnh trước khi so giá. [Ca kiểm thử](test_shipping.py)

Qwen chọn hãng bốn lần cho mỗi đơn. Trên 24 đơn, có 27 lượt đúng và 69 lượt sai. Với cùng một đơn, nếu model chọn đúng cùng một hãng nhiều lần thì dataset chỉ giữ lượt đúng đầu tiên. Sau khi bỏ 13 lượt trùng, còn 14 mẫu. Điều mình muốn ghi rõ là cả sáu đơn cần trả lời `X` đều bị chọn sai ở cả bốn lượt. Vì vậy, 14 mẫu này chưa có ví dụ đúng về lúc phải từ chối vận chuyển. [Mẫu giữ lại](data/accepted.jsonl) · [Các lượt bị loại](data/rejected.jsonl)

### Bằng chứng

Để kiểm tra lại các số trên, mình dùng `python dataset.py audit`. Lệnh này đọc 96 lựa chọn đã lưu, chấm lại rồi đối chiếu với từng dòng trong hai tập giữ và loại. Lệnh `python -m unittest -v` kiểm tra thêm các trường hợp như hai hãng đồng giá hoặc một câu trả lời chứa nhiều lựa chọn. Cả hai lệnh đều chạy được khi đã tắt model. [96 lượt gốc](data/runs.jsonl) · [Cấu hình và số đếm](data/manifest.json)
