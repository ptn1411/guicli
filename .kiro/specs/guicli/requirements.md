# Tài liệu Yêu cầu - guicli

## Giới thiệu

guicli là công cụ CLI Python cho phép tự động hóa tương tác với giao diện người dùng (UI) theo cách "giống người thật". Công cụ hỗ trợ cả ứng dụng desktop và web, với khả năng mô phỏng hành vi người dùng tự nhiên thông qua randomization, jitter, và timing delays. Hệ thống có thể được điều khiển trực tiếp qua CLI hoặc thông qua file kịch bản YAML/JSON.

## Thuật ngữ

- **guicli**: Tên hệ thống CLI chính
- **Desktop_Adapter**: Module xử lý tương tác với ứng dụng desktop (PyAutoGUI, pynput)
- **Web_Adapter**: Module xử lý tương tác với trình duyệt web (Playwright)
- **CV_Module**: Module xử lý computer vision (OpenCV) cho template matching
- **Humanizer**: Module tạo hành vi "giống người" (jitter, delays, easing)
- **Script_Parser**: Module phân tích file kịch bản YAML/JSON
- **Logger**: Module ghi log hoạt động
- **Template_Match**: Kỹ thuật tìm kiếm UI element bằng cách so khớp ảnh mẫu
- **Jitter**: Độ lệch ngẫu nhiên của tọa độ (±pixels)
- **Easing**: Đường cong chuyển động mượt mà của chuột
- **Selector**: Chuỗi định danh element trong web (CSS, XPath, text)

## Yêu cầu

### Yêu cầu 1: Hỗ trợ đa nền tảng

**User Story:** Là người dùng, tôi muốn chạy guicli trên Windows, macOS và Linux, để có thể tự động hóa UI trên bất kỳ hệ điều hành nào tôi sử dụng.

#### Tiêu chí chấp nhận

1. THE guicli SHALL chạy được trên Windows 10/11
2. THE guicli SHALL chạy được trên macOS 11+
3. THE guicli SHALL chạy được trên Linux (Ubuntu 20.04+, Fedora 35+)
4. WHEN guicli khởi động trên một nền tảng không được hỗ trợ, THEN THE guicli SHALL hiển thị thông báo lỗi rõ ràng
5. THE guicli SHALL được build thành binary độc lập cho từng hệ điều hành

### Yêu cầu 2: Thao tác Desktop cơ bản

**User Story:** Là người dùng, tôi muốn điều khiển chuột và bàn phím trên desktop, để tự động hóa các tác vụ với ứng dụng desktop.

#### Tiêu chí chấp nhận

1. WHEN người dùng gọi lệnh click với tọa độ, THEN THE Desktop_Adapter SHALL thực hiện click chuột tại tọa độ đó
2. WHEN người dùng gọi lệnh move với tọa độ, THEN THE Desktop_Adapter SHALL di chuyển con trỏ chuột đến tọa độ đó
3. WHEN người dùng gọi lệnh type với text, THEN THE Desktop_Adapter SHALL gõ text vào vị trí focus hiện tại
4. WHEN người dùng gọi lệnh hotkey với tổ hợp phím, THEN THE Desktop_Adapter SHALL thực hiện tổ hợp phím đó
5. WHEN người dùng gọi lệnh screenshot, THEN THE Desktop_Adapter SHALL chụp màn hình và lưu file ảnh
6. THE Desktop_Adapter SHALL hỗ trợ click trái, phải, và giữa chuột
7. THE Desktop_Adapter SHALL hỗ trợ double-click và triple-click

### Yêu cầu 3: Thao tác Web với Playwright

**User Story:** Là người dùng, tôi muốn tự động hóa tương tác với trình duyệt web, để kiểm thử hoặc tự động hóa các tác vụ web.

#### Tiêu chí chấp nhận

1. WHEN người dùng gọi lệnh web navigate với URL, THEN THE Web_Adapter SHALL mở trình duyệt và điều hướng đến URL đó
2. WHEN người dùng gọi lệnh web click với selector, THEN THE Web_Adapter SHALL click vào element khớp với selector
3. WHEN người dùng gọi lệnh web type với selector và text, THEN THE Web_Adapter SHALL nhập text vào element khớp với selector
4. WHEN người dùng gọi lệnh web select với selector và giá trị, THEN THE Web_Adapter SHALL chọn option trong dropdown
5. WHEN người dùng gọi lệnh web screenshot, THEN THE Web_Adapter SHALL chụp ảnh trang web hiện tại
6. THE Web_Adapter SHALL hỗ trợ Chrome, Edge, và Firefox
7. THE Web_Adapter SHALL hỗ trợ chờ element xuất hiện với timeout
8. WHEN element không tồn tại sau timeout, THEN THE Web_Adapter SHALL báo lỗi rõ ràng

### Yêu cầu 4: Template Matching với OpenCV

**User Story:** Là người dùng, tôi muốn tìm và click vào UI element bằng ảnh mẫu, để tự động hóa UI khi không có selector hoặc tọa độ cố định.

#### Tiêu chí chấp nhận

1. WHEN người dùng gọi lệnh find với ảnh template, THEN THE CV_Module SHALL tìm kiếm vị trí khớp với template trên màn hình
2. WHEN template được tìm thấy với độ tin cậy >= threshold, THEN THE CV_Module SHALL trả về tọa độ trung tâm của vùng khớp
3. WHEN template không được tìm thấy, THEN THE CV_Module SHALL trả về lỗi hoặc None
4. THE CV_Module SHALL hỗ trợ tham số threshold từ 0.0 đến 1.0
5. WHEN người dùng gọi lệnh find_click với template, THEN THE guicli SHALL tìm template và click vào vị trí tìm được
6. THE CV_Module SHALL hỗ trợ retry với số lần thử cấu hình được

### Yêu cầu 5: Hành vi "giống người" (Humanization)

**User Story:** Là người dùng, tôi muốn các thao tác có vẻ tự nhiên như người thật, để tránh bị phát hiện là bot hoặc tạo trải nghiệm demo chân thực.

#### Tiêu chí chấp nhận

1. WHEN di chuyển chuột, THEN THE Humanizer SHALL tạo đường cong easing thay vì di chuyển thẳng
2. WHEN click chuột, THEN THE Humanizer SHALL thêm jitter ngẫu nhiên ±N pixels vào tọa độ đích
3. WHEN gõ phím, THEN THE Humanizer SHALL thêm delay ngẫu nhiên giữa các ký tự trong khoảng [delay_min, delay_max]
4. THE Humanizer SHALL hỗ trợ tham số speed để điều chỉnh tốc độ di chuyển chuột
5. THE Humanizer SHALL hỗ trợ tham số jitter để điều chỉnh độ lệch tọa độ
6. THE Humanizer SHALL hỗ trợ tham số delay_min và delay_max cho typing
7. WHEN thực hiện sequence các bước, THEN THE Humanizer SHALL thêm sleep ngẫu nhiên giữa các bước

### Yêu cầu 6: CLI Interface

**User Story:** Là người dùng, tôi muốn gọi các lệnh trực tiếp từ terminal, để thực hiện thao tác nhanh mà không cần viết script.

#### Tiêu chí chấp nhận

1. THE guicli SHALL cung cấp lệnh `guicli click --x X --y Y` để click tại tọa độ
2. THE guicli SHALL cung cấp lệnh `guicli move --x X --y Y` để di chuyển chuột
3. THE guicli SHALL cung cấp lệnh `guicli type --text TEXT` để gõ text
4. THE guicli SHALL cung cấp lệnh `guicli hotkey --keys KEYS` để thực hiện tổ hợp phím
5. THE guicli SHALL cung cấp lệnh `guicli wait --seconds N` để chờ N giây
6. THE guicli SHALL cung cấp lệnh `guicli screenshot --output PATH` để chụp màn hình
7. THE guicli SHALL cung cấp lệnh `guicli find --template PATH` để tìm template
8. THE guicli SHALL cung cấp lệnh `guicli web --url URL --click SELECTOR` để thao tác web
9. THE guicli SHALL cung cấp lệnh `guicli run --script PATH` để chạy file kịch bản
10. THE guicli SHALL hỗ trợ các flag chung: --speed, --jitter, --delay-min, --delay-max, --timeout
11. WHEN người dùng gọi `guicli --help`, THEN THE guicli SHALL hiển thị hướng dẫn đầy đủ

### Yêu cầu 7: Script Execution (YAML/JSON)

**User Story:** Là người dùng, tôi muốn định nghĩa chuỗi thao tác trong file YAML/JSON, để tái sử dụng và quản lý các workflow phức tạp.

#### Tiêu chí chấp nhận

1. WHEN người dùng gọi `guicli run --script FILE`, THEN THE Script_Parser SHALL đọc và phân tích file
2. THE Script_Parser SHALL hỗ trợ định dạng YAML
3. THE Script_Parser SHALL hỗ trợ định dạng JSON
4. WHEN file script chứa cú pháp không hợp lệ, THEN THE Script_Parser SHALL báo lỗi với dòng và vị trí lỗi
5. THE guicli SHALL thực hiện các bước trong script theo thứ tự tuần tự
6. WHEN một bước thất bại, THEN THE guicli SHALL dừng execution và báo lỗi
7. THE Script_Parser SHALL hỗ trợ các loại bước: desktop.click, desktop.move, desktop.type, desktop.hotkey, desktop.find_click, web.navigate, web.click, web.type, web.select, wait
8. THE Script_Parser SHALL cho phép override tham số humanization cho từng bước riêng lẻ

### Yêu cầu 8: Logging và Traceability

**User Story:** Là người dùng, tôi muốn xem log chi tiết các thao tác đã thực hiện, để debug và audit các automation workflow.

#### Tiêu chí chấp nhận

1. THE Logger SHALL ghi log mỗi action với timestamp, loại action, tham số, và kết quả
2. THE Logger SHALL ghi log ra console theo mặc định
3. WHEN người dùng chỉ định --log PATH, THEN THE Logger SHALL ghi log ra file định dạng JSONL
4. WHEN một action thất bại, THEN THE Logger SHALL chụp screenshot và lưu đường dẫn vào log
5. WHEN người dùng chỉ định --no-log-text, THEN THE Logger SHALL không ghi nội dung text nhạy cảm vào log
6. THE Logger SHALL ghi log level: INFO, WARNING, ERROR
7. THE Logger SHALL bao gồm thông tin context: OS, screen resolution, active window

### Yêu cầu 9: Configuration Management

**User Story:** Là người dùng, tôi muốn lưu cấu hình mặc định, để không phải truyền các tham số giống nhau mỗi lần chạy.

#### Tiêu chí chấp nhận

1. THE guicli SHALL đọc config từ file `~/.guicli/config.yaml` nếu tồn tại
2. THE guicli SHALL cho phép override config bằng CLI flags
3. THE guicli SHALL hỗ trợ config mặc định cho: jitter, speed, delay_min, delay_max, timeout, browser
4. WHEN file config không tồn tại, THEN THE guicli SHALL sử dụng giá trị mặc định hardcoded
5. WHEN file config chứa cú pháp không hợp lệ, THEN THE guicli SHALL báo warning và sử dụng giá trị mặc định

### Yêu cầu 10: Safety và Error Handling

**User Story:** Là người dùng, tôi muốn hệ thống xử lý lỗi một cách an toàn, để tránh hành vi không mong muốn hoặc crash.

#### Tiêu chí chấp nhận

1. WHEN click tại tọa độ ngoài màn hình, THEN THE guicli SHALL báo lỗi và không thực hiện click
2. WHEN hệ thống có nhiều màn hình, THEN THE guicli SHALL xác nhận màn hình đích trước khi click theo tọa độ
3. WHEN template không tìm thấy sau số lần retry, THEN THE guicli SHALL báo lỗi rõ ràng
4. WHEN web element không tìm thấy sau timeout, THEN THE guicli SHALL báo lỗi với selector và timeout
5. THE guicli SHALL hỗ trợ retry với backoff cho các thao tác find và web
6. WHEN người dùng nhấn Ctrl+C, THEN THE guicli SHALL dừng gracefully và cleanup resources
7. THE guicli SHALL validate tất cả tham số đầu vào trước khi thực hiện action

### Yêu cầu 11: Permissions và Access Control

**User Story:** Là người dùng, tôi muốn được hướng dẫn cấp quyền cần thiết, để guicli hoạt động đúng trên hệ điều hành của tôi.

#### Tiêu chí chấp nhận

1. WHEN chạy trên macOS lần đầu, THEN THE guicli SHALL kiểm tra và yêu cầu Accessibility permission
2. WHEN chạy trên Windows, THEN THE guicli SHALL kiểm tra quyền input simulation
3. WHEN thiếu quyền cần thiết, THEN THE guicli SHALL hiển thị hướng dẫn cấp quyền cụ thể cho OS
4. THE guicli SHALL không crash khi thiếu quyền mà báo lỗi rõ ràng

### Yêu cầu 12: Build và Distribution

**User Story:** Là người phát triển, tôi muốn build binary độc lập cho từng OS, để người dùng cuối không cần cài Python hay dependencies.

#### Tiêu chí chấp nhận

1. THE guicli SHALL cung cấp script `make build-win` để build binary cho Windows
2. THE guicli SHALL cung cấp script `make build-mac` để build binary cho macOS
3. THE guicli SHALL cung cấp script `make build-linux` để build binary cho Linux
4. THE guicli SHALL bundle Playwright browser (Chromium) trong binary
5. WHERE người dùng chỉ định flag --no-web, THE guicli SHALL build binary không bao gồm Playwright
6. THE guicli SHALL sử dụng PyInstaller hoặc Nuitka để tạo binary
7. THE guicli SHALL có kích thước binary hợp lý (<200MB với browser, <50MB không có browser)

### Yêu cầu 13: Performance

**User Story:** Là người dùng, tôi muốn các thao tác thực hiện nhanh, để automation workflow không bị chậm không cần thiết.

#### Tiêu chí chấp nhận

1. WHEN thực hiện một action, THE guicli SHALL có overhead <100ms (không tính humanization delays)
2. WHEN tìm template với OpenCV, THE CV_Module SHALL hoàn thành trong <500ms cho ảnh màn hình full HD
3. WHEN khởi động web browser, THE Web_Adapter SHALL hoàn thành trong <3 giây
4. THE guicli SHALL không leak memory khi chạy script dài (>100 bước)

### Yêu cầu 14: Reliability và Retry Logic

**User Story:** Là người dùng, tôi muốn hệ thống tự động retry khi gặp lỗi tạm thời, để tăng độ tin cậy của automation.

#### Tiêu chí chấp nhận

1. WHEN template matching thất bại, THE guicli SHALL retry với số lần cấu hình được (mặc định 3)
2. WHEN web element không tìm thấy, THE Web_Adapter SHALL retry với backoff exponential
3. THE guicli SHALL hỗ trợ tham số --retries để cấu hình số lần retry
4. THE guicli SHALL hỗ trợ tham số --retry-delay để cấu hình delay giữa các lần retry
5. WHEN retry hết số lần cho phép, THEN THE guicli SHALL báo lỗi cuối cùng

### Yêu cầu 15: Dry-run và Preview Mode

**User Story:** Là người dùng, tôi muốn xem trước các thao tác sẽ được thực hiện, để kiểm tra script trước khi chạy thật.

#### Tiêu chí chấp nhận

1. WHEN người dùng chỉ định flag --dry-run, THEN THE guicli SHALL hiển thị các bước sẽ thực hiện mà không thực sự thực hiện
2. WHERE flag --highlight được chỉ định, THE guicli SHALL highlight vùng sẽ click trên màn hình
3. WHEN ở chế độ dry-run, THE guicli SHALL validate tất cả tham số và báo lỗi nếu có
4. THE guicli SHALL hiển thị thời gian ước tính để hoàn thành script trong dry-run mode
