# Ghi chú phát hành FallDetection V2

V2 gồm mã Python, checkpoint pose, trọng số motion, mã firmware ESP32, cấu hình Wokwi, clip demo và bộ kiểm thử. Gói bàn giao 28/11/2026 hợp nhất hướng dẫn Windows vào README và dùng venv ngoài gói theo tài khoản. Firmware được build từ nguồn theo hướng dẫn. [README](README.md) · [Manifest](RELEASE_MANIFEST.md)

## Chức năng của V2

- Ghép cạnh impact với chuyển tiếp trên track và giữ tuổi cạnh đến lúc xác nhận FALL. Vòng đời bằng chứng xử lý các ca nằm sẵn, mất joint, cạnh hết hạn và cạnh đã dùng.
- Dùng bộ learned motion chung của Nhựt và Minh cho cảnh báo camera. Các luật hình học vẫn suy tư thế cho fusion. Cờ `--motion-model rules` chạy chế độ đối chứng. Optical flow chỉ chạy khi đường cảnh báo dự phòng có thể dùng.
- Ghi ID track, thời gian quan sát nằm và tuổi impact bên cạnh metadata nguồn và thời gian clip. Có hỗ trợ header CSV của bản trước.

Phạm vi demo và đối chứng URFD mô tả trong hồ sơ kiểm định. [Báo cáo kiểm định](FINAL_VERIFICATION_REPORT.md) · [Kịch bản demo](HUONG_DAN_BAO_VE.md)
