# Tài liệu Thiết kế - guicli

## Tổng quan

guicli là công cụ CLI Python cho phép tự động hóa tương tác UI "giống người" trên cả desktop và web. Hệ thống được thiết kế theo kiến trúc modular với các adapter riêng biệt cho desktop (PyAutoGUI/pynput), web (Playwright), và computer vision (OpenCV). Layer humanization tạo hành vi tự nhiên thông qua randomization và easing. CLI interface hỗ trợ cả lệnh trực tiếp và script execution (YAML/JSON).

**Công nghệ chính:**
- Python 3.8+
- PyAutoGUI + pynput (desktop automation)
- Playwright (web automation)
- OpenCV (template matching)
- Click/argparse (CLI framework)
- PyYAML (script parsing)
- PyInstaller/Nuitka (binary packaging)

## Kiến trúc

### Kiến trúc tổng thể

```
┌─────────────────────────────────────────────────────────┐
│                     CLI Interface                        │
│              (click framework + argparse)                │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                  Core Orchestrator                       │
│         (command routing, config, logging)               │
└─────┬──────────┬──────────┬──────────┬─────────────────┘
      │          │          │          │
┌─────▼────┐ ┌──▼─────┐ ┌──▼──────┐ ┌▼──────────────────┐
│ Desktop  │ │  Web   │ │   CV    │ │  Script Parser    │
│ Adapter  │ │Adapter │ │ Module  │ │   (YAML/JSON)     │
└─────┬────┘ └──┬─────┘ └──┬──────┘ └───────────────────┘
      │          │          │
┌─────▼──────────▼──────────▼────────────────────────────┐
│                   Humanizer Layer                       │
│        (jitter, easing, delays, randomization)          │
└─────────────────────────────────────────────────────────┘
      │          │          │
┌─────▼────┐ ┌──▼─────┐ ┌──▼──────┐
│PyAutoGUI │ │Playwright│ │ OpenCV │
│ pynput   │ │          │ │        │
└──────────┘ └──────────┘ └────────┘
```

### Luồng xử lý

1. **CLI Input** → Parse arguments/flags
2. **Config Loading** → Merge config file + CLI flags
3. **Command Routing** → Chọn adapter phù hợp
4. **Humanization** → Apply jitter/delays/easing
5. **Execution** → Thực hiện action qua adapter
6. **Logging** → Ghi log kết quả + screenshot nếu lỗi
7. **Retry Logic** → Retry nếu thất bại (configurable)

## Các thành phần và giao diện

### 1. CLI Interface Module

**Trách nhiệm:** Parse CLI arguments, route commands, hiển thị help

**Interface:**
```python
class CLIInterface:
    def parse_args(argv: List[str]) -> Namespace
    def execute_command(args: Namespace) -> int
    def show_help(command: Optional[str] = None) -> None
```

**Commands:**
- `guicli click --x X --y Y [--button left|right|middle] [--jitter N]`
- `guicli move --x X --y Y [--speed N] [--jitter N]`
- `guicli type --text TEXT [--delay-min N] [--delay-max N]`
- `guicli hotkey --keys KEY1+KEY2+...`
- `guicli wait --seconds N` (hỗ trợ range: "1-3")
- `guicli screenshot --output PATH`
- `guicli find --template PATH [--threshold N] [--retries N]`
- `guicli web --url URL [--click SELECTOR] [--type SELECTOR TEXT] [--browser chrome|firefox|edge]`
- `guicli run --script PATH [--log PATH] [--dry-run]`

**Global flags:**
- `--speed N` (0.1-10.0, mặc định 1.0)
- `--jitter N` (pixels, mặc định 2)
- `--delay-min N` (seconds, mặc định 0.05)
- `--delay-max N` (seconds, mặc định 0.2)
- `--timeout N` (seconds, mặc định 10)
- `--retries N` (mặc định 3)
- `--log PATH` (JSONL output)
- `--no-log-text` (không log text nhạy cảm)
- `--dry-run` (preview mode)
- `--highlight` (highlight vùng click)

### 2. Core Orchestrator

**Trách nhiệm:** Điều phối giữa các module, quản lý config, logging, error handling

**Interface:**
```python
class Orchestrator:
    def __init__(config: Config, logger: Logger)
    def execute_action(action: Action) -> Result
    def execute_script(script: Script) -> List[Result]
    def handle_error(error: Exception, context: Dict) -> None
```

**Config structure:**
```python
@dataclass
class Config:
    jitter: int = 2
    speed: float = 1.0
    delay_min: float = 0.05
    delay_max: float = 0.2
    timeout: int = 10
    retries: int = 3
    retry_delay: float = 0.5
    browser: str = "chromium"
    log_text: bool = True
    screenshot_on_error: bool = True
```

### 3. Desktop Adapter

**Trách nhiệm:** Thực hiện thao tác desktop qua PyAutoGUI và pynput

**Interface:**
```python
class DesktopAdapter:
    def click(x: int, y: int, button: str = "left", clicks: int = 1) -> None
    def move(x: int, y: int, duration: float = 0.5) -> None
    def type_text(text: str, interval: float = 0.1) -> None
    def hotkey(*keys: str) -> None
    def screenshot(path: str) -> str
    def get_screen_size() -> Tuple[int, int]
    def get_mouse_position() -> Tuple[int, int]
```

**Implementation notes:**
- Sử dụng PyAutoGUI cho click, move, screenshot
- Sử dụng pynput cho hotkey phức tạp và cross-platform consistency
- Validate tọa độ trong bounds màn hình trước khi thực hiện
- Hỗ trợ multi-monitor: detect active screen

### 4. Web Adapter

**Trách nhiệm:** Thực hiện thao tác web qua Playwright

**Interface:**
```python
class WebAdapter:
    def __init__(browser: str = "chromium", headless: bool = False)
    def navigate(url: str, timeout: int = 30) -> None
    def click(selector: str, timeout: int = 10) -> None
    def type_text(selector: str, text: str, delay: float = 0.1) -> None
    def select(selector: str, value: str) -> None
    def wait_for_selector(selector: str, timeout: int = 10) -> None
    def screenshot(path: str, full_page: bool = False) -> str
    def close() -> None
```

**Selector types hỗ trợ:**
- CSS: `#id`, `.class`, `tag`
- XPath: `//div[@id='test']`
- Text: `text=Login`, `text=/regex/`
- Playwright-specific: `data-testid=submit`

**Implementation notes:**
- Context manager để auto-cleanup browser
- Retry với exponential backoff cho network errors
- Screenshot full page hoặc viewport
- Hỗ trợ wait strategies: visible, attached, stable

### 5. CV Module (Computer Vision)

**Trách nhiệm:** Template matching với OpenCV

**Interface:**
```python
class CVModule:
    def find_template(
        template_path: str,
        screenshot: Optional[np.ndarray] = None,
        threshold: float = 0.8,
        region: Optional[Tuple[int, int, int, int]] = None
    ) -> Optional[Tuple[int, int]]
    
    def find_all_templates(
        template_path: str,
        threshold: float = 0.8
    ) -> List[Tuple[int, int]]
    
    def capture_screen(region: Optional[Tuple] = None) -> np.ndarray
```

**Algorithm:**
- Sử dụng `cv2.matchTemplate()` với method `TM_CCOEFF_NORMED`
- Trả về tọa độ trung tâm của match tốt nhất
- Hỗ trợ multi-scale matching nếu template không tìm thấy ở scale gốc
- Cache screenshot để tránh capture lại khi find nhiều template

**Implementation notes:**
- Convert ảnh sang grayscale để tăng tốc
- Threshold mặc định 0.8 (80% confidence)
- Retry với slight delays để UI có thời gian render

### 6. Humanizer Layer

**Trách nhiệm:** Tạo hành vi "giống người" cho các thao tác

**Interface:**
```python
class Humanizer:
    def humanize_move(
        start: Tuple[int, int],
        end: Tuple[int, int],
        speed: float = 1.0,
        jitter: int = 2
    ) -> List[Tuple[int, int]]
    
    def humanize_click(
        x: int, y: int,
        jitter: int = 2
    ) -> Tuple[int, int]
    
    def humanize_typing(
        text: str,
        delay_min: float = 0.05,
        delay_max: float = 0.2
    ) -> List[Tuple[str, float]]
    
    def random_sleep(min_sec: float, max_sec: float) -> None
```

**Algorithms:**

**Mouse movement easing:**
```python
def bezier_curve(start, end, control_points, steps=50):
    # Tạo đường cong Bezier với 2 control points ngẫu nhiên
    # Giữa start và end để tạo chuyển động tự nhiên
    t_values = np.linspace(0, 1, steps)
    curve = []
    for t in t_values:
        point = (1-t)³*start + 3*(1-t)²*t*cp1 + 3*(1-t)*t²*cp2 + t³*end
        curve.append(point)
    return curve
```

**Jitter application:**
```python
def apply_jitter(x, y, jitter):
    offset_x = random.randint(-jitter, jitter)
    offset_y = random.randint(-jitter, jitter)
    return (x + offset_x, y + offset_y)
```

**Typing delays:**
```python
def generate_typing_delays(text, delay_min, delay_max):
    delays = []
    for char in text:
        base_delay = random.uniform(delay_min, delay_max)
        # Thêm delay dài hơn sau dấu câu
        if char in '.!?,;:':
            base_delay *= random.uniform(1.5, 2.5)
        # Delay ngắn hơn cho space
        elif char == ' ':
            base_delay *= random.uniform(0.5, 0.8)
        delays.append((char, base_delay))
    return delays
```

### 7. Script Parser

**Trách nhiệm:** Parse và validate YAML/JSON scripts

**Interface:**
```python
class ScriptParser:
    def parse(file_path: str) -> Script
    def validate(script: Script) -> List[ValidationError]
```

**Script schema:**
```yaml
# Ví dụ script YAML
version: "1.0"
config:
  jitter: 5
  speed: 1.2
  timeout: 15

steps:
  - type: desktop.click
    x: 500
    y: 400
    button: left
    jitter: 3  # Override config
    
  - type: desktop.type
    text: "Hello World"
    delay_min: 0.08
    delay_max: 0.15
    
  - type: desktop.hotkey
    keys: ["ctrl", "a"]
    
  - type: wait
    seconds: "1-2"  # Random trong khoảng
    
  - type: desktop.find_click
    template: "buttons/ok.png"
    threshold: 0.85
    retries: 5
    timeout: 10
    
  - type: web.navigate
    url: "https://example.com"
    
  - type: web.click
    selector: "text=Login"
    timeout: 5
    
  - type: web.type
    selector: "#username"
    text: "user123"
    human:
      jitter: 2
      delay_min: 0.05
      delay_max: 0.18
      
  - type: web.screenshot
    output: "screenshots/result.png"
    full_page: true
```

**Validation rules:**
- Kiểm tra required fields cho mỗi step type
- Validate ranges (jitter >= 0, speed > 0, etc.)
- Validate file paths (template images exist)
- Validate selectors syntax
- Detect circular dependencies nếu có includes

### 8. Logger

**Trách nhiệm:** Ghi log actions và results

**Interface:**
```python
class Logger:
    def log_action(action: Action, result: Result) -> None
    def log_error(error: Exception, context: Dict, screenshot_path: Optional[str]) -> None
    def set_output(console: bool = True, file: Optional[str] = None) -> None
```

**Log format (JSONL):**
```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "action": "desktop.click",
  "params": {"x": 500, "y": 400, "button": "left", "jitter": 2},
  "result": "success",
  "duration_ms": 45,
  "context": {
    "os": "Windows",
    "screen_resolution": "1920x1080",
    "active_window": "Chrome"
  }
}
```

**Error log với screenshot:**
```json
{
  "timestamp": "2024-01-15T10:31:12.456Z",
  "level": "ERROR",
  "action": "desktop.find_click",
  "params": {"template": "ok.png", "threshold": 0.8},
  "error": "Template not found after 3 retries",
  "screenshot": "/tmp/guicli_error_20240115_103112.png",
  "context": {...}
}
```

### 9. Config Manager

**Trách nhiệm:** Load và merge config từ file + CLI

**Interface:**
```python
class ConfigManager:
    def load_config(path: str = "~/.guicli/config.yaml") -> Config
    def merge_with_cli_args(config: Config, args: Namespace) -> Config
    def validate_config(config: Config) -> List[ValidationError]
```

**Config file format:**
```yaml
# ~/.guicli/config.yaml
defaults:
  jitter: 3
  speed: 1.0
  delay_min: 0.05
  delay_max: 0.2
  timeout: 10
  retries: 3
  retry_delay: 0.5

web:
  browser: chromium
  headless: false
  
logging:
  console: true
  file: null
  log_text: true
  screenshot_on_error: true

profiles:
  fast:
    jitter: 1
    speed: 2.0
    delay_min: 0.02
    delay_max: 0.08
    
  careful:
    jitter: 5
    speed: 0.5
    delay_min: 0.1
    delay_max: 0.3
    retries: 5
```

**Merge priority:** CLI args > Profile > Config file > Hardcoded defaults

## Mô hình dữ liệu

### Action Models

```python
from dataclasses import dataclass
from typing import Optional, Dict, Any, Literal

@dataclass
class Action:
    type: str
    params: Dict[str, Any]
    humanize: Optional[Dict[str, Any]] = None

@dataclass
class DesktopClickAction(Action):
    x: int
    y: int
    button: Literal["left", "right", "middle"] = "left"
    clicks: int = 1
    jitter: int = 2

@dataclass
class DesktopMoveAction(Action):
    x: int
    y: int
    speed: float = 1.0
    jitter: int = 2

@dataclass
class DesktopTypeAction(Action):
    text: str
    delay_min: float = 0.05
    delay_max: float = 0.2

@dataclass
class DesktopHotkeyAction(Action):
    keys: List[str]

@dataclass
class DesktopFindClickAction(Action):
    template: str
    threshold: float = 0.8
    retries: int = 3
    timeout: int = 10
    jitter: int = 2

@dataclass
class WebNavigateAction(Action):
    url: str
    timeout: int = 30

@dataclass
class WebClickAction(Action):
    selector: str
    timeout: int = 10

@dataclass
class WebTypeAction(Action):
    selector: str
    text: str
    delay: float = 0.1

@dataclass
class WaitAction(Action):
    seconds: float  # hoặc tuple (min, max) cho random

@dataclass
class ScreenshotAction(Action):
    output: str
    full_page: bool = False
```

### Result Models

```python
@dataclass
class Result:
    success: bool
    action: Action
    duration_ms: int
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    metadata: Dict[str, Any] = None

@dataclass
class FindResult(Result):
    position: Optional[Tuple[int, int]] = None
    confidence: Optional[float] = None
```

### Script Model

```python
@dataclass
class Script:
    version: str
    config: Optional[Config]
    steps: List[Action]
    metadata: Dict[str, Any] = None
```

## Thuộc tính Đúng đắn (Correctness Properties)

*Thuộc tính đúng đắn (property) là một đặc điểm hoặc hành vi phải đúng trong mọi trường hợp thực thi hợp lệ của hệ thống - về bản chất, đây là một phát biểu chính thức về những gì hệ thống nên làm. Các thuộc tính này đóng vai trò cầu nối giữa đặc tả có thể đọc được bởi con người và các đảm bảo đúng đắn có thể kiểm chứng bằng máy.*


### Property Reflection

Sau khi phân tích prework, tôi xác định các properties có thể gộp hoặc loại bỏ để tránh redundancy:

**Gộp lại:**
- Properties 5.2, 5.5 về jitter → Gộp thành một property về jitter application
- Properties 5.3, 5.6 về typing delays → Gộp thành một property về typing humanization
- Properties 4.6, 10.5, 14.1 về retry logic → Gộp thành một property tổng quát về retry
- Properties 7.2, 7.3 về YAML/JSON → Gộp thành một property về script format support
- Properties 2.6, 2.7 về click types → Gộp thành một property về click variations
- Properties 9.1, 9.4 về config loading → Gộp thành một property về config fallback chain

**Loại bỏ (đã được cover bởi properties khác):**
- Property 6.11 về CLI help → Không cần test riêng, là phần của CLI interface
- Properties về platform support (1.1-1.3) → Gộp thành integration tests, không cần properties riêng

**Kết quả:** Từ ~60 properties ban đầu, sau reflection còn ~35 properties độc lập và có giá trị.

### Danh sách Correctness Properties

**Property 1: Desktop click thực hiện đúng tọa độ**
*Với bất kỳ* tọa độ (x, y) hợp lệ trong bounds màn hình, sau khi gọi desktop.click(x, y), vị trí click được ghi nhận phải nằm trong khoảng [x-jitter, x+jitter] × [y-jitter, y+jitter]
**Validates: Requirements 2.1, 5.2**

**Property 2: Desktop mouse movement đến đúng đích**
*Với bất kỳ* tọa độ đích (x, y) hợp lệ, sau khi gọi desktop.move(x, y), vị trí chuột cuối cùng phải nằm trong khoảng [x-jitter, x+jitter] × [y-jitter, y+jitter]
**Validates: Requirements 2.2, 5.2**

**Property 3: Desktop typing tạo ra text chính xác**
*Với bất kỳ* chuỗi text không rỗng, sau khi gọi desktop.type(text), text xuất hiện ở vị trí focus phải khớp với input text
**Validates: Requirements 2.3**

**Property 4: Desktop hotkey trigger đúng tổ hợp phím**
*Với bất kỳ* tổ hợp phím hợp lệ (ví dụ: ["ctrl", "c"]), sau khi gọi desktop.hotkey(keys), event tương ứng phải được trigger
**Validates: Requirements 2.4**

**Property 5: Desktop screenshot tạo file ảnh hợp lệ**
*Với bất kỳ* đường dẫn output hợp lệ, sau khi gọi desktop.screenshot(path), file phải tồn tại và có định dạng ảnh hợp lệ (PNG/JPEG) với kích thước > 0
**Validates: Requirements 2.5**

**Property 6: Desktop click hỗ trợ các button types**
*Với bất kỳ* button type trong ["left", "right", "middle"] và số clicks trong [1, 2, 3], desktop.click phải thực hiện đúng loại click và số lần
**Validates: Requirements 2.6, 2.7**

**Property 7: Web navigation đến đúng URL**
*Với bất kỳ* URL hợp lệ, sau khi gọi web.navigate(url), current URL của browser phải khớp với url đã cho
**Validates: Requirements 3.1**

**Property 8: Web click thực hiện trên đúng element**
*Với bất kỳ* selector hợp lệ trỏ đến element tồn tại, sau khi gọi web.click(selector), click event phải được trigger trên element đó
**Validates: Requirements 3.2**

**Property 9: Web typing nhập đúng text vào element**
*Với bất kỳ* selector và text, sau khi gọi web.type(selector, text), giá trị của element phải chứa text đã nhập
**Validates: Requirements 3.3**

**Property 10: Web select chọn đúng option**
*Với bất kỳ* selector dropdown và value hợp lệ, sau khi gọi web.select(selector, value), option được chọn phải có value tương ứng
**Validates: Requirements 3.4**

**Property 11: Web screenshot tạo file ảnh hợp lệ**
*Với bất kỳ* đường dẫn output, sau khi gọi web.screenshot(path), file phải tồn tại và chứa ảnh hợp lệ của trang web
**Validates: Requirements 3.5**

**Property 12: Web adapter hỗ trợ nhiều browsers**
*Với bất kỳ* browser type trong ["chromium", "firefox", "webkit"], WebAdapter phải khởi tạo thành công và có thể navigate
**Validates: Requirements 3.6**

**Property 13: Web wait tìm thấy element trong timeout**
*Với bất kỳ* selector trỏ đến element sẽ xuất hiện, wait_for_selector phải trả về thành công trước khi hết timeout
**Validates: Requirements 3.7**

**Property 14: Template matching tìm đúng vị trí**
*Với bất kỳ* template image có mặt trên màn hình với confidence >= threshold, find_template phải trả về tọa độ nằm trong bounding box của template
**Validates: Requirements 4.1, 4.2**

**Property 15: Template matching validate threshold range**
*Với bất kỳ* threshold ngoài khoảng [0.0, 1.0], find_template phải raise ValueError
**Validates: Requirements 4.4**

**Property 16: Find-click kết hợp tìm và click**
*Với bất kỳ* template có mặt trên màn hình, sau khi find_click(template), click phải xảy ra tại vị trí template được tìm thấy
**Validates: Requirements 4.5**

**Property 17: Retry logic thực hiện đúng số lần**
*Với bất kỳ* operation có retries=N, khi operation thất bại liên tục, phải thử chính xác N lần trước khi raise error cuối cùng
**Validates: Requirements 4.6, 10.5, 14.1**

**Property 18: Mouse movement tạo đường cong easing**
*Với bất kỳ* hai điểm start và end cách nhau > 50 pixels, path di chuyển chuột phải là đường cong (không phải đường thẳng), tức là tồn tại ít nhất một điểm trung gian không nằm trên đường thẳng nối start-end
**Validates: Requirements 5.1**

**Property 19: Click jitter nằm trong range**
*Với bất kỳ* tọa độ target (x, y) và jitter=J, tọa độ click thực tế phải nằm trong hình vuông [x-J, x+J] × [y-J, y+J]
**Validates: Requirements 5.2**

**Property 20: Typing delays nằm trong range**
*Với bất kỳ* text và delay_min, delay_max, delay giữa mỗi cặp ký tự liên tiếp phải nằm trong khoảng [delay_min, delay_max]
**Validates: Requirements 5.3**

**Property 21: Speed parameter ảnh hưởng thời gian di chuyển**
*Với bất kỳ* hai điểm start và end, thời gian di chuyển với speed=2.0 phải nhỏ hơn thời gian với speed=1.0 cho cùng khoảng cách
**Validates: Requirements 5.4**

**Property 22: Inter-step delays được thêm vào**
*Với bất kỳ* script có N bước, phải có ít nhất N-1 delays giữa các bước (có thể là 0 nếu không config)
**Validates: Requirements 5.7**

**Property 23: CLI parsing route đúng command**
*Với bất kỳ* command hợp lệ (click, move, type, web, run, etc.), CLI parser phải route đến handler tương ứng với đúng parameters
**Validates: Requirements 6.1-6.10**

**Property 24: Script parser hỗ trợ YAML và JSON**
*Với bất kỳ* script file hợp lệ ở định dạng YAML hoặc JSON, parser phải parse thành công thành Script object với đúng steps
**Validates: Requirements 7.2, 7.3**

**Property 25: Script execution theo thứ tự tuần tự**
*Với bất kỳ* script có steps [S1, S2, ..., SN], các steps phải được thực hiện theo đúng thứ tự đó
**Validates: Requirements 7.5**

**Property 26: Script dừng khi step thất bại**
*Với bất kỳ* script có step Si thất bại, các steps S(i+1) đến SN không được thực hiện
**Validates: Requirements 7.6**

**Property 27: Script hỗ trợ tất cả step types**
*Với bất kỳ* step type trong [desktop.click, desktop.move, desktop.type, desktop.hotkey, desktop.find_click, web.navigate, web.click, web.type, web.select, wait], parser phải parse và executor phải thực hiện thành công
**Validates: Requirements 7.7**

**Property 28: Step-level config override global config**
*Với bất kỳ* script có global config và step-level config cho cùng một parameter, giá trị step-level phải được sử dụng cho step đó
**Validates: Requirements 7.8**

**Property 29: Log entry chứa các field bắt buộc**
*Với bất kỳ* action được thực hiện, log entry phải chứa: timestamp, level, action type, params, result, duration_ms
**Validates: Requirements 8.1**

**Property 30: Log output đến đúng destination**
*Với bất kỳ* cấu hình log (console only, file only, hoặc cả hai), log entries phải xuất hiện ở đúng destination(s)
**Validates: Requirements 8.2, 8.3**

**Property 31: Failed action tạo screenshot**
*Với bất kỳ* action thất bại khi screenshot_on_error=true, log entry phải chứa screenshot_path trỏ đến file ảnh hợp lệ
**Validates: Requirements 8.4**

**Property 32: No-log-text redacts sensitive data**
*Với bất kỳ* action có parameter "text" khi --no-log-text được set, log entry phải không chứa giá trị text gốc (phải bị redact thành "***")
**Validates: Requirements 8.5**

**Property 33: Log entry chứa context information**
*Với bất kỳ* log entry, phải có context object chứa: os, screen_resolution, và có thể có active_window
**Validates: Requirements 8.7**

**Property 34: Config loading fallback chain**
*Với bất kỳ* parameter, giá trị cuối cùng phải theo thứ tự ưu tiên: CLI flag > config file > hardcoded default
**Validates: Requirements 9.1, 9.2, 9.4**

**Property 35: CLI flags override config file**
*Với bất kỳ* parameter có giá trị trong cả config file và CLI flag, giá trị CLI flag phải được sử dụng
**Validates: Requirements 9.2**

**Property 36: Exponential backoff trong retry**
*Với bất kỳ* operation có retry với exponential backoff, delay giữa retry thứ i và i+1 phải lớn hơn delay giữa retry i-1 và i
**Validates: Requirements 14.2**

**Property 37: Graceful shutdown cleanup resources**
*Với bất kỳ* execution đang chạy, sau khi nhận SIGINT (Ctrl+C), tất cả resources (browser, files, etc.) phải được cleanup trước khi exit
**Validates: Requirements 10.6**

**Property 38: Input validation trước execution**
*Với bất kỳ* action có invalid parameters (ví dụ: tọa độ âm, threshold > 1.0, empty text), phải raise ValidationError trước khi thực hiện action
**Validates: Requirements 10.7**

**Property 39: Permission errors có hướng dẫn rõ ràng**
*Với bất kỳ* operation thất bại do thiếu quyền, error message phải chứa hướng dẫn cấp quyền cụ thể cho OS hiện tại
**Validates: Requirements 11.3**

**Property 40: No memory leak trong long scripts**
*Với bất kỳ* script có > 100 steps, memory usage sau khi hoàn thành phải không vượt quá 150% memory usage ban đầu
**Validates: Requirements 13.4**

**Property 41: Dry-run không có side effects**
*Với bất kỳ* script khi chạy với --dry-run, không có thao tác thực tế nào được thực hiện (không click, không type, không navigate)
**Validates: Requirements 15.1**

**Property 42: Dry-run validate tất cả parameters**
*Với bất kỳ* script có invalid parameters, dry-run phải phát hiện và báo lỗi validation
**Validates: Requirements 15.3**

**Property 43: Dry-run hiển thị estimated duration**
*Với bất kỳ* script, dry-run output phải chứa estimated total duration dựa trên số steps và delays
**Validates: Requirements 15.4**


## Xử lý lỗi

### Chiến lược xử lý lỗi tổng thể

guicli sử dụng exception hierarchy để phân loại và xử lý lỗi:

```python
class GuiCLIError(Exception):
    """Base exception cho tất cả guicli errors"""
    pass

class ValidationError(GuiCLIError):
    """Lỗi validation input parameters"""
    pass

class PlatformError(GuiCLIError):
    """Lỗi liên quan đến platform không hỗ trợ hoặc thiếu quyền"""
    pass

class DesktopError(GuiCLIError):
    """Lỗi từ desktop adapter"""
    pass

class WebError(GuiCLIError):
    """Lỗi từ web adapter"""
    pass

class TemplateNotFoundError(GuiCLIError):
    """Template không tìm thấy sau retry"""
    def __init__(self, template_path: str, retries: int):
        self.template_path = template_path
        self.retries = retries
        super().__init__(f"Template '{template_path}' not found after {retries} retries")

class ElementNotFoundError(WebError):
    """Web element không tìm thấy"""
    def __init__(self, selector: str, timeout: int):
        self.selector = selector
        self.timeout = timeout
        super().__init__(f"Element '{selector}' not found after {timeout}s timeout")

class ScriptError(GuiCLIError):
    """Lỗi parsing hoặc execution script"""
    pass

class ConfigError(GuiCLIError):
    """Lỗi loading hoặc parsing config"""
    pass
```

### Xử lý lỗi theo module

**Desktop Adapter:**
- Out of bounds coordinates → ValidationError với message rõ ràng
- Permission denied → PlatformError với hướng dẫn cấp quyền
- Screenshot failed → DesktopError với thông tin lỗi từ OS

**Web Adapter:**
- Element not found → ElementNotFoundError với selector và timeout
- Navigation timeout → WebError với URL và timeout
- Browser launch failed → WebError với browser type và error details

**CV Module:**
- Template file not found → ValidationError với path
- Template not matched → TemplateNotFoundError sau retry
- Invalid threshold → ValidationError với range hợp lệ

**Script Parser:**
- Invalid YAML/JSON syntax → ScriptError với line number và error detail
- Unknown step type → ScriptError với step type và available types
- Missing required field → ScriptError với field name

**Config Manager:**
- Invalid config syntax → ConfigError, log warning, fallback to defaults
- Invalid config value → ConfigError, log warning, use default for that field

### Retry và Recovery

**Retry strategy:**
```python
def retry_with_backoff(
    func: Callable,
    retries: int = 3,
    initial_delay: float = 0.5,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> Any:
    """
    Retry function với exponential backoff
    
    Delay sequence: initial_delay, initial_delay * backoff_factor,
                    initial_delay * backoff_factor^2, ...
    """
    for attempt in range(retries):
        try:
            return func()
        except exceptions as e:
            if attempt == retries - 1:
                raise
            delay = initial_delay * (backoff_factor ** attempt)
            time.sleep(delay)
```

**Áp dụng retry cho:**
- Template matching (default 3 retries, 0.5s initial delay)
- Web element finding (default 3 retries, 1s initial delay)
- Web navigation (default 2 retries, 2s initial delay)

### Error logging và screenshots

Khi action thất bại:
1. Capture screenshot (nếu screenshot_on_error=true)
2. Save screenshot với tên: `guicli_error_{timestamp}_{action_type}.png`
3. Log error với full context:
   - Action type và parameters
   - Error message và stack trace
   - Screenshot path
   - System context (OS, screen resolution, etc.)

### Graceful shutdown

Khi nhận SIGINT (Ctrl+C):
1. Set global shutdown flag
2. Finish current action nếu có thể (timeout 5s)
3. Cleanup resources:
   - Close browser instances
   - Close log files
   - Delete temp files
4. Log shutdown event
5. Exit với code 130 (128 + SIGINT)

## Chiến lược Testing

### Dual Testing Approach

guicli sử dụng kết hợp **unit tests** và **property-based tests** để đảm bảo correctness toàn diện:

**Unit Tests:**
- Kiểm tra các ví dụ cụ thể và edge cases
- Kiểm tra error conditions và error messages
- Kiểm tra integration giữa các components
- Framework: pytest
- Coverage target: >80% line coverage

**Property-Based Tests:**
- Kiểm tra các thuộc tính đúng đắn trên nhiều inputs ngẫu nhiên
- Mỗi property test chạy tối thiểu 100 iterations
- Framework: Hypothesis (Python)
- Mỗi test phải tag với comment: `# Feature: guicli, Property N: <property text>`

### Test Organization

```
tests/
├── unit/
│   ├── test_cli_interface.py
│   ├── test_desktop_adapter.py
│   ├── test_web_adapter.py
│   ├── test_cv_module.py
│   ├── test_humanizer.py
│   ├── test_script_parser.py
│   ├── test_logger.py
│   └── test_config_manager.py
├── property/
│   ├── test_properties_desktop.py
│   ├── test_properties_web.py
│   ├── test_properties_cv.py
│   ├── test_properties_humanizer.py
│   ├── test_properties_script.py
│   └── test_properties_config.py
├── integration/
│   ├── test_desktop_workflow.py
│   ├── test_web_workflow.py
│   └── test_script_execution.py
└── fixtures/
    ├── templates/
    ├── scripts/
    └── configs/
```

### Property-Based Testing Configuration

**Hypothesis settings:**
```python
from hypothesis import settings, HealthCheck

# Profile cho CI
settings.register_profile("ci", max_examples=100, deadline=5000)

# Profile cho local development
settings.register_profile("dev", max_examples=50, deadline=10000)

# Profile cho thorough testing
settings.register_profile("thorough", max_examples=500, deadline=None)
```

**Custom strategies:**
```python
from hypothesis import strategies as st

# Strategy cho tọa độ hợp lệ
@st.composite
def valid_coordinates(draw, screen_width=1920, screen_height=1080):
    x = draw(st.integers(min_value=0, max_value=screen_width-1))
    y = draw(st.integers(min_value=0, max_value=screen_height-1))
    return (x, y)

# Strategy cho text input
text_strategy = st.text(
    alphabet=st.characters(blacklist_categories=('Cs', 'Cc')),
    min_size=1,
    max_size=200
)

# Strategy cho jitter
jitter_strategy = st.integers(min_value=0, max_value=20)

# Strategy cho delays
delay_strategy = st.floats(min_value=0.01, max_value=1.0)

# Strategy cho selectors
selector_strategy = st.one_of(
    st.text(min_size=1).map(lambda s: f"#{s}"),  # ID selector
    st.text(min_size=1).map(lambda s: f".{s}"),  # Class selector
    st.text(min_size=1).map(lambda s: f"text={s}")  # Text selector
)
```

### Example Property Test

```python
from hypothesis import given, settings
import pytest

@given(
    coords=valid_coordinates(),
    jitter=jitter_strategy
)
@settings(max_examples=100)
def test_property_click_jitter_in_range(coords, jitter, mock_desktop_adapter):
    """
    Feature: guicli, Property 19: Click jitter nằm trong range
    
    Với bất kỳ tọa độ target (x, y) và jitter=J, tọa độ click thực tế
    phải nằm trong hình vuông [x-J, x+J] × [y-J, y+J]
    """
    x, y = coords
    humanizer = Humanizer(jitter=jitter)
    
    actual_x, actual_y = humanizer.humanize_click(x, y, jitter)
    
    assert x - jitter <= actual_x <= x + jitter, \
        f"X coordinate {actual_x} outside jitter range [{x-jitter}, {x+jitter}]"
    assert y - jitter <= actual_y <= y + jitter, \
        f"Y coordinate {actual_y} outside jitter range [{y-jitter}, {y+jitter}]"
```

### Unit Test Examples

```python
def test_desktop_click_out_of_bounds():
    """Test edge case: click ngoài màn hình"""
    adapter = DesktopAdapter()
    
    with pytest.raises(ValidationError, match="out of bounds"):
        adapter.click(x=-10, y=500)
    
    with pytest.raises(ValidationError, match="out of bounds"):
        adapter.click(x=5000, y=500)

def test_script_parser_invalid_yaml():
    """Test edge case: YAML syntax error"""
    parser = ScriptParser()
    invalid_yaml = "steps:\n  - type: click\n    x: [invalid"
    
    with pytest.raises(ScriptError, match="line 3"):
        parser.parse_string(invalid_yaml)

def test_web_element_not_found_error_message():
    """Test error message chứa selector và timeout"""
    adapter = WebAdapter()
    adapter.navigate("https://example.com")
    
    with pytest.raises(ElementNotFoundError) as exc_info:
        adapter.click("#nonexistent", timeout=5)
    
    assert "#nonexistent" in str(exc_info.value)
    assert "5" in str(exc_info.value)
```

### Integration Tests

Integration tests kiểm tra end-to-end workflows:

```python
def test_desktop_workflow_find_and_click(tmp_path):
    """Test workflow: find template → click → verify"""
    # Setup: tạo UI test với button
    test_ui = create_test_ui_with_button()
    template_path = tmp_path / "button.png"
    save_button_template(template_path)
    
    # Execute
    orchestrator = Orchestrator(Config())
    result = orchestrator.execute_action(
        DesktopFindClickAction(
            template=str(template_path),
            threshold=0.8
        )
    )
    
    # Verify
    assert result.success
    assert test_ui.button_was_clicked()

def test_web_workflow_login(tmp_path):
    """Test workflow: navigate → type username → type password → click login"""
    script = Script(
        version="1.0",
        steps=[
            WebNavigateAction(url="https://example.com/login"),
            WebTypeAction(selector="#username", text="testuser"),
            WebTypeAction(selector="#password", text="testpass"),
            WebClickAction(selector="button[type=submit]")
        ]
    )
    
    orchestrator = Orchestrator(Config())
    results = orchestrator.execute_script(script)
    
    assert all(r.success for r in results)
    assert len(results) == 4
```

### Mocking Strategy

**Desktop operations:**
- Mock PyAutoGUI functions để tránh thao tác thực tế
- Capture calls để verify parameters
- Return fake positions/screenshots

**Web operations:**
- Sử dụng Playwright's test server với HTML fixtures
- Mock network requests khi cần
- Use headless mode để tăng tốc

**CV operations:**
- Tạo synthetic screenshots với known templates
- Pre-compute expected match positions
- Test với nhiều scales và rotations

### CI/CD Testing

**GitHub Actions workflow:**
```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
        python-version: ['3.8', '3.9', '3.10', '3.11']
    
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
          playwright install chromium
      
      - name: Run unit tests
        run: pytest tests/unit -v --cov=guicli
      
      - name: Run property tests
        run: pytest tests/property -v --hypothesis-profile=ci
      
      - name: Run integration tests
        run: pytest tests/integration -v
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

### Test Data Management

**Fixtures:**
- Template images: Lưu trong `tests/fixtures/templates/`
- Script files: Lưu trong `tests/fixtures/scripts/`
- Config files: Lưu trong `tests/fixtures/configs/`

**Synthetic data generation:**
- Sử dụng Hypothesis strategies để generate test data
- Tạo synthetic screenshots với PIL/OpenCV
- Generate random but valid scripts programmatically

## Deployment và Build

### Build Process

**PyInstaller configuration:**
```python
# guicli.spec
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['guicli/cli.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('guicli/templates', 'templates'),
    ],
    hiddenimports=[
        'playwright',
        'cv2',
        'pyautogui',
        'pynput',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='guicli',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

**Makefile targets:**
```makefile
.PHONY: build-win build-mac build-linux

build-win:
	pyinstaller guicli.spec --distpath dist/windows
	playwright install chromium --with-deps
	# Bundle chromium vào dist/windows/

build-mac:
	pyinstaller guicli.spec --distpath dist/macos
	playwright install chromium --with-deps
	# Bundle chromium vào dist/macos/
	# Sign binary nếu có certificate

build-linux:
	pyinstaller guicli.spec --distpath dist/linux
	playwright install chromium --with-deps
	# Bundle chromium vào dist/linux/

build-all: build-win build-mac build-linux

build-no-web:
	pyinstaller guicli-noweb.spec --distpath dist/
	# Build without Playwright dependencies
```

### Distribution

**Package structure:**
```
guicli-v1.0.0-windows/
├── guicli.exe
├── chromium/
│   └── [Playwright chromium bundle]
├── README.md
└── LICENSE

guicli-v1.0.0-macos/
├── guicli
├── chromium/
│   └── [Playwright chromium bundle]
├── README.md
└── LICENSE

guicli-v1.0.0-linux/
├── guicli
├── chromium/
│   └── [Playwright chromium bundle]
├── README.md
└── LICENSE
```

**Release checklist:**
1. Run full test suite trên cả 3 platforms
2. Build binaries cho từng platform
3. Test binaries trên clean VMs
4. Generate checksums (SHA256)
5. Create GitHub release với binaries
6. Update documentation

### Installation

**Binary installation:**
```bash
# Windows
1. Download guicli-v1.0.0-windows.zip
2. Extract to C:\Program Files\guicli\
3. Add to PATH
4. Run: guicli --version

# macOS
1. Download guicli-v1.0.0-macos.tar.gz
2. Extract: tar -xzf guicli-v1.0.0-macos.tar.gz
3. Move to /usr/local/bin/: sudo mv guicli /usr/local/bin/
4. Grant Accessibility permission in System Preferences
5. Run: guicli --version

# Linux
1. Download guicli-v1.0.0-linux.tar.gz
2. Extract: tar -xzf guicli-v1.0.0-linux.tar.gz
3. Move to /usr/local/bin/: sudo mv guicli /usr/local/bin/
4. Run: guicli --version
```

**Python package installation (alternative):**
```bash
pip install guicli
playwright install chromium
```

## Performance Considerations

### Optimization Strategies

**Desktop operations:**
- Cache screen size để tránh query lại
- Batch multiple clicks nếu có thể
- Sử dụng native APIs thay vì PyAutoGUI khi performance critical

**Web operations:**
- Reuse browser context giữa các actions
- Disable images/CSS khi không cần (headless mode)
- Use wait strategies thông minh (visible vs attached)

**CV operations:**
- Convert images sang grayscale trước khi match
- Cache screenshots trong một action sequence
- Sử dụng multi-scale matching chỉ khi cần
- Limit search region khi có thể

**Memory management:**
- Close browser contexts sau mỗi script
- Clear screenshot cache định kỳ
- Limit log file size (rotate khi > 100MB)

### Performance Targets

- Action overhead: <100ms (không tính humanization)
- Template matching: <500ms (1080p screenshot)
- Browser launch: <3s
- Memory usage: <500MB baseline, <1GB với browser
- Script execution: ~50 actions/minute (với humanization)

## Security Considerations

### Input Validation

- Validate tất cả file paths (no path traversal)
- Sanitize selectors trước khi pass vào Playwright
- Validate URLs (whitelist protocols: http, https)
- Limit text input length (max 10000 chars)

### Sensitive Data Handling

- Redact passwords/secrets trong logs khi --no-log-text
- Không log full screenshots mặc định (chỉ khi error)
- Clear clipboard sau hotkey operations nếu chứa sensitive data
- Encrypt log files nếu chứa sensitive actions (future feature)

### Permission Model

- Request minimum permissions cần thiết
- Clear error messages khi thiếu permissions
- Không elevate privileges tự động
- Log permission checks để audit

## Future Enhancements (Out of Scope for v1.0)

1. **OCR Integration**: Tìm text trên màn hình bằng OCR thay vì template
2. **Recording Mode**: Record user actions và generate script
3. **Visual Debugging**: Highlight elements trước khi click
4. **Parallel Execution**: Chạy nhiều scripts song song
5. **Cloud Integration**: Upload logs/screenshots lên cloud storage
6. **AI-powered Selectors**: Tự động tìm selector tốt nhất cho element
7. **Mobile Support**: Hỗ trợ Android/iOS automation
8. **Plugin System**: Cho phép extend với custom actions
9. **GUI Interface**: Desktop app để tạo và chạy scripts
10. **Distributed Execution**: Chạy scripts trên nhiều máy

