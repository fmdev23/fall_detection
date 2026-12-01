# Demo bảo vệ FallDetection

Bắt đầu từ gốc dự án và chạy `.\run_app.bat`. Bấm **Thử chuông** để kiểm tra loa. Cảnh báo có nút **Đã thấy — tắt chuông**. Sau mỗi bài, bấm **Dừng** rồi đợi ứng dụng giải phóng nguồn trước khi đổi nguồn. [Cài đặt và chạy](README.md)

## A. Video độc lập

1. Chọn **Video** và `test_videos/demo_fall_02.mp4`. Để ô **Ghép Wokwi trực tiếp vào video** trống.
2. Bấm **Bắt đầu** và theo dõi skeleton, tư thế, độ tin cậy khớp, đồng hồ clip và state `VIDEO_ONLY` ở dòng sensor.
3. Có thể thử thêm `demo_fall_01.mp4` để minh họa pose bị che khuất, hoặc `solo_transition.avi` để thấy `LYING_CHECK` khi nằm lâu. Kết quả từ video độc lập mô tả tư thế và nguy cơ, không xác nhận FALL.

Chế độ video độc lập xử lý đủ frame với clock clip. Thời gian phát có thể dài hơn thời lượng gốc trên CPU. Hai MP4 là mẫu hồi quy đã được xem trong quá trình phát triển.

## B. Webcam và sensor

1. Build `esp32dev` và mở **Wokwi: Start Simulator** trong đúng project. Giữ tab simulator hiển thị.
2. Đặt acceleration `(0,0,1)` g và rotation `(0,0,0)` °/s. Chọn **Webcam**, camera `0` nếu đúng, và cổng `rfc2217://localhost:4000`.
3. Để camera thấy một người với vai, hông và chân. Khi đứng rõ và IMU bình thường, xem `UPRIGHT` và `NORMAL`.
4. Đặt rotation X khoảng 120 °/s để minh họa `EARLY_WARNING` trong khi sensor có thể vẫn NORMAL. Tăng lên khoảng 200 °/s để thử `IMPACT`; người còn đứng chỉ ở `SUSPICIOUS`. Trả rotation về 0.
5. Thử riêng gia tốc với rotation 0, đặt X gần 2 g và giữ Z = 1 g. Tổng khoảng 2,24 g và `IMPACT`. Trả X về 0. Nếu dừng simulator giữa lượt, giao diện có thể tiếp tục camera và báo `SENSOR_DISCONNECTED`.

## C. Video ghép Wokwi để minh họa FALL

1. Chọn `test_videos/solo_transition.avi` và bật **Ghép Wokwi trực tiếp vào video**. Bắt đầu với IMU bình thường.
2. Theo dõi thời gian clip. Đoạn 37–39 s có thể mất dấu ngắn khi người chuyển tư thế. Chờ khoảng **40 s**, khi một track được theo dõi rõ và app hiện `LYING`.
3. Tạo cạnh mới bằng cách đổi rotation X từ 0 lên khoảng 200–233 °/s, với cue quanh **40,15 s**. Khi hệ thống ghép được chuyển tiếp và quan sát đủ **1,3 s** nằm sau khi ghép, màn hình có thể chuyển `FALL_DETECTED` và CSV ghi một dòng `FALL`. Lượt kiểm định ngày 27/11/2026 tại workspace tích hợp V2 ghi impact 232,99 °/s và đúng một FALL tại **41,800 s** trên track #2. Mốc clip có thể thay đổi theo FPS và độ trễ lúc chạy. [Báo cáo kiểm định](FINAL_VERIFICATION_REPORT.md)
4. Tắt chuông, trả rotation về 0 và dừng lượt chạy. Nếu clip bị che khuất hoặc đã mất dấu, để app báo nghi ngờ. Chạy lại để tạo cạnh mới khi camera thấy rõ cùng người.

Đây là clip người đứng rồi chủ động nằm, phối hợp thủ công với sensor giả lập. Không yêu cầu người thử té thật. Impact giữ từ đầu clip sẽ hết cửa sổ. Khi nhiều người hoặc mất dấu, hệ thống yêu cầu bằng chứng hợp lệ mới.

## Hỏi đáp khi trình bày

| Câu hỏi | Trả lời |
| --- | --- |
| MPU6050 đo gì? | Gia tốc và tốc độ quay ba trục. ESP32 đọc qua I2C rồi gửi Serial |
| Dữ liệu đến Python thế nào? | Wokwi đưa Serial 115200 qua RFC2217 ở cổng 4000, reader kiểm packet `SENSOR` và sáu giá trị |
| YOLO làm gì? | Model pretrained lấy box và 17 keypoint, nhóm dùng vai–hông–chân để suy tư thế |
| Vì sao nằm chưa đủ? | Có thể nằm chủ động. Xác nhận cần cạnh IMU phù hợp và khoảng nằm quan sát đủ |
| Cảnh báo sớm khác FALL thế nào? | Cảnh báo sớm/nhắc nằm lâu yêu cầu kiểm tra. FALL là kết quả state machine với hai nguồn |
| Ngưỡng có ý nghĩa gì? | `2 g`, `150 °/s`, 5 s và 1,3 s là các thông số thử nghiệm. Cần hiệu chỉnh khi dùng sensor thật |
| Phần nào của nhóm? | Đọc và phân tích sensor, hình học, theo dõi, fusion, giao diện, log, test và tích hợp |
| Hạn chế của demo? | IMU giả lập, video ghép thủ công, pose phụ thuộc che khuất và góc quay. Chưa có bộ nhãn RGB–IMU độc lập để báo accuracy |

CSV của GUI nằm trong `results/gui_*.csv`. Khi trình bày, chọn log đúng lượt và dùng `alert_kind` để phân biệt `EARLY_WARNING`, `LYING_CHECK` và `FALL`.
