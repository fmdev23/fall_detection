# Kiến trúc FallDetection V2

```mermaid
flowchart TD
    MPU["Wokwi MPU6050"] --> ESP["ESP32 · SENSOR"]
    ESP --> RFC["RFC2217 localhost:4000"]
    RFC --> Reader["Sensor Reader · mẫu mới"]
    Reader --> Sensor["Sensor Analyzer · chuẩn, gyro, cạnh impact"]
    Camera["Webcam / Video"] --> YOLO["YOLO11n Pose CPU"]
    YOLO --> Track["Ghép theo người · box và keypoint"]
    Track --> Pose["Tư thế hình học"]
    Track --> Motion["Chuyển động camera · learned và rules"]
    Pose --> Time["Quan sát chuyển tiếp theo track"]
    Time --> Fusion["Sensor–Vision Fusion"]
    Sensor --> Fusion
    Sensor --> Early["Cảnh báo sớm"]
    Motion --> Early
    Fusion --> State["Trạng thái và cảnh báo"]
    Early --> State
    State --> Display["Tkinter / OpenCV"]
    State --> CSV["Event CSV"]
```

## Bằng chứng và đồng hồ

Serial 115200 dùng sáu giá trị, g và °/s. Reader giữ đồng hồ monotonic tại host và publish mẫu mới. Video độc lập lấy thời gian frame chia FPS. Video ghép Wokwi chạy theo thời gian thực và có thể bỏ frame khi xử lý chậm. Những mốc clock khác nhau được giữ riêng trong đánh giá. `VIDEO_ONLY` và `SENSOR_DISCONNECTED` có thể phát cảnh báo kiểm tra song không xác nhận FALL mới.

`SceneAnalyzer` giữ một `FallFusion` trên mỗi track bằng IoU, khoảng cách tâm và tỷ lệ box. Một edge chỉ có thể vào track duy nhất còn nhìn thấy, và phải mới hơn thời điểm track đủ điều kiện. `TransitionEvidence` cần UPRIGHT được quan sát ít nhất 0,15 s trong khoảng nhìn lại tối đa 2 s. Một quan sát LYING ngắn chưa ghép impact không tiêu thụ mốc tư thế trước. Thời gian nhìn lại vẫn giới hạn khi mất joint.

Edge hợp lệ có thể đến từ 0,6 s trước mốc UPRIGHT gần nhất đến tối đa 1 s sau mốc LYING. Giới hạn này còn chịu cửa sổ impact, thời gian giữ, tính liên tục và kết nối thực tế. Một edge đã ghép không được đưa sang episode khác. `FallFusion` xác nhận khi có ít nhất 1,3 s nằm quan sát được sau lúc ghép và edge chưa quá 5 s. Chỉ cộng đoạn LYING → LYING. Mất camera, cạnh tranh track hoặc mất IMU làm dừng ghép mới.

## Cảnh báo và mô hình

YOLO11n Pose pretrained cung cấp 17 joint, giải mã local. Nhóm dùng hình học vai/hông/chân để phân tích tư thế. `learned_motion.json` trích đúng đầu ra motion của bộ Nhựt/Minh. Bộ phân loại dùng 34 đặc trưng đo theo kích thước người, lấy mẫu tối đa 10 Hz mỗi track. Khi thiếu đặc trưng, cảnh báo bằng góc thân, body descent và optical flow vẫn có thể hoạt động. Hình học quyết định thuật ngữ UPRIGHT, LYING hay UNKNOWN cho fusion.

`EARLY_WARNING` là lời nhắc kiểm tra từ IMU hoặc camera. `LYING_CHECK` là lời nhắc khi thấy nằm lâu. `FALL` là event được ghép từ hai nguồn. Alert Manager giữ ưu tiên, hỗ trợ xác nhận và giới hạn cụm chuông. GUI bỏ frame trễ để hiển thị nhưng giao riêng event cho UI. Log có giờ UTC, clock media và dấu vết track khi xác định được.

Ảnh tĩnh chỉ phân tích tư thế. Camera occlusion, nhiều người, mất nguồn và thiếu gyro làm giảm bằng chứng. Clip phòng thí nghiệm và Wokwi đo các khía cạnh riêng. Xem báo cáo kiểm định trước khi sử dụng kết quả trong đồ án.
