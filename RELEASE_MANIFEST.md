# Manifest FallDetection V2

Gói phát hành dành cho demo học thuật trên Windows. Dùng `README.md` để cài venv và build môi trường `esp32dev` từ nguồn. PlatformIO sinh firmware BIN và ELF tại đường dẫn trong `wokwi.toml`. Tệp dựng, venv, cấu hình IDE sinh tự động và CSV phiên chạy nằm ngoài nội dung phân phối.

| Thành phần | Vị trí |
| --- | --- |
| Nguồn ESP32 và mạch mô phỏng | `src/main.cpp`, `platformio.ini`, `diagram.json`, `wokwi.toml` |
| Ứng dụng và môi trường | `python_app/`, `requirements.txt`, `run_app.bat` |
| Pose pretrained | `yolo11n-pose.pt` |
| Trọng số motion dùng cho cảnh báo sớm | `python_app/learned_motion.json`, trích từ artifact chung của Nhựt và Minh |
| Kiểm thử, công cụ và clip | `test/`, `tools/`, `test_videos/` |
| Hướng dẫn, kết quả và giấy phép | `README.md`, `ARCHITECTURE.md`, `HUONG_DAN_BAO_VE.md`, `RELEASE_NOTES.md`, `FINAL_VERIFICATION_REPORT.md`, `licenses/` |

| Tệp | SHA-256 |
| --- | --- |
| `yolo11n-pose.pt` | `869e83fcdffdc7371fa4e34cd8e51c838cc729571d1635e5141e3075e9319dc0` |
| `python_app/learned_motion.json` | `c7760a50bcffa498d88a574f225909c17cdfdfc1da8eb484561875a103d42c95` |

Danh sách SHA-256 bao phủ mọi tệp phân phối ngoại trừ chính danh sách đó. Các đường dẫn trong danh sách tính từ gốc gói. [SHA256SUMS.txt](SHA256SUMS.txt)
