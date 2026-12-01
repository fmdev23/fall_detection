# FallDetection V2

FallDetection V2 là đồ án phát hiện té ngã kết hợp tư thế từ camera với chuyển động đo bởi MPU6050. Đồ án giải quyết hai tình huống dễ nhầm khi chỉ có một nguồn dữ liệu. Một người có thể chủ động nằm xuống, còn cảm biến có thể rung mạnh dù người đó vẫn đứng. Hệ thống theo dõi sự thay đổi tư thế theo thời gian và đối chiếu với một cạnh va chạm mới từ IMU.

## Chức năng và công nghệ

| Chế độ | Đầu vào và hành vi |
| --- | --- |
| Webcam | Xử lý hình ảnh trực tiếp, hiển thị box, skeleton và tư thế. Ghép với IMU khi có dữ liệu mới qua cổng đã cấu hình |
| Video độc lập | Đọc clip đến hết tệp, phân tích theo thời gian của clip và có thể phát cảnh báo kiểm tra. Trạng thái sensor là `VIDEO_ONLY`, do đó chế độ này không xác nhận `FALL` |
| Video ghép IMU trực tiếp | Phát clip theo thời gian thực và ghép với dữ liệu Wokwi tại thời điểm đang chạy. Dùng để trình diễn với một cue đồng bộ |
| Ảnh tĩnh qua CLI | Đọc một ảnh và in tư thế. Phiên ảnh không khởi tạo luồng IMU hoặc ghi CSV sự kiện |
| Cảnh báo và kết quả | Cảnh báo sớm `EARLY_WARNING`, nhắc kiểm tra nằm lâu `LYING_CHECK`, xác nhận `FALL`, chuông và popup trên GUI, CSV theo phiên |

Firmware viết bằng C++ với Arduino trên ESP32, build bằng PlatformIO. Wokwi mô phỏng ESP32 và MPU6050 rồi đưa cổng Serial tới máy tính qua RFC2217. Ứng dụng dùng Python, Ultralytics YOLO11n Pose trên PyTorch CPU, OpenCV cho nguồn hình và Tkinter/Pillow cho giao diện.

## Yêu cầu

| Thành phần | Yêu cầu để chạy |
| --- | --- |
| Máy tính | Windows x64. Cần quyền ghi trong thư mục dự án để tạo `results/` và build ESP32. Ứng dụng suy luận trên CPU |
| Python | CPython 3.14 x64 với pip và Tcl/Tk. Bản phát hành được kiểm bằng CPython 3.14.3 x64 và Tk 8.6 |
| Chạy webcam | Camera được Windows cho phép sử dụng từ ứng dụng desktop. Camera mặc định có chỉ số `0` |
| Chạy video | Có checkpoint `yolo11n-pose.pt` tại gốc dự án và video đọc được bằng OpenCV |
| Dùng Wokwi | VS Code với **PlatformIO IDE** và **Wokwi Simulator**, môi trường `esp32dev` build được và cổng TCP `4000` còn trống. Làm theo quy trình kích hoạt của Wokwi nếu extension yêu cầu license |
| Dùng IMU vật lý | ESP32 và mạch MPU6050 tương thích 3,3 V cùng cáp USB cho Serial. Kết nối SDA vào GPIO21, SCL vào GPIO22, VCC vào 3V3 và GND vào GND. Chọn COM của thiết bị nếu chạy với bo thật |

Cài Python packages và PlatformIO packages lần đầu cần Internet nếu máy chưa có cache. Video độc lập dùng tài nguyên trong gói sau khi cài dependencies.

## Kiến trúc và nguyên lý hoạt động

```text
MPU6050 → ESP32 → Serial 115200 → RFC2217 hoặc COM → SensorStream ───┐
Camera hoặc video → YOLO11n Pose → Track → Hình học và chuyển tiếp ─┴→ Fusion
                                      └→ Phân tích chuyển động
Fusion và cảnh báo sớm từ camera/IMU → Giao diện và CSV
```

1. ESP32 đọc sáu trục IMU qua I²C, chuyển gia tốc sang g và tốc độ góc sang °/s. Firmware gửi `SENSOR,ax,ay,az,gx,gy,gz` khoảng mỗi 20 ms. Python kiểm tiền tố và sáu giá trị hữu hạn. Sensor báo `IMPACT` khi chuẩn gia tốc vượt 2 g hoặc chuẩn tốc độ góc vượt 150 °/s. Bộ đọc ghi dấu cạnh vào `IMPACT` và coi mẫu quá 0,75 s là mất kết nối.
2. YOLO11n Pose nạp checkpoint local, chạy suy luận CPU với `imgsz=480` và ngưỡng confidence 0,5. Model trả box người và 17 keypoint. Bộ phân tích hình học đo góc so với phương đứng. Thân ≤ 30° cho `UPRIGHT`. `LYING` yêu cầu thân ≥ 60° và chân quan sát được ≥ 50° cùng phía. Hệ thống trả `UNKNOWN` khi hình học mơ hồ hoặc khớp cần thiết bị che.
3. Mỗi track giữ lịch sử quan sát riêng. Fusion cần một track đủ rõ với chuyển tiếp từ trạng thái đứng sang nằm và một cạnh IMU mới tương thích về thời gian. Sau khi ghép, cần tích lũy ít nhất 1,3 s nằm quan sát được trong cửa sổ impact tối đa 5 s. Cửa sổ và bằng chứng bị giới hạn khi mất dấu hoặc có nhiều người. Thời gian hồi phục mặc định là 2 s. `FALL_DETECTED` là trạng thái hệ thống, còn `FALL` là loại sự kiện trong CSV.
4. Mô hình motion dùng 34 đặc trưng theo thời gian cho `EARLY_WARNING` từ camera. Các luật về nghiêng, hạ thấp thân và optical flow phục vụ đường dự phòng. IMU cũng có thể cảnh báo sớm với biến động dưới ngưỡng impact. Một tư thế nằm kéo dài có thể sinh `LYING_CHECK`. Cảnh báo kiểm tra và xác nhận hai nguồn có ý nghĩa khác nhau.

Xem thêm quy tắc ghép cạnh, đồng hồ và vòng đời track. [Kiến trúc chi tiết](ARCHITECTURE.md)

## Cấu trúc thư mục

```text
FallDetection_v2/
├── src/main.cpp                       # Firmware ESP32
├── platformio.ini                     # Môi trường esp32dev, Arduino, thư viện IMU
├── wokwi.toml · diagram.json          # Firmware paths, RFC2217 và mạch mô phỏng
├── python_app/                        # GUI, nguồn hình, IMU, track, fusion và CSV
│   └── learned_motion.json           # Trọng số cảnh báo sớm từ chuyển động
├── yolo11n-pose.pt                    # Checkpoint pose chạy local
├── run_app.bat · requirements.txt     # Lệnh mở GUI và phiên bản dependencies
├── test/                              # Unit test và hồi quy
├── test_videos/                       # Ba clip và mẫu manifest đánh giá CSV
├── tools/                             # Gán nhãn video và chuẩn bị dữ liệu URFD
├── licenses/                          # Giấy phép đi kèm checkpoint
├── README.md · ARCHITECTURE.md · HUONG_DAN_BAO_VE.md
├── RELEASE_NOTES.md · RELEASE_MANIFEST.md · FINAL_VERIFICATION_REPORT.md
└── SHA256SUMS.txt
```

Khi build, PlatformIO tạo `.pio/`. Khi chạy video hoặc webcam, ứng dụng tạo `results/`. Venv được cài riêng theo tài khoản Windows. [Danh mục phát hành](RELEASE_MANIFEST.md)

## Cài đặt trên Windows

1. Giải nén hoặc sao chép cả thư mục `FallDetection_v2` vào nơi có quyền ghi. Mở PowerShell tại gốc chứa `requirements.txt`, `run_app.bat` và `platformio.ini`.
2. Cài CPython 3.14 x64 có pip, lệnh `py` và Tcl/Tk. Kiểm tra phiên bản, kiến trúc và Tkinter.

   ```powershell
   py -3.14 -V
   py -3.14 -c "import struct, tkinter; print('bits:', struct.calcsize('P')*8, 'Tk:', tkinter.TkVersion)"
   ```

3. Tạo môi trường riêng, cài dependencies rồi kiểm tra. Có thể gọi thẳng interpreter trong venv mà không cần activate.

   ```powershell
   $fdEnv = Join-Path $env:LOCALAPPDATA 'FallDetection\V2\venv'
   py -3.14 -m venv $fdEnv
   $fdPython = Join-Path $fdEnv 'Scripts\python.exe'
   & $fdPython -m pip install -r .\requirements.txt
   & $fdPython -m pip check
   ```

   Kết quả mong đợi của lệnh cuối là `No broken requirements found.`. Tạo venv trên từng máy để các đường dẫn của interpreter phù hợp với hệ thống. [Tài liệu Python về venv](https://docs.python.org/3.14/library/venv.html)

4. Kiểm tra checkpoint. So sánh SHA-256 với mục checkpoint trong manifest của gói.

   ```powershell
   Get-FileHash -Algorithm SHA256 -LiteralPath .\yolo11n-pose.pt
   ```

   [SHA-256 của checkpoint](RELEASE_MANIFEST.md)

## Chạy ứng dụng

Chạy lệnh chính thức sau tại gốc dự án.

```powershell
.\run_app.bat
```

Launcher ưu tiên venv vừa cài dưới `%LOCALAPPDATA%\FallDetection\V2\venv`. Khi chưa có interpreter tại đó, launcher tìm `venv\Scripts\python.exe` cũ trong gói để tương thích các máy đã thiết lập. Nếu thiếu Tkinter hoặc thư viện, launcher chỉ dẫn quay lại mục cài đặt.

- **Video độc lập**. Chọn **Video**, chọn `test_videos/demo_fall_02.mp4`, để trống mục ghép Wokwi rồi bấm **Bắt đầu**. Quan sát `VIDEO_ONLY`, thời gian clip và trạng thái tư thế. Trên CPU, thời gian xử lý hết video có thể dài hơn thời lượng clip.
- **Webcam**. Chọn **Webcam**, nhập đúng chỉ số camera và cổng sensor rồi bấm **Bắt đầu**. Khi Wokwi chưa chạy hoặc mất dữ liệu, camera vẫn có thể chạy với `SENSOR_DISCONNECTED`.
- **Video ghép IMU**. Chỉ bật ô ghép Wokwi khi đã có sensor đang truyền dữ liệu. Dùng **Dừng** trước khi đổi nguồn. Nút **Thử chuông** kiểm tra âm thanh và nút **Đã thấy — tắt chuông** xác nhận cảnh báo. [Kịch bản demo](HUONG_DAN_BAO_VE.md)

## Mô phỏng ESP32 và MPU6050 bằng Wokwi

1. Trong VS Code, chọn **File → Open Folder** và mở đúng gốc `FallDetection_v2`. Nếu lệnh Wokwi vắng mặt, kiểm tra profile có extension và trạng thái Restricted Mode của thư mục. [Cài Wokwi cho VS Code](https://docs.wokwi.com/vscode/getting-started) · [VS Code Workspace Trust](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust)
2. Trong **PlatformIO Terminal**, build firmware. Lệnh tạo hai tệp mà `wokwi.toml` sử dụng là `.pio/build/esp32dev/firmware.bin` và `.pio/build/esp32dev/firmware.elf`. Cần build lại khi mới nhận gói hoặc đổi nguồn firmware. [Lệnh PlatformIO run](https://docs.platformio.org/en/latest/core/userguide/cmd_run.html)

   ```powershell
   pio run -e esp32dev
   ```

3. Bấm F1 và chọn **Wokwi: Start Simulator**. Giữ tab mô phỏng hiển thị và kiểm tra mạch đã chạy. Cổng mặc định là `rfc2217://localhost:4000`. [Cấu hình Wokwi](https://docs.wokwi.com/vscode/project-config)
4. Trong PowerShell tại gốc, dùng reader riêng để xem gói Serial hợp lệ và giá trị thay đổi khi chỉnh sensor. Chờ reader kết thúc trước khi mở phiên GUI dùng cùng sensor.

   ```powershell
   $fdPython = Join-Path $env:LOCALAPPDATA 'FallDetection\V2\venv\Scripts\python.exe'
   & $fdPython -B -s -X utf8 .\python_app\sensor_reader.py --duration 15
   ```

## Kiểm thử và chẩn đoán

Các lệnh dưới đây dùng trong PowerShell tại gốc để kiểm thử và xử lý sự cố. Khi chạy Python trực tiếp, đặt cùng cấu hình local như launcher.

```powershell
$fdEnv = Join-Path $env:LOCALAPPDATA 'FallDetection\V2\venv'
$fdPython = Join-Path $fdEnv 'Scripts\python.exe'
$env:YOLO_CONFIG_DIR = $fdEnv
$env:YOLO_OFFLINE = 'true'
$env:YOLO_AUTOINSTALL = 'false'

& $fdPython -B -s -X utf8 -m unittest discover -s test -v
.\run_app.bat --help
& $fdPython -B -s -X utf8 .\python_app\main.py --source video --path .\test_videos\demo_fall_02.mp4 --headless --no-alerts --log .\results\smoke_video.csv
```

Suite trong `test/` kiểm sensor, posture/motion, fusion, thiếu dữ liệu, track, pipeline ảnh/video, GUI logic và CSV. Smoke test chạy clip thật qua checkpoint local, kết thúc với số frame và tạo CSV kiểm tra riêng. Có thể chạy CLI với `--source webcam --camera 0 --duration 10 --headless --no-alerts` để kiểm camera hoặc `--source image --path <tệp-ảnh> --headless` để kiểm tư thế ảnh tĩnh. Khi dùng CLI, xem cờ hiện có bằng `python_app/main.py --help` qua interpreter của venv.

## File kết quả và log

- GUI tạo `results/gui_YYYYMMDD_HHMMSS_*.csv` cho mỗi lượt. Ô lịch sử ở dưới giao diện hiển thị diễn biến phiên đang chạy. Có thể sao lưu file CSV riêng trước khi thử lượt tiếp theo.
- CLI mặc định ghi nối vào `results/events.csv`. Dùng `--log` với đường dẫn riêng cho mỗi lượt kiểm định. Lệnh ảnh tĩnh in tư thế trên terminal.
- CSV có `timestamp` theo UTC, tư thế, trạng thái sensor và quyết định/cảnh báo. `source` phân biệt `webcam` và `video`. `video_name` và `video_seconds` định vị sự kiện trên clip. `alert_source` dùng `imu`, `camera` hoặc `fusion` khi có nguồn tương ứng. Khi xác định được, CSV ghi thêm track, thời gian tích lũy nằm và tuổi cạnh impact. Một số cột để trống ở dòng không có dữ liệu tương ứng.
- `test_videos/evaluation.csv` là mẫu manifest cho bộ có nhãn do người đánh giá tạo. Công cụ `tools/label_video.py` hỗ trợ gán cửa sổ nhãn và `python_app/evaluation.py --manifest <file.csv>` tổng hợp kết quả theo manifest đã điền. Xem căn cứ chạy thật trong [báo cáo kiểm định](FINAL_VERIFICATION_REPORT.md).

## Lỗi thường gặp

| Triệu chứng | Cách kiểm tra |
| --- | --- |
| `py`, pip hoặc Tkinter chưa có | Kiểm tra thành phần đã cài của CPython theo mục Cài đặt và mở PowerShell mới |
| Launcher báo thiếu môi trường hoặc thư viện | Xác nhận `$fdPython` trỏ vào venv, chạy lại lệnh cài từ đúng `requirements.txt` rồi chạy `pip check` |
| Báo thiếu model hoặc không đọc được video | Kiểm tra checkpoint ở project root, SHA-256, tên clip và quyền đọc |
| `pio` hoặc lệnh Wokwi chưa xuất hiện | Mở PlatformIO Terminal và kiểm tra extension trong profile đang dùng. VS Code cần mở đúng thư mục chứa `wokwi.toml` |
| Wokwi báo thiếu BIN hoặc ELF | Chạy lại `pio run -e esp32dev` từ project root và đối chiếu hai đường dẫn trong `wokwi.toml` |
| `SENSOR_DISCONNECTED` | Xem simulator còn chạy, cổng đúng và có ứng dụng khác đang giữ sensor hay không. Dùng reader riêng để kiểm gói `SENSOR` |
| Webcam lỗi mở hoặc đọc | Kiểm tra chỉ số `--camera`, quyền camera cho desktop apps và ứng dụng khác đang dùng camera |
| Tư thế thường là `UNKNOWN` | Chỉnh khung hình để thấy vai, hông và chân, giảm che khuất và cải thiện ánh sáng |
| Video nằm lâu chỉ phát lời nhắc | Kiểm tra chế độ ghép, track và thời điểm impact nếu đang thử xác nhận hai nguồn |

## Giới hạn và hướng phát triển

Fusion dùng một IMU và cần thấy track rõ trong khoảng chuyển tiếp. Camera bị che, nhiều người, góc nhìn khác hoặc dữ liệu sensor gián đoạn có thể làm thiếu bằng chứng. Ngưỡng mặc định được dùng trong kiểm thử đồ án và cần hiệu chỉnh trên dữ liệu từ thiết bị thật. Các phiên ghép clip với Wokwi dùng thao tác mô phỏng ở một cue đã biết. Kết quả đó kiểm luồng ứng dụng trong kịch bản demo.

Trên 14 clip URFD giữ lại để đối chứng, F1 cấp clip của `EARLY_WARNING` là 0,667 ở V2 learned và 0,526 ở T13. Trong nhánh replay RGB + gia tốc, V2 không xác nhận được cả 5 clip fall đủ dữ liệu. Hai phép đo đánh giá hai mức khác nhau và kết quả hiện tại giới hạn trong các clip đã kiểm. [Phạm vi kiểm định và dữ liệu](FINAL_VERIFICATION_REPORT.md)

Hướng phát triển là thu RGB và IMU thật có đồng hồ chung, gán nhãn thời điểm chuyển tiếp, mở rộng các tình huống che khuất và sinh hoạt thường ngày, rồi đánh giá trên người và môi trường chưa xuất hiện khi hiệu chỉnh. Cần đo thêm độ trễ, tỷ lệ bỏ sót, báo động nhầm và độ ổn định theo góc camera.

## Tài liệu tham khảo và giấy phép

- Checkpoint `yolo11n-pose.pt` dùng YOLO11 Pose pretrained của Ultralytics. Điều khoản đi kèm checkpoint được lưu trong gói. [YOLO11](https://docs.ultralytics.com/models/yolo11/) · [Giấy phép AGPL-3.0](licenses/Ultralytics-AGPL-3.0.txt)
- UR Fall Detection Dataset do Bogdan Kwolek và Michał Kępski công bố, dùng để đối chứng học thuật. Dữ liệu tải từ URFD được lưu riêng ngoài gói. [URFD](https://fenix.ur.edu.pl/~mkepski/ds/uf.html)
- Xem thay đổi theo phiên bản và thành phần bàn giao. [Ghi chú phát hành](RELEASE_NOTES.md) · [Manifest](RELEASE_MANIFEST.md) · [SHA-256](SHA256SUMS.txt)
