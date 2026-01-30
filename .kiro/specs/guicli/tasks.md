# Implementation Plan: guicli

## Tổng quan

Triển khai guicli - công cụ CLI Python cho tự động hóa UI "giống người" trên desktop và web. Implementation được chia thành các giai đoạn tăng dần, bắt đầu từ core infrastructure, sau đó thêm desktop automation, web automation, CV module, humanization, script execution, và cuối cùng là build/packaging.

**Công nghệ:** Python 3.8+, PyAutoGUI, pynput, Playwright, OpenCV, Click, PyYAML, Hypothesis (testing)

**Chiến lược:** Mỗi task build trên các tasks trước đó, với checkpoints để đảm bảo stability. Testing tasks được đánh dấu optional (*) để có thể skip cho MVP nhanh.

## Tasks

- [x] 1. Setup project structure và core infrastructure
  - Tạo cấu trúc thư mục: `guicli/`, `tests/unit/`, `tests/property/`, `tests/integration/`, `tests/fixtures/`
  - Setup `pyproject.toml` với dependencies: click, pyautogui, pynput, playwright, opencv-python, pyyaml, hypothesis, pytest
  - Tạo `guicli/__init__.py`, `guicli/cli.py` (entry point)
  - Tạo exception hierarchy trong `guicli/exceptions.py`: GuiCLIError, ValidationError, PlatformError, DesktopError, WebError, TemplateNotFoundError, ElementNotFoundError, ScriptError, ConfigError
  - Setup logging infrastructure cơ bản
  - _Requirements: 8.1, 8.2_

- [ ]* 1.1 Write unit tests cho exception hierarchy
  - Test exception messages và attributes
  - _Requirements: 8.1_

- [x] 2. Implement Config Manager
  - Tạo `guicli/config.py` với Config dataclass chứa tất cả config fields (jitter, speed, delay_min, delay_max, timeout, retries, retry_delay, browser, log_text, screenshot_on_error)
  - Implement ConfigManager.load_config() để đọc từ `~/.guicli/config.yaml`
  - Implement ConfigManager.merge_with_cli_args() để merge config file + CLI flags
  - Implement validation cho config values (jitter >= 0, speed > 0, etc.)
  - Hardcode default values cho tất cả parameters
  - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_

- [ ]* 2.1 Write property test cho config loading fallback chain
  - **Property 34: Config loading fallback chain**
  - **Validates: Requirements 9.1, 9.2, 9.4**

- [ ]* 2.2 Write property test cho CLI flags override
  - **Property 35: CLI flags override config file**
  - **Validates: Requirements 9.2**

- [ ]* 2.3 Write unit tests cho invalid config handling
  - Test invalid YAML syntax
  - Test invalid config values
  - _Requirements: 9.5_

- [x] 3. Implement Logger module
  - Tạo `guicli/logger.py` với Logger class
  - Implement log_action() để ghi log với format JSONL: timestamp, level, action, params, result, duration_ms, context
  - Implement log_error() với screenshot capture
  - Implement set_output() để config console/file output
  - Implement context gathering: OS, screen resolution, active window (best effort)
  - Implement text redaction khi --no-log-text
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

- [ ]* 3.1 Write property test cho log entry format
  - **Property 29: Log entry chứa các field bắt buộc**
  - **Validates: Requirements 8.1**

- [ ]* 3.2 Write property test cho log output destination
  - **Property 30: Log output đến đúng destination**
  - **Validates: Requirements 8.2, 8.3**

- [ ]* 3.3 Write property test cho screenshot on error
  - **Property 31: Failed action tạo screenshot**
  - **Validates: Requirements 8.4**

- [ ]* 3.4 Write property test cho text redaction
  - **Property 32: No-log-text redacts sensitive data**
  - **Validates: Requirements 8.5**

- [ ]* 3.5 Write property test cho context information
  - **Property 33: Log entry chứa context information**
  - **Validates: Requirements 8.7**

- [ ] 4. Checkpoint - Core infrastructure
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement Desktop Adapter
  - Tạo `guicli/adapters/desktop.py` với DesktopAdapter class
  - Implement click(x, y, button, clicks) sử dụng PyAutoGUI
  - Implement move(x, y, duration) sử dụng PyAutoGUI
  - Implement type_text(text, interval) sử dụng PyAutoGUI
  - Implement hotkey(*keys) sử dụng pynput cho cross-platform consistency
  - Implement screenshot(path) sử dụng PyAutoGUI
  - Implement get_screen_size() và get_mouse_position()
  - Implement validation: tọa độ trong bounds, button type hợp lệ
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 10.1, 10.7_

- [ ]* 5.1 Write property test cho desktop click
  - **Property 1: Desktop click thực hiện đúng tọa độ**
  - **Validates: Requirements 2.1, 5.2**

- [ ]* 5.2 Write property test cho desktop move
  - **Property 2: Desktop mouse movement đến đúng đích**
  - **Validates: Requirements 2.2, 5.2**

- [ ]* 5.3 Write property test cho desktop typing
  - **Property 3: Desktop typing tạo ra text chính xác**
  - **Validates: Requirements 2.3**

- [ ]* 5.4 Write property test cho desktop hotkey
  - **Property 4: Desktop hotkey trigger đúng tổ hợp phím**
  - **Validates: Requirements 2.4**

- [ ]* 5.5 Write property test cho desktop screenshot
  - **Property 5: Desktop screenshot tạo file ảnh hợp lệ**
  - **Validates: Requirements 2.5**

- [ ]* 5.6 Write property test cho click button types
  - **Property 6: Desktop click hỗ trợ các button types**
  - **Validates: Requirements 2.6, 2.7**

- [ ]* 5.7 Write unit tests cho validation errors
  - Test out of bounds coordinates
  - Test invalid button types
  - _Requirements: 10.1, 10.7_

- [x] 6. Implement Humanizer Layer
  - Tạo `guicli/humanizer.py` với Humanizer class
  - Implement humanize_move() với Bezier curve easing: tạo đường cong từ start đến end với 2 control points ngẫu nhiên
  - Implement humanize_click() với jitter: apply random offset ±jitter pixels
  - Implement humanize_typing() với random delays: generate delays trong [delay_min, delay_max], thêm delay dài hơn sau dấu câu
  - Implement random_sleep(min_sec, max_sec)
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.7_

- [ ]* 6.1 Write property test cho mouse easing curve
  - **Property 18: Mouse movement tạo đường cong easing**
  - **Validates: Requirements 5.1**

- [ ]* 6.2 Write property test cho click jitter range
  - **Property 19: Click jitter nằm trong range**
  - **Validates: Requirements 5.2**

- [ ]* 6.3 Write property test cho typing delays range
  - **Property 20: Typing delays nằm trong range**
  - **Validates: Requirements 5.3**

- [ ]* 6.4 Write property test cho speed parameter
  - **Property 21: Speed parameter ảnh hưởng thời gian di chuyển**
  - **Validates: Requirements 5.4**

- [ ]* 6.5 Write property test cho inter-step delays
  - **Property 22: Inter-step delays được thêm vào**
  - **Validates: Requirements 5.7**

- [x] 7. Integrate Humanizer với Desktop Adapter
  - Modify DesktopAdapter để sử dụng Humanizer cho move và click
  - Apply jitter trước khi click
  - Apply easing curve cho mouse movement
  - Apply typing delays cho type_text
  - _Requirements: 5.1, 5.2, 5.3_

- [ ] 8. Checkpoint - Desktop automation hoàn chỉnh
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Implement Web Adapter
  - Tạo `guicli/adapters/web.py` với WebAdapter class
  - Implement __init__(browser, headless) để khởi tạo Playwright browser
  - Implement navigate(url, timeout) để điều hướng đến URL
  - Implement click(selector, timeout) để click element
  - Implement type_text(selector, text, delay) để nhập text
  - Implement select(selector, value) để chọn option trong dropdown
  - Implement wait_for_selector(selector, timeout) với retry
  - Implement screenshot(path, full_page) để chụp ảnh
  - Implement close() để cleanup browser
  - Implement context manager protocol (__enter__, __exit__)
  - Hỗ trợ selector types: CSS, XPath, text, data-testid
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8_

- [ ]* 9.1 Write property test cho web navigation
  - **Property 7: Web navigation đến đúng URL**
  - **Validates: Requirements 3.1**

- [ ]* 9.2 Write property test cho web click
  - **Property 8: Web click thực hiện trên đúng element**
  - **Validates: Requirements 3.2**

- [ ]* 9.3 Write property test cho web typing
  - **Property 9: Web typing nhập đúng text vào element**
  - **Validates: Requirements 3.3**

- [ ]* 9.4 Write property test cho web select
  - **Property 10: Web select chọn đúng option**
  - **Validates: Requirements 3.4**

- [ ]* 9.5 Write property test cho web screenshot
  - **Property 11: Web screenshot tạo file ảnh hợp lệ**
  - **Validates: Requirements 3.5**

- [ ]* 9.6 Write property test cho browser support
  - **Property 12: Web adapter hỗ trợ nhiều browsers**
  - **Validates: Requirements 3.6**

- [ ]* 9.7 Write property test cho wait for selector
  - **Property 13: Web wait tìm thấy element trong timeout**
  - **Validates: Requirements 3.7**

- [ ]* 9.8 Write unit tests cho element not found error
  - Test error message chứa selector và timeout
  - _Requirements: 3.8_

- [x] 10. Implement CV Module (Computer Vision)
  - Tạo `guicli/cv_module.py` với CVModule class
  - Implement find_template(template_path, screenshot, threshold, region) sử dụng cv2.matchTemplate với TM_CCOEFF_NORMED
  - Implement find_all_templates(template_path, threshold) để tìm tất cả matches
  - Implement capture_screen(region) để chụp màn hình
  - Convert images sang grayscale để tăng tốc
  - Return tọa độ trung tâm của match tốt nhất
  - Validate threshold trong range [0.0, 1.0]
  - Cache screenshot để tránh capture lại
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [ ]* 10.1 Write property test cho template matching
  - **Property 14: Template matching tìm đúng vị trí**
  - **Validates: Requirements 4.1, 4.2**

- [ ]* 10.2 Write property test cho threshold validation
  - **Property 15: Template matching validate threshold range**
  - **Validates: Requirements 4.4**

- [ ]* 10.3 Write unit tests cho template not found
  - Test return None khi không tìm thấy
  - _Requirements: 4.3_

- [x] 11. Implement find_click action
  - Tạo action desktop.find_click trong DesktopAdapter
  - Integrate CVModule.find_template() với DesktopAdapter.click()
  - Implement retry logic với configurable retries
  - Apply jitter sau khi tìm thấy template
  - _Requirements: 4.5, 4.6_

- [ ]* 11.1 Write property test cho find-click
  - **Property 16: Find-click kết hợp tìm và click**
  - **Validates: Requirements 4.5**

- [ ] 12. Checkpoint - CV và template matching
  - Ensure all tests pass, ask the user if questions arise.

- [x] 13. Implement retry logic với exponential backoff
  - Tạo `guicli/utils/retry.py` với retry_with_backoff() decorator
  - Implement exponential backoff: delay = initial_delay * (backoff_factor ** attempt)
  - Apply cho template matching (default 3 retries, 0.5s initial)
  - Apply cho web element finding (default 3 retries, 1s initial)
  - Apply cho web navigation (default 2 retries, 2s initial)
  - _Requirements: 10.5, 14.1, 14.2, 14.3, 14.4, 14.5_

- [ ]* 13.1 Write property test cho retry count
  - **Property 17: Retry logic thực hiện đúng số lần**
  - **Validates: Requirements 4.6, 10.5, 14.1**

- [ ]* 13.2 Write property test cho exponential backoff
  - **Property 36: Exponential backoff trong retry**
  - **Validates: Requirements 14.2**

- [x] 14. Implement Action models
  - Tạo `guicli/models/actions.py` với tất cả Action dataclasses
  - Define base Action class
  - Define DesktopClickAction, DesktopMoveAction, DesktopTypeAction, DesktopHotkeyAction, DesktopFindClickAction
  - Define WebNavigateAction, WebClickAction, WebTypeAction, WebSelectAction
  - Define WaitAction, ScreenshotAction
  - _Requirements: Tất cả requirements về actions_

- [x] 15. Implement Result models
  - Tạo `guicli/models/results.py` với Result và FindResult dataclasses
  - Result chứa: success, action, duration_ms, error, screenshot_path, metadata
  - FindResult extends Result với: position, confidence
  - _Requirements: 8.1_

- [x] 16. Implement Script Parser
  - Tạo `guicli/script_parser.py` với ScriptParser class
  - Implement parse(file_path) để đọc YAML hoặc JSON
  - Detect format dựa trên file extension
  - Parse steps thành Action objects
  - Parse config section và merge với global config
  - Implement validation: required fields, valid step types, valid parameters
  - Báo lỗi với line number khi syntax error
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.7, 7.8_

- [ ]* 16.1 Write property test cho script format support
  - **Property 24: Script parser hỗ trợ YAML và JSON**
  - **Validates: Requirements 7.2, 7.3**

- [ ]* 16.2 Write property test cho step types support
  - **Property 27: Script hỗ trợ tất cả step types**
  - **Validates: Requirements 7.7**

- [ ]* 16.3 Write property test cho config override
  - **Property 28: Step-level config override global config**
  - **Validates: Requirements 7.8**

- [ ]* 16.4 Write unit tests cho invalid script syntax
  - Test YAML/JSON syntax errors
  - Test unknown step types
  - Test missing required fields
  - _Requirements: 7.4_

- [x] 17. Implement Core Orchestrator
  - Tạo `guicli/orchestrator.py` với Orchestrator class
  - Implement __init__(config, logger) để khởi tạo với config và logger
  - Implement execute_action(action) để route action đến adapter phù hợp
  - Implement execute_script(script) để chạy sequence of actions
  - Implement handle_error(error, context) để xử lý lỗi và log
  - Apply humanization delays giữa các steps
  - Stop execution khi step thất bại
  - Cleanup resources khi done hoặc error
  - _Requirements: 7.5, 7.6, 5.7_

- [ ]* 17.1 Write property test cho script execution order
  - **Property 25: Script execution theo thứ tự tuần tự**
  - **Validates: Requirements 7.5**

- [ ]* 17.2 Write property test cho stop on failure
  - **Property 26: Script dừng khi step thất bại**
  - **Validates: Requirements 7.6**

- [ ] 18. Checkpoint - Script execution
  - Ensure all tests pass, ask the user if questions arise.

- [x] 19. Implement CLI Interface
  - Tạo `guicli/cli.py` với Click framework
  - Implement main command group với global flags: --speed, --jitter, --delay-min, --delay-max, --timeout, --retries, --log, --no-log-text, --dry-run, --highlight
  - Implement subcommand: click --x --y [--button] [--jitter]
  - Implement subcommand: move --x --y [--speed] [--jitter]
  - Implement subcommand: type --text [--delay-min] [--delay-max]
  - Implement subcommand: hotkey --keys
  - Implement subcommand: wait --seconds
  - Implement subcommand: screenshot --output
  - Implement subcommand: find --template [--threshold] [--retries]
  - Implement subcommand: web --url [--click] [--type] [--browser]
  - Implement subcommand: run --script [--log] [--dry-run]
  - Implement --help cho tất cả commands
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9, 6.10, 6.11_

- [ ]* 19.1 Write property test cho CLI parsing
  - **Property 23: CLI parsing route đúng command**
  - **Validates: Requirements 6.1-6.10**

- [ ]* 19.2 Write unit tests cho CLI help
  - Test --help output cho mỗi command
  - _Requirements: 6.11_

- [x] 20. Implement input validation
  - Tạo `guicli/validation.py` với validation functions
  - Validate coordinates: trong bounds màn hình
  - Validate file paths: no path traversal, file exists (cho templates)
  - Validate URLs: whitelist protocols (http, https)
  - Validate selectors: basic syntax check
  - Validate ranges: jitter >= 0, speed > 0, threshold in [0, 1], etc.
  - Validate text length: max 10000 chars
  - Raise ValidationError với clear messages
  - _Requirements: 10.7_

- [ ]* 20.1 Write property test cho input validation
  - **Property 38: Input validation trước execution**
  - **Validates: Requirements 10.7**

- [x] 21. Implement graceful shutdown
  - Tạo `guicli/utils/shutdown.py` với signal handler
  - Register SIGINT handler
  - Set global shutdown flag khi nhận signal
  - Finish current action với timeout 5s
  - Cleanup resources: close browsers, close log files, delete temp files
  - Log shutdown event
  - Exit với code 130
  - _Requirements: 10.6_

- [ ]* 21.1 Write property test cho graceful shutdown
  - **Property 37: Graceful shutdown cleanup resources**
  - **Validates: Requirements 10.6**

- [x] 22. Implement platform-specific permission checks
  - Tạo `guicli/platform_checks.py` với check functions
  - Implement check_macos_accessibility() để kiểm tra Accessibility permission
  - Implement check_windows_input_permission() để kiểm tra input simulation permission
  - Implement get_permission_instructions(os) để trả về hướng dẫn cấp quyền
  - Raise PlatformError với instructions khi thiếu quyền
  - _Requirements: 11.1, 11.2, 11.3, 11.4_

- [ ]* 22.1 Write unit tests cho permission checks
  - Test macOS accessibility check
  - Test Windows input permission check
  - _Requirements: 11.1, 11.2_

- [ ]* 22.2 Write property test cho permission error messages
  - **Property 39: Permission errors có hướng dẫn rõ ràng**
  - **Validates: Requirements 11.3**

- [x] 23. Implement dry-run mode
  - Modify Orchestrator để support dry-run flag
  - Khi dry-run=true: print actions thay vì execute
  - Validate tất cả parameters trong dry-run
  - Calculate và hiển thị estimated duration
  - Implement highlight mode: draw rectangle tại vị trí sẽ click (optional)
  - _Requirements: 15.1, 15.2, 15.3, 15.4_

- [ ]* 23.1 Write property test cho dry-run no side effects
  - **Property 41: Dry-run không có side effects**
  - **Validates: Requirements 15.1**

- [ ]* 23.2 Write property test cho dry-run validation
  - **Property 42: Dry-run validate tất cả parameters**
  - **Validates: Requirements 15.3**

- [ ]* 23.3 Write property test cho dry-run duration estimate
  - **Property 43: Dry-run hiển thị estimated duration**
  - **Validates: Requirements 15.4**

- [ ] 24. Checkpoint - Full functionality complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 25. Implement memory management
  - Add memory profiling trong Orchestrator
  - Implement cleanup sau mỗi script: clear caches, close connections
  - Implement log file rotation: rotate khi > 100MB
  - Monitor memory usage và warn nếu > threshold
  - _Requirements: 13.4_

- [ ]* 25.1 Write property test cho no memory leak
  - **Property 40: No memory leak trong long scripts**
  - **Validates: Requirements 13.4**

- [x] 26. Write integration tests
  - Tạo `tests/integration/test_desktop_workflow.py`
  - Test workflow: find template → click → verify
  - Test workflow: move → type → hotkey
  - Tạo `tests/integration/test_web_workflow.py`
  - Test workflow: navigate → type username → type password → click login
  - Test workflow: navigate → click → screenshot
  - Tạo `tests/integration/test_script_execution.py`
  - Test full script execution với mixed desktop/web actions
  - Test error handling và recovery
  - _Requirements: Tất cả requirements_

- [x] 27. Setup build configuration
  - Tạo `guicli.spec` cho PyInstaller
  - Configure hidden imports: playwright, cv2, pyautogui, pynput
  - Configure data files: templates
  - Configure binary options: console=True, upx=True
  - Tạo `guicli-noweb.spec` cho build without Playwright
  - _Requirements: 12.1, 12.2, 12.3, 12.5, 12.6_

- [x] 28. Create build scripts
  - Tạo `Makefile` với targets: build-win, build-mac, build-linux, build-all, build-no-web
  - Implement build-win: PyInstaller + bundle Chromium
  - Implement build-mac: PyInstaller + bundle Chromium + sign (optional)
  - Implement build-linux: PyInstaller + bundle Chromium
  - Implement build-no-web: PyInstaller without Playwright
  - Test builds trên từng platform
  - _Requirements: 12.1, 12.2, 12.3, 12.5, 12.6, 12.7_

- [x] 29. Create documentation
  - Tạo README.md với installation instructions cho từng OS
  - Tạo USAGE.md với examples cho tất cả commands
  - Tạo SCRIPTING.md với script format documentation và examples
  - Tạo TROUBLESHOOTING.md với common issues và solutions
  - Document permission requirements cho từng OS
  - _Requirements: 1.1, 1.2, 1.3, 11.1, 11.2, 11.3_

- [ ] 30. Final testing và polish
  - Run full test suite trên Windows, macOS, Linux
  - Test binaries trên clean VMs
  - Fix any platform-specific bugs
  - Optimize performance: profile và optimize hotspots
  - Polish error messages và help text
  - Generate test coverage report (target >80%)
  - _Requirements: 1.1, 1.2, 1.3, 13.1, 13.2, 13.3_

- [ ] 31. Final checkpoint - Release ready
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks đánh dấu `*` là optional và có thể skip để có MVP nhanh hơn
- Mỗi task tham chiếu đến requirements cụ thể để đảm bảo traceability
- Checkpoints đảm bảo validation tăng dần sau mỗi giai đoạn chính
- Property tests validate correctness properties trên nhiều inputs ngẫu nhiên (100+ iterations)
- Unit tests validate examples cụ thể, edge cases, và error conditions
- Integration tests validate end-to-end workflows
- Build tasks ở cuối vì cần full functionality để test
