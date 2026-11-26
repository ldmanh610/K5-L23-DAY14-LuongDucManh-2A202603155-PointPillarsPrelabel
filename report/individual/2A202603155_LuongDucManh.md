# Báo cáo Day 14 — Lương Đức Mạnh — 2A202603155

- Mã học viên dùng với `--student`: `155`
- `seed_tag` trong `frames_A.txt`: `393590736f`

## 1. Dự đoán trước sweep (bước 5b)

- Tham số tôi nghĩ giảm công sửa nhiều nhất: `score_thr` (tăng từ 0.1 lên khoảng 0.4–0.5).
- Vì sao (nhìn ảnh BEV tập A: box thừa nhiều hay box sót nhiều?): Quan sát 3 ảnh BEV và 7 góc camera của tập A (`s01f26`, `s03f58`, `s04f51`), số lượng box thừa (false positive) chiếm áp đảo so với số box bị sót: rất nhiều hộp điểm tin cậy thấp (`score` khoảng 0.12–0.45) bị vẽ nhầm lên dải phân cách, hàng rào vàng, bụi cây/cây xanh ven đường, xe đạp dựng không người và cả thân xe ego. Trong khi đó, các hộp đúng (ô tô, người đi xe đạp) đa phần có điểm tin cậy cao hơn (~0.5–0.95), còn vật bị sót chủ yếu là xe buýt (lớp KITTI không học) và một vài xe ở xa nên tăng `score_thr` sẽ loại bỏ hàng loạt hộp thừa với chi phí 0.3/hộp mà ít làm mất hộp thật. Tham số `min_points` dự kiến ít tác dụng hơn vì các hộp thừa trên bụi cây, hàng rào hay dải phân cách vẫn chứa khá nhiều điểm LiDAR.

## 2. Tập A: sửa tay và tune

(Đang cập nhật sau bước 6)

## 3. Trước/sau (bước 8)

(Đang cập nhật sau bước 8)

## 4. Tập B

(Đang cập nhật sau bước 9)

## 5. Giới hạn

(Đang cập nhật sau bước 9)
