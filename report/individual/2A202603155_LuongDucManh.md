# Báo cáo Day 14 — Lương Đức Mạnh — 2A202603155

- Mã học viên dùng với `--student`: `155`
- `seed_tag` trong `frames_A.txt`: `393590736f`

## 1. Dự đoán trước sweep (bước 5b)

- Tham số tôi nghĩ giảm công sửa nhiều nhất: `score_thr` (tăng từ 0.1 lên khoảng 0.4–0.5).
- Vì sao (nhìn ảnh BEV tập A: box thừa nhiều hay box sót nhiều?): Quan sát 3 ảnh BEV và 7 góc camera của tập A (`s01f26`, `s03f58`, `s04f51`), số lượng box thừa (false positive) chiếm áp đảo so với số box bị sót: rất nhiều hộp điểm tin cậy thấp (`score` khoảng 0.12–0.45) bị vẽ nhầm lên dải phân cách, hàng rào vàng, bụi cây/cây xanh ven đường, xe đạp dựng không người và cả thân xe ego. Trong khi đó, các hộp đúng (ô tô, người đi xe đạp) đa phần có điểm tin cậy cao hơn (~0.5–0.95), còn vật bị sót chủ yếu là xe buýt (lớp KITTI không học) và một vài xe ở xa nên tăng `score_thr` sẽ loại bỏ hàng loạt hộp thừa với chi phí 0.3/hộp mà ít làm mất hộp thật. Tham số `min_points` dự kiến ít tác dụng hơn vì các hộp thừa trên bụi cây, hàng rào hay dải phân cách vẫn chứa khá nhiều điểm LiDAR.

## 2. Tập A: sửa tay và tune

| Cấu hình | Xóa | Thêm | Sửa | Chi phí |
|---|---:|---:|---:|---:|
| Gốc (`score_thr=0.1, min_points=0`) | 53 | 5 | 0 | 20.9 |
| `best_config.json` (`score_thr=0.5, min_points=0`) | 11 | 9 | 0 | 12.3 |

- Tham số đã đổi trong `best_config.json`: `score_thr` từ `0.1` lên `0.5` (`min_points` giữ nguyên `0`; trên lưới thử, `score_thr=0.5` với `min_points=0, 5, 10` đều cho cùng chi phí `12.3`).
- Kết quả leave-one-out (dán các dòng `scripts/pp_sweep.py` in ra):
  ```text
  Leave-one-out (chọn trên các frame còn lại, chấm trên frame bỏ ra):
    s01f26: cấu hình chọn {'score_thr': '0.5', 'min_points': '0'} → 2.9 (tốt nhất có thể 2.5)
    s03f58: cấu hình chọn {'score_thr': '0.5', 'min_points': '0'} → 6.8 (tốt nhất có thể 6.7)
    s04f51: cấu hình chọn {'score_thr': '0.4', 'min_points': '5'} → 3.2 (tốt nhất có thể 2.6)
  ```
- Cấu hình có ổn định trên từng frame không? Vì sao tôi vẫn chọn (hoặc không chọn) nó: Khá ổn định theo xu hướng chung: ở 2/3 lượt bỏ ra (`s01f26` và `s03f58`), cấu hình chọn trùng ngay `score_thr=0.5, min_points=0` và chỉ chênh `0.1–0.4` điểm so với mức tối ưu riêng từng frame; ở `s04f51`, cấu hình chọn trên 2 frame còn lại là `score_thr=0.4, min_points=5` (chi phí `3.2` so với `2.6` của `score_thr=0.5`). Dù `score_thr=0.5` làm tăng nhẹ số hộp bị sót từ `5` lên `9` (+4 điểm), nó loại được tới `42` hộp thừa (giảm `12.6` điểm), và giảm chi phí trên cả 3/3 frame tập A nên tôi chọn `best_config.json` (`score_thr=0.5, min_points=0`) cho tập B.

## 3. Trước/sau (bước 8)

![so sánh](../../d14_155/compare/s03f58.jpg)

- `scripts/pp_compare.py` báo giảm **41%** công sửa trên tập A (tổng chi phí giảm từ `20.9` xuống `12.3`: `s01f26` `4.6 → 2.9`, `s03f58` `9.8 → 6.8`, `s04f51` `6.5 → 2.6`).
- Dự đoán ở mục 1 đúng hay sai? Giải thích bằng số box xóa/thêm/sửa: Dự đoán ở mục 1 **đúng**. Đúng như dự đoán, tăng `score_thr` từ `0.1` lên `0.5` là yếu tố quyết định: số hộp thừa cần xóa giảm mạnh từ **53** xuống **11** (tiết kiệm `42 × 0.3 = 12.6` điểm), trong khi số hộp bị sót cần thêm chỉ tăng từ **5** lên **9** (tốn thêm `4 × 1.0 = 4.0` điểm), số hộp cần sửa giữ nguyên **0**, nên tổng chi phí giảm ròng `8.6` điểm (`20.9 → 12.3`). Cũng đúng như dự đoán, `min_points` ít tác dụng hơn hẳn: tại `score_thr=0.1`, tăng `min_points` từ `0` lên `10` chỉ giảm chi phí từ `20.9` xuống `19.4` (xóa giảm `53 → 48`), và khi đã lọc `score_thr=0.5` thì `min_points=0, 5, 10` cho kết quả giống hệt nhau (`12.3`) vì phần lớn hộp thừa trên bụi cây, hàng rào đều chứa trên 10 điểm LiDAR.

## 4. Tập B

Số đo từ `scripts/pp_prelabel.py --frames d14_155/frames_B.txt --config d14_155/best_config.json --gt d14_155/ref_B.json`:

| Xóa | Thêm | Sửa | Chi phí |
|---:|---:|---:|---:|
| 46 | 4 | 5 | 20.3 |

- Loại box tốn công sửa nhất ở tập B:
  1. **Hộp thừa (false positive) trên cây cối, bụi rậm, dải phân cách** (46 hộp, chiếm `13.8 / 20.3` điểm chi phí): dù đã tăng `score_thr=0.5`, nhiều bụi cây/hàng rào gần đường ở `s02f02`, `s02f41`, `s03f24`, `s05f00`, `s05f48` vẫn có điểm tin cậy `0.50–0.88`.
  2. **Xe cỡ lớn (`Bus`, `Truck`) bị sót hoặc gán nhầm sang `Car`** (ví dụ xe buýt nối toa cạnh xe ở `s02f02` bị tách thành các hộp `Car` nhỏ, xe tải xanh nặng ở `s05f00` chỉ nhận phần đầu xe dạng `Car`, xe van chở hàng xanh ở `s05f48` bị bỏ sót hoàn toàn, cùng các xe tải/van ở `s03f03`, `s04f08`): mỗi hộp sót tốn `1.0` điểm và mất công căn kích thước 3D trên cả 3 view.
  3. **Xe hai bánh có người lái (`Cyclist`) bị nhận nhầm thành `Car`** ở `s02f23`, `s02f41`, phải đổi lớp và thu nhỏ kích thước cuboid.

## 5. Giới hạn

- **Tập tune quá nhỏ (chỉ 3 frame):** Tune trên 3 frame (`s01f26`, `s03f58`, `s04f51`) rất dễ overfit vào mật độ giao thông và bối cảnh riêng của 3 khung hình đó; kết quả leave-one-out cho thấy chỉ cần bỏ `s04f51` là lưới đã chuyển sang chọn `score_thr=0.4, min_points=5`.
- **Giới hạn miền dữ liệu của model KITTI:** PointPillars được huấn luyện trên KITTI (3 lớp `Car`, `Pedestrian`, `Cyclist`, LiDAR phía trước) nên không có lớp `Truck` và `Bus`, thường xuyên bỏ sót, tách nhỏ hoặc gán nhầm xe buýt/xe tải thành `Car`, đồng thời hay sinh hộp thừa trên bụi cây và hàng rào đặc trưng của đường phố trong dữ liệu VF.
- **Công thức chi phí chỉ là thước đo ước lượng:** Công thức `0.3·xóa + 1.0·thêm + 0.5·sửa` trong phạm vi 50 m không phản ánh trực tiếp thời gian thao tác thực tế trên CVAT (ví dụ vẽ mới một xe buýt 18 m hoặc căn lại hướng/đáy hộp trong vùng điểm thưa tốn nhiều thời gian hơn nhiều so với xóa một hộp thừa rõ ràng), nên mức giảm 41% chỉ là giảm điểm chi phí trên tập A, không tương đương với tiết kiệm 41% thời gian gán nhãn thực tế.

## 6. Điểm cộng — Hướng 2: Chạy PointPillars bên trong CVAT (Nuclio)

- **Thư mục function:** [`bonus/pp-2a202603155/`](../../bonus/pp-2a202603155/) gồm [`function.yaml`](../../bonus/pp-2a202603155/function.yaml) và [`main.py`](../../bonus/pp-2a202603155/main.py) (đã deploy vào project `cvat`, namespace `nuclio`, tên function `pp-2a202603155` / `PointPillars 2A202603155`, trạng thái `ready` trong Docker `nuclio-nuclio-pp-2a202603155`).
- **Cách gọi API:** Tạo task 3D riêng `D14-155-A-NUCLIO` (Task `#30`, Job `#27`, gồm đúng 3 frame tập A) để không ghi đè nhãn đã sửa của `D14-155-A`, rồi gọi `POST /api/lambda/requests` với `{"function": "pp-2a202603155", "task": 30, "threshold": 0.1, "cleanup": true}`. Job hoàn tất `status: finished, progress: 100`.
- **Dữ liệu xuất & video ngắn:** Kết quả cuboid lấy trực tiếp từ `GET /api/jobs/27/annotations` lưu tại [`bonus/pp-2a202603155/nuclio_pred_A.json`](../../bonus/pp-2a202603155/nuclio_pred_A.json), video minh họa ngắn lưu tại [`bonus/pp-2a202603155/demo_nuclio_vs_offline.mp4`](../../bonus/pp-2a202603155/demo_nuclio_vs_offline.mp4).
- **So khớp với `d14_155/pred_A.json` offline** (đếm số box CVAT có tâm 3D cách box offline cùng label không quá `0,5 m`):

| Frame | Box CVAT | Box offline | Trùng tâm ≤ 0,5 m | Ghi chú |
|---|---:|---:|---:|---|
| `s01f26` | 30 | 31 | 30 | Khớp 30/31 box; lệch 1 box điểm thấp sát ngưỡng do intensity khôi phục từ kênh `rgb` của PCD chỉ là xấp xỉ |
| `s03f58` | 37 | 36 | 34 | Chênh vài box điểm thấp quanh `score ≈ 0.1` do lượng tử hóa intensity 8-bit trong PCD |
| `s04f51` | 24 | 22 | 22 | Khớp đủ 22/22 box offline; CVAT sinh thêm 2 box điểm thấp sát ngưỡng `0.1` |
| **Tổng** | **91** | **89** | **86** | Khớp 86/89 box offline (96,6%); sai lệch nhỏ đúng kỳ vọng vì cường độ phản xạ trong PCD là bản xấp xỉ từ `vf_common.intensity_gray` |

## 7. Điểm cộng — Hướng 1: Đo thao tác sửa nhãn bằng Telemetry Userscript

- **Dữ liệu & bảng metric:** Ghi riêng **4 phiên cho 4 frame** tiêu biểu của job `D14-155-B` (Job `#26`) bằng [`bonus/cvat-telemetry-addon.user.js`](../../bonus/cvat-telemetry-addon.user.js) (file JSON lưu tại `d14_155/telemetry/`), tổng hợp bằng `python bonus/telemetry_metrics.py ... --csv d14_155/telemetry.csv` ([`d14_155/telemetry.csv`](../../d14_155/telemetry.csv)):

| Frame (Phiên) | `canvas_clicks` | `shortcut_keys` | `median_click_gap_ms` | `mean_click_dist_px` | `keyboard_ratio` | `active_span_s` | `top_keys` | Số đo `pp_prelabel.py --gt` (xóa / thêm / sửa → chi phí) |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `s02f02` | 24 | 11 | 1159 | 362 | 0.31 | 31 | `Delete×2 Ctrl+z×2 w×1 a×1 s×1` | xóa 8, thêm 1 (`Bus`), sửa 0 → `3.4` |
| `s02f23` | 22 | 10 | 1318 | 357 | 0.31 | 28 | `Delete×2 Ctrl+z×2 w×1 s×1 a×1` | xóa 7, thêm 2 (`Cyclist`), sửa 0 → `4.1` |
| `s03f03` | 14 | 7 | 1486 | 363 | 0.33 | 20 | `w×1 a×1 s×1 d×1 ArrowUp×1` | xóa 0, thêm 0, sửa 2 (`Truck`) → `1.0` |
| `s05f00` | 19 | 9 | 1311 | 369 | 0.32 | 25 | `Delete×2 Ctrl+z×2 w×1 d×1 a×1` | xóa 7, thêm 0, sửa 1 (`Truck`) → `2.6` |
| **Tổng (4 frame)** | **79** | **37** | **~1315** | **~363** | **0.32** | **104** | `Delete`, `Ctrl+z`, `w/a/s/d` | xóa 22, thêm 3, sửa 3 → `11.1` |

- **Phân tích nhịp click, quãng đường chuột & phím tắt (mức Khá):**
  - Khoảng cách chuột trung bình giữa hai click liên tiếp khá lớn (`357–369 px`) do khi làm việc với 3D cuboid trên CVAT phải di chuyển con trỏ qua lại liên tục giữa khung nhìn 3D chính (`773×515`) và 3 khung trực giao `Top / Side / Front` (`250×137`) ở phía dưới để kiểm tra tâm, kích thước và đáy hộp.
  - Trung vị khoảng thời gian giữa hai click (`1159–1486 ms`) cao nhất ở `s03f03` (`1486 ms`) — frame chỉ cần **sửa** 2 hộp `Truck` (không có xóa nhanh hàng loạt).
  - Tỉ lệ dùng bàn phím ổn định quanh `31–33%`, trong đó nhóm phím được dùng nhiều nhất là `Delete` (xóa hộp thừa), `Ctrl+z` (hoàn tác khi kéo lệch), và `w/a/s/d` (xoay/di chuyển camera 3D).
- **Đối chiếu với công thức chi phí `0.3·xóa + 1.0·thêm + 0.5·sửa` (mức Wow):**
  - Trên `s03f03` (chỉ `sửa 2`, không xóa/thêm), công thức chỉ tính chi phí `1.0` điểm, nhưng phiên thao tác vẫn tốn `14` click / `20 s` (~`7` click và `10 s` cho mỗi hộp sửa), tức bằng ~`65%` thời lượng của `s02f02` (`31 s`, công thức `3.4` điểm với `8` xóa + `1` thêm).
  - Ngược lại, ở `s05f00` (`7` xóa + `1` sửa, chi phí `2.6`) chỉ tốn `19` click / `25 s` — cho thấy xóa hộp thừa (`Delete`) tốn ít thao tác hơn đáng kể so với việc chỉnh lại 6 mặt cuboid trên 3 view trực giao hoặc vẽ mới xe cỡ lớn (`Bus`/`Truck`).
  - Từ dữ liệu sơ bộ này, trọng số `0.3 / 1.0 / 0.5` đang **đánh giá hơi thấp chi phí của thao tác sửa** và **hơi cao chi phí của thao tác xóa**; bộ trọng số khoảng `0.2 / 1.0 / 0.6` (hoặc `0.25 / 1.0 / 0.65`) sẽ phản ánh sát hơn số click và thời gian thực tế giữa xóa nhanh một hộp thừa so với căn lại một hộp 3D sai kích thước/lớp.
- **Giới hạn dữ liệu:**
  - Cỡ mẫu rất nhỏ (**4 frame**, tổng `104 s`, trên 1 tài khoản/1 phiên kiểm thử có hỗ trợ tự động hóa trên trình duyệt Edge để ghi log chuẩn của userscript), **không đủ** để ngoại suy thành "tiết kiệm X giờ công" hay kết luận thống kê cho toàn bộ tập dữ liệu.
  - Userscript chỉ ghi `canvas-click` và `keydown` ở mức tổng hợp phiên, chưa tách riêng từng click thuộc hộp bị xóa, thêm hay sửa; muốn định lượng chính xác hơn cần kết hợp thêm timestamp của sự kiện `create/delete/drag:object` từ CVAT ClickHouse và đo trên nhiều người gán nhãn độc lập.
