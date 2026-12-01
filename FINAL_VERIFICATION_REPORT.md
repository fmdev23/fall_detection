# Kiểm định FallDetection V2

Ngày 28/11/2026, giờ Việt Nam. Các lượt kiểm sau dọn dẹp chạy từ gốc `04_FINAL_RELEASE/FallDetection_v2`. Interpreter là CPython 3.14.3 x64 cài riêng theo tài khoản Windows. Gói chứa mã nguồn và tài nguyên chạy, còn BIN/ELF được tạo lại theo [hướng dẫn build](README.md#mô-phỏng-esp32-và-mpu6050-bằng-wokwi).

## Đã kiểm chứng tại release V2

Log gốc và CSV nằm tại `02_ANALYSIS/CLEANUP_V2/` trong workspace bàn giao.

| Hạng mục | Kết quả quan sát | Bằng chứng |
| --- | --- | --- |
| Môi trường Python | Cài phiên bản trong `requirements.txt`, `pip check` trả exit 0. Import các thư viện và toàn bộ module Python của gói. Tk 8.6.15 | `python_setup.log`, `python_imports_video_metadata.log` |
| Suite Python | 70/70 unittest chạy thành công ở cả hai lượt, gồm lượt sau khi chuyển build và CSV ra bản lưu. Exit 0 | `unittest.log`, `unittest_final_clean.log` |
| Build ESP32 | PlatformIO Core 6.2.0 chạy `run -e esp32dev` từ release root và tạo BIN/ELF mới tại đường dẫn Wokwi. Exit 0. Build 37,30 s theo PlatformIO. RAM 21.896 B (6,7%), flash 297.269 B (22,7%) | `platformio_release.log`, `firmware_artifacts.json` |
| Launcher và cửa sổ chính | `.\run_app.bat` mở cửa sổ Tkinter ở trạng thái sẵn sàng từ venv ngoài gói. `.\run_app.bat --help` chạy thành công trên gói đã dọn. GUI xử lý AVI tạo từ 30 frame hình khối đến EOF và lưu một CSV mới trong `results/` | `launcher_noargs.log`, `launcher_window.json`, `launcher_final_clean.log`, `gui_ready.jpg`, `gui_video.log`, `gui_video.csv` |
| Video độc lập | `demo_fall_02.mp4` đọc đủ 512 frame đến EOF. Xác minh thao tác mở checkpoint local. CSV 14 dòng dữ liệu, có 2 `EARLY_WARNING` từ camera và 0 `FALL`. Metadata nguồn, tên clip, giây clip và nguồn cảnh báo hợp lệ. Exit 0 | `video_only.log`, `python_imports_video_metadata.log`, `video_only.csv` |
| Wokwi và RFC2217 | Simulator chạy ESP32 và MPU6050 từ gốc release. Reader nhận gói `SENSOR` ở cổng 4000. Trạng thái đầu là `NORMAL` với gia tốc 1,00 g và gyro 0 °/s | `wokwi_workspace.log`, `wokwi_reader.log` |
| Webcam với Wokwi | Camera 0 xử lý 458 frame trong phiên có IMU và đi qua `NORMAL → IMPACT → NORMAL`. Exit 0. Chỉ ghi metadata và sự kiện, không lưu khung hình webcam | `webcam_wokwi.log`, `webcam_wokwi.csv` |
| Video ghép Wokwi | `solo_transition.avi` xử lý 405 frame theo đồng hồ live. Một `FALL` ở giây 41,700 trên track 2 khi gyro đạt 232 °/s. Tuổi impact 1,418 s và thời gian nằm quan sát 1,865 s ở dòng CSV. Exit 0 | `video_wokwi.log`, `video_wokwi_cue.json`, `video_wokwi.csv` |
| Toàn vẹn bàn giao | SHA-256 các tệp phân phối được tính lại sau khi chuyển tệp sinh tự động. Nguồn xử lý, firmware source, cấu hình, test, media và trọng số giữ nguyên byte so với đầu đợt rà soát | `final_integrity.json` và [SHA256SUMS.txt](SHA256SUMS.txt) |

## Đối chiếu kết quả trước khi đóng gói

Các lần chạy ngày 27/11/2026 có hồ sơ riêng tại `02_ANALYSIS/U11_FINAL_UPGRADE_REPORT.md`. Lượt Wokwi ghép clip ghi `FALL` tại 41,800 s trong workspace tích hợp V2. Lượt webcam 464 frame qua pause/resume và kiểm popup cũng thuộc giai đoạn đó. Bảng trên dùng số liệu mới chạy tại release V2.

## Phạm vi kết luận

- **Đã kiểm chứng** khả năng tái tạo build, xử lý video/GUI, nhận IMU giả lập và ghép camera/clip với Wokwi trong các kịch bản đã ghi.
- **Chưa kiểm chứng ở đợt này** thao tác rút cáp camera, xác nhận âm thanh nghe được tại loa và vận hành với IMU vật lý.
- **Không có dữ liệu để kết luận** độ nhạy hoặc độ đặc hiệu của hệ thống trên người dùng thực. Clip demo ghép theo cue và Wokwi mô phỏng IMU. Kết quả một kịch bản ghép không đại diện cho hành vi sinh hoạt hoặc các góc camera khác.
- Trên URFD giữ lại, phép đo trước đây dùng 14 clip RGB cho cảnh báo sớm. F1 cấp clip là 0,667 ở V2 learned, với 6 TP, 6 FP, 2 TN và 0 FN. Replay cặp RGB + gia tốc có 5 clip fall đủ dữ liệu và 0 xác nhận FALL đúng. Chi tiết tại `02_ANALYSIS/U08_BENCHMARK_RESULTS.md`.

Đối chiếu thao tác và cấu hình khi chạy lại. [README](README.md) · [Kịch bản demo](HUONG_DAN_BAO_VE.md) · [Kiến trúc](ARCHITECTURE.md)
