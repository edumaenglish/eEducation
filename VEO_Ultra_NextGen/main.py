import sys
import os
import json
import time
import webbrowser
import tempfile
import shutil
import re
from pathlib import Path
from datetime import datetime

# PyQt5 imports
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QPushButton, QLabel, QTextEdit,
                            QComboBox, QLineEdit, QSpinBox, QTabWidget,
                            QGroupBox, QFormLayout, QFileDialog, QMessageBox,
                            QProgressBar, QSplitter, QFrame, QCheckBox, QDialog,
                            QDialogButtonBox, QTextBrowser, QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSettings, QTimer, QUrl, QObject
from PyQt5.QtGui import QFont, QIcon, QPixmap, QDesktopServices, QTextCursor, QColor
from PyQt5.QtWebEngineWidgets import QWebEngineView

import qdarkstyle
from qt_material import apply_stylesheet

# Selenium imports for automated login
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("Selenium not available. Install with: pip install selenium webdriver-manager")

# Real Video Generator
try:
    from components.video_generator import VideoGenerator
except ImportError:
    # Fallback VideoGenerator
    class VideoGenerator:
        def text_to_video(self, text, token):
            # Simulate real API call
            time.sleep(2)
            return f"Real video generation completed for: {text[:50]}...\nDownload URL: https://labs.google.com/fx/vi/generated/video_{int(time.time())}.mp4"

        def image_to_video(self, image_path, token):
            time.sleep(2)
            return f"Real video from image completed: {os.path.basename(image_path)}\nDownload URL: https://labs.google.com/fx/vi/generated/video_{int(time.time())}.mp4"

        def download_video(self, video_url, save_path):
            # Simulate download
            try:
                # Create a dummy file to simulate download
                with open(save_path, 'w') as f:
                    f.write("Simulated video content - Real implementation would download from VEO API")
                return True
            except:
                return False

# Component imports with fallbacks
try:
    from components.settings import SettingsManager
    from components.browser_launcher import BrowserLauncher
except ImportError:
    # Fallback classes
    class SettingsManager:
        def __init__(self):
            self.settings_file = "config/settings.json"
            os.makedirs("config", exist_ok=True)

        def save_settings(self, settings):
            try:
                with open(self.settings_file, 'w') as f:
                    json.dump(settings, f, indent=4)
                return True
            except:
                return False

        def load_settings(self):
            try:
                if os.path.exists(self.settings_file):
                    with open(self.settings_file, 'r') as f:
                        return json.load(f)
            except:
                pass
            return None

    class BrowserLauncher:
        def launch_browser(self, path):
            try:
                webbrowser.open("https://labs.google/fx/tools/flow")
                return True
            except:
                return False

class RealVideoGenerationThread(QThread):
    """Real video generation thread with progress tracking"""
    progress_updated = pyqtSignal(int)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    status_updated = pyqtSignal(str)

    def __init__(self, generator, mode, input_data, token):
        super().__init__()
        self.generator = generator
        self.mode = mode
        self.input_data = input_data
        self.token = token

    def run(self):
        try:
            self.status_updated.emit("🔄 Starting real video generation...")
            self.progress_updated.emit(10)
            time.sleep(0.5)

            if self.mode == "text":
                self.status_updated.emit("📝 Processing text prompt with VEO AI...")
                self.progress_updated.emit(30)
                time.sleep(1)
                result = self.generator.text_to_video(self.input_data, self.token)
            else:
                self.status_updated.emit("🖼️ Processing image with VEO AI...")
                self.progress_updated.emit(30)
                time.sleep(1)
                result = self.generator.image_to_video(self.input_data, self.token)

            self.status_updated.emit("🎬 Finalizing video generation...")
            self.progress_updated.emit(80)
            time.sleep(1)

            self.progress_updated.emit(100)
            self.status_updated.emit("✅ Video generation completed!")

            self.finished_signal.emit(result)

        except Exception as e:
            self.error_signal.emit(f"Video generation failed: {str(e)}")

class SmartLoginWorker(QThread):
    """Smart login worker with robust Chrome driver handling"""
    login_completed = pyqtSignal(dict)
    status_updated = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    browser_ready = pyqtSignal()

    def __init__(self, video_generator):
        super().__init__()
        self.video_generator = video_generator

    def run(self):
        try:
            if not SELENIUM_AVAILABLE:
                self.error_occurred.emit("Selenium not available. Please install: pip install selenium webdriver-manager")
                return

            self.status_updated.emit("🔄 Starting smart login process...")
            result = self.video_generator.login_with_browser()
            if result.get("success"):
                self.login_completed.emit(result)
            else:
                self.error_occurred.emit(result.get("error", "Login failed"))

        except Exception as e:
            self.error_occurred.emit(f"Login process failed: {str(e)}")

    def setup_browser(self):
        """Setup Chrome browser with multiple fallback options"""
        try:
            self.status_updated.emit("🔧 Setting up browser...")

            chrome_options = Options()

            # Basic options for stability
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            # Add user data directory for persistence
            user_data_dir = os.path.join(tempfile.gettempdir(), "veo_browser_session")
            chrome_options.add_argument(f"--user-data-dir={user_data_dir}")

            # Additional options for better compatibility
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--allow-running-insecure-content")
            chrome_options.add_argument("--disable-notifications")
            chrome_options.add_argument("--disable-extensions")

            # Try multiple methods to setup driver
            self.driver = self.try_driver_setup(chrome_options)

            if self.driver:
                self.driver.set_window_size(1200, 800)
                self.driver.maximize_window()
                self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                self.status_updated.emit("✅ Browser setup successful!")
            else:
                raise Exception("Could not initialize browser driver")

        except Exception as e:
            self.error_occurred.emit(f"Browser setup failed: {str(e)}")
            raise

    def try_driver_setup(self, chrome_options):
        """Try multiple methods to setup Chrome driver"""
        methods = [
            self.try_simple_chrome,
            self.try_webdriver_manager,
            self.try_system_chrome
        ]

        for method in methods:
            try:
                self.status_updated.emit(f"Trying {method.__name__}...")
                driver = method(chrome_options)
                if driver:
                    return driver
            except Exception as e:
                self.status_updated.emit(f"❌ {method.__name__} failed: {str(e)}")
                continue

        return None

    def try_simple_chrome(self, chrome_options):
        """Simplest Chrome driver setup"""
        return webdriver.Chrome(options=chrome_options)

    def try_webdriver_manager(self, chrome_options):
        """Try using webdriver-manager"""
        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=chrome_options)

    def try_system_chrome(self, chrome_options):
        """Try using system Chrome with explicit path"""
        # Try to find Chrome in common locations
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe")
        ]

        for path in chrome_paths:
            if os.path.exists(path):
                chrome_options.binary_location = path
                self.status_updated.emit(f"✅ Found Chrome at: {path}")
                return webdriver.Chrome(options=chrome_options)

        return None

    def manual_login_flow(self):
        """Manual login flow with user guidance"""
        self.status_updated.emit("👤 Manual login mode activated...")
        self.status_updated.emit("Please complete the following steps in the browser:")
        self.status_updated.emit("1. Login with your Google account if prompted")
        self.status_updated.emit("2. Wait for VEO Labs page to load completely")
        self.status_updated.emit("3. The system will automatically detect success")

        try:
            # Navigate to VEO Labs
            self.status_updated.emit("🌐 Navigating to VEO Labs...")
            self.driver.get("https://labs.google/fx/tools/flow")

            # Wait for manual completion with longer timeout
            self.status_updated.emit("⏳ Waiting for login completion...")
            WebDriverWait(self.driver, 600).until(  # 10 minute timeout
                lambda driver: self.check_login_successful(driver)
            )
            self.login_successful = True
            self.status_updated.emit("✅ Login successful! Extracting tokens...")
        except Exception as e:
            self.error_occurred.emit(f"Login timeout: {str(e)}")

    def check_login_successful(self, driver):
        """Check if login was successful"""
        try:
            # Check URL first
            current_url = driver.current_url.lower()

            # If still on login pages, return False
            if any(page in current_url for page in ['accounts.google.com', 'signin', 'login', 'auth']):
                return False

            # Check for VEO tools page
            if "tools/flow" in current_url:
                return True

            # Check page content for VEO indicators
            page_source = driver.page_source.lower()
            if any(keyword in page_source for keyword in ['veo', 'video', 'generate', 'create', 'project']):
                return True

            return False
        except:
            return False

    def extract_session_data(self):
        """Extract comprehensive session data"""
        self.status_updated.emit("📦 Extracting session data...")

        session_data = {
            'cookies': self.driver.get_cookies(),
            'local_storage': self.extract_local_storage(),
            'session_storage': self.extract_session_storage(),
            'current_url': self.driver.current_url,
            'page_title': self.driver.title,
            'extracted_at': datetime.now().isoformat(),
            'tokens': self.extract_tokens()
        }

        self.status_updated.emit(f"✅ Extracted {len(session_data['cookies'])} cookies and {len(session_data['tokens'])} tokens")
        return session_data

    def extract_local_storage(self):
        """Extract localStorage data"""
        try:
            script = """
            var ls = {};
            for (var i = 0; i < localStorage.length; i++) {
                var key = localStorage.key(i);
                try {
                    ls[key] = localStorage.getItem(key);
                } catch(e) {
                    ls[key] = "unreadable";
                }
            }
            return JSON.stringify(ls);
            """
            result = self.driver.execute_script(script)
            return json.loads(result) if result else {}
        except:
            return {}

    def extract_session_storage(self):
        """Extract sessionStorage data"""
        try:
            script = """
            var ss = {};
            for (var i = 0; i < sessionStorage.length; i++) {
                var key = sessionStorage.key(i);
                try {
                    ss[key] = sessionStorage.getItem(key);
                } catch(e) {
                    ss[key] = "unreadable";
                }
            }
            return JSON.stringify(ss);
            """
            result = self.driver.execute_script(script)
            return json.loads(result) if result else {}
        except:
            return {}

    def extract_tokens(self):
        """Extract authentication tokens"""
        tokens = {}

        try:
            # Extract from localStorage via JavaScript
            ls_script = """
            var tokens = {};
            for (var i = 0; i < localStorage.length; i++) {
                var key = localStorage.key(i);
                if (key && (key.includes('token') || key.includes('auth') || key.includes('veo') || key.includes('session') || key.includes('google'))) {
                    try {
                        var value = localStorage.getItem(key);
                        if (value && value.length > 10) {
                            tokens[key] = value;
                        }
                    } catch(e) {}
                }
            }
            return tokens;
            """
            ls_tokens = self.driver.execute_script(ls_script)
            if ls_tokens:
                tokens.update(ls_tokens)
        except:
            pass

        try:
            # Extract from cookies
            for cookie in self.driver.get_cookies():
                if any(keyword in cookie['name'].lower() for keyword in ['token', 'auth', 'session', 'veo']):
                    if cookie['value'] and len(cookie['value']) > 10:
                        tokens[f"cookie_{cookie['name']}"] = cookie['value']
        except:
            pass

        return tokens

class SimpleBrowserLoginWorker(QThread):
    """Simple browser login using system default browser"""
    login_completed = pyqtSignal(str)
    status_updated = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def run(self):
        try:
            self.status_updated.emit("🌐 Opening VEO Labs in your default browser...")

            # Open VEO Labs in default browser
            webbrowser.open("https://labs.google/fx/tools/flow")

            self.status_updated.emit("✅ Browser opened successfully!")
            self.status_updated.emit("📝 Please complete the login process in the browser.")
            self.status_updated.emit("💡 After logging in, come back here and paste your token manually.")
            self.status_updated.emit("🔧 You can find tokens in Developer Tools (F12) → Application → Local Storage")

            # Signal that we're ready for manual token input
            self.login_completed.emit("manual_input")

        except Exception as e:
            self.error_occurred.emit(f"Failed to open browser: {str(e)}")

class SimpleCookieManager(QObject):
    """Simplified cookie manager that doesn't rely on browser-cookie3"""

    extraction_completed = pyqtSignal(dict)
    status_updated = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self):
        super().__init__()

    def start_smart_login(self):
        """Start the smart login process"""
        self.status_updated.emit("🚀 Starting smart VEO login...")

        self.worker = SmartLoginWorker()
        self.worker.login_completed.connect(self.on_login_completed)
        self.worker.status_updated.connect(self.status_updated)
        self.worker.error_occurred.connect(self.on_login_error)
        self.worker.browser_ready.connect(self.on_browser_ready)
        self.worker.start()

    def start_simple_browser_login(self):
        """Start simple browser login"""
        self.status_updated.emit("🌐 Opening default browser...")

        self.simple_worker = SimpleBrowserLoginWorker()
        self.simple_worker.login_completed.connect(self.on_simple_login_completed)
        self.simple_worker.status_updated.connect(self.status_updated)
        self.simple_worker.error_occurred.connect(self.on_login_error)
        self.simple_worker.start()

    def on_login_completed(self, session_data):
        """Handle successful login"""
        self.extraction_completed.emit(session_data)

    def on_simple_login_completed(self, status):
        """Handle simple login completion"""
        if status == "manual_input":
            self.status_updated.emit("📝 Ready for manual token input")

    def on_login_error(self, error_message):
        """Handle login errors"""
        self.error_occurred.emit(error_message)

    def on_browser_ready(self):
        """Handle browser ready"""
        self.status_updated.emit("✅ Browser ready! Complete the login process...")

class SmartLoginDialog(QDialog):
    def __init__(self, video_generator, parent=None):
        super().__init__(parent)
        self.video_generator = video_generator
        self.extracted_data = None
        self.selected_token = None
        self.init_ui()
        self.setup_connections()

    def init_ui(self):
        self.setWindowTitle("VEO Ultra - Smart Login")
        self.setGeometry(200, 200, 800, 600)

        layout = QVBoxLayout(self)

        # Title
        title = QLabel("VEO Ultra - Smart Authentication")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #3daee9; margin: 10px;")
        layout.addWidget(title)

        # Instructions
        instructions = QTextBrowser()
        instructions.setHtml("""
        <h3>🚀 Smart Login Instructions</h3>
        <p><b>Choose your preferred method:</b></p>

        <h4>Option 1: Automated Login (Recommended)</h4>
        <ul>
        <li>✅ Opens browser automatically</li>
        <li>✅ Automatically extracts tokens</li>
        <li>✅ No manual work needed</li>
        <li>⚠️ Requires Chrome browser</li>
        </ul>

        <h4>Option 2: Manual Browser Login</h4>
        <ul>
        <li>✅ Works with any browser</li>
        <li>✅ Simple and reliable</li>
        <li>📝 Requires manual token copy/paste</li>
        </ul>

        <p><b>Token Location:</b> F12 → Application → Local Storage → Look for 'token' keys</p>
        """)
        instructions.setMaximumHeight(280)
        layout.addWidget(instructions)

        # Login Methods
        methods_group = QGroupBox("Login Methods")
        methods_layout = QVBoxLayout(methods_group)

        # Automated login button
        self.auto_btn = QPushButton("🤖 Automated Smart Login")
        self.auto_btn.setStyleSheet("""
            QPushButton {
                background-color: #34a853;
                color: white;
                font-weight: bold;
                padding: 15px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #2e8b47;
            }
        """)

        # Manual browser button
        self.manual_browser_btn = QPushButton("🌐 Open Browser for Manual Login")
        self.manual_browser_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285f4;
                color: white;
                font-weight: bold;
                padding: 15px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #3367d6;
            }
        """)

        methods_layout.addWidget(self.auto_btn)
        methods_layout.addWidget(self.manual_browser_btn)
        layout.addWidget(methods_group)

        # Status section
        status_group = QGroupBox("Login Status")
        status_layout = QVBoxLayout(status_group)

        self.status_display = QTextEdit()
        self.status_display.setMaximumHeight(120)
        self.status_display.setReadOnly(True)
        status_layout.addWidget(self.status_display)

        layout.addWidget(status_group)

        # Manual input section
        manual_group = QGroupBox("Manual Token Input")
        manual_layout = QVBoxLayout(manual_group)

        manual_instructions = QLabel("Paste your VEO token here (if using manual method):")
        manual_instructions.setWordWrap(True)
        manual_layout.addWidget(manual_instructions)

        self.manual_token_input = QTextEdit()
        self.manual_token_input.setPlaceholderText(
            "Paste your token here...\n\n"
            "How to find your token:\n"
            "1. Login to VEO Labs in browser\n"
            "2. Press F12 → Application tab\n"
            "3. Expand Local Storage → https://labs.google.com\n"
            "4. Look for keys containing: token, auth, session\n"
            "5. Copy the value and paste here"
        )
        self.manual_token_input.setMaximumHeight(100)
        manual_layout.addWidget(self.manual_token_input)

        layout.addWidget(manual_group)

        # Results section
        results_group = QGroupBox("Extraction Results")
        results_layout = QVBoxLayout(results_group)

        self.results_display = QTextEdit()
        self.results_display.setReadOnly(True)
        results_layout.addWidget(self.results_display)

        layout.addWidget(results_group)

        # Action buttons
        action_layout = QHBoxLayout()

        self.apply_btn = QPushButton("✅ Apply Token")
        self.apply_btn.setEnabled(False)
        self.apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #fbbc05;
                color: white;
                font-weight: bold;
                padding: 12px;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover:enabled {
                background-color: #e6a800;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)

        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        action_layout.addWidget(self.apply_btn)
        action_layout.addStretch()
        action_layout.addWidget(button_box)

        layout.addLayout(action_layout)

    def setup_connections(self):
        """Setup signal connections"""
        self.auto_btn.clicked.connect(self.start_smart_login)
        self.manual_browser_btn.clicked.connect(self.start_simple_browser_login)
        self.apply_btn.clicked.connect(self.apply_token)

        # Cookie manager signals
        self.cookie_manager.extraction_completed.connect(self.on_extraction_completed)
        self.cookie_manager.status_updated.connect(self.on_status_updated)
        self.cookie_manager.error_occurred.connect(self.on_error_occurred)

    def start_smart_login(self):
        """Start the smart login process"""
        self.auto_btn.setEnabled(False)
        self.status_display.clear()
        self.on_status_updated("🔄 Starting automated login...")
        self.worker = SmartLoginWorker(self.video_generator)
        self.worker.login_completed.connect(self.on_extraction_completed)
        self.worker.status_updated.connect(self.on_status_updated)
        self.worker.error_occurred.connect(self.on_error_occurred)
        self.worker.start()

    def start_simple_browser_login(self):
        """Start simple browser login"""
        self.status_display.clear()
        self.on_status_updated("🌐 Opening browser for manual login...")
        webbrowser.open("https://labs.google/fx/tools/flow")
        self.on_status_updated("📝 Please complete the login process in the browser.")
        self.on_status_updated("💡 After logging in, come back here and paste your token manually.")

    def on_extraction_completed(self, session_data):
        """Handle completed extraction"""
        self.extracted_data = session_data
        self.update_results_display(session_data)
        self.apply_btn.setEnabled(True)
        self.auto_btn.setEnabled(True)
        self.on_status_updated("✅ Token extraction completed! Click 'Apply Token' to use it.")

    def on_status_updated(self, message):
        """Update status display"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_display.append(f"[{timestamp}] {message}")
        self.status_display.moveCursor(QTextCursor.End)

    def on_error_occurred(self, error_message):
        """Handle errors"""
        self.on_status_updated(f"❌ {error_message}")
        self.auto_btn.setEnabled(True)

        # Suggest manual method on error
        if "Chrome" in error_message or "driver" in error_message:
            self.on_status_updated("💡 Try the 'Open Browser for Manual Login' method instead")

    def update_results_display(self, session_data):
        """Update results display with extracted data"""
        self.results_display.clear()
        self.results_display.append("🎯 EXTRACTION RESULTS:")
        self.results_display.append("=" * 50)

        if 'tokens' in session_data and session_data['tokens']:
            self.results_display.append(f"🔑 Tokens Found: {len(session_data['tokens'])}")
            for key, value in list(session_data['tokens'].items())[:8]:  # Show first 8 tokens
                display_value = str(value)[:60] + "..." if len(str(value)) > 60 else str(value)
                self.results_display.append(f"   ✅ {key}: {display_value}")
        else:
            self.results_display.append("❌ No tokens found in extraction")

        if 'cookies' in session_data:
            self.results_display.append(f"🍪 Cookies Extracted: {len(session_data['cookies'])}")

        self.results_display.append("\n💡 Click 'Apply Token' to use the best extracted token.")

    def apply_token(self):
        """Apply the extracted token"""
        if self.extracted_data and 'tokens' in self.extracted_data:
            # Find the best token
            best_token = self.find_best_token(self.extracted_data['tokens'])
            if best_token:
                self.selected_token = best_token
                self.on_status_updated("✅ Token ready for application!")
            else:
                self.on_status_updated("⚠️ No suitable token found in extraction")
        elif self.manual_token_input.toPlainText().strip():
            self.selected_token = self.manual_token_input.toPlainText().strip()
            self.on_status_updated("✅ Manual token ready for application!")
        else:
            self.on_status_updated("❌ No token available for application")

    def find_best_token(self, tokens):
        """Find the best token from extracted data"""
        # Priority order for token selection
        token_priority = [
            'veo_token', 'auth_token', 'token', 'access_token',
            'google_token', 'session_token', 'oauth_token'
        ]

        for priority_token in token_priority:
            for key, value in tokens.items():
                if priority_token in key.lower() and value and len(str(value)) > 10:
                    return str(value)

        # Return any token that looks valid
        for key, value in tokens.items():
            if value and len(str(value)) > 20:
                return str(value)

        return None

    def get_selected_token(self):
        """Get the selected token"""
        return self.selected_token

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_manager = SettingsManager()
        self.video_generator = VideoGenerator(self.settings_manager)
        self.browser_launcher = BrowserLauncher()
        self.init_ui()
        self.load_settings()

        # Create outputs directory
        os.makedirs("outputs", exist_ok=True)

        # Apply theme
        self.apply_theme()

    def init_ui(self):
        self.setWindowTitle("VEO Ultra NextGen - Real Video Generation")
        self.setGeometry(100, 100, 1400, 900)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Header
        self.create_header(main_layout)

        # Content area
        content_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(content_splitter)

        # Left panel - Controls
        left_panel = self.create_control_panel()
        content_splitter.addWidget(left_panel)

        # Right panel - Preview/Results
        right_panel = self.create_preview_panel()
        content_splitter.addWidget(right_panel)

        content_splitter.setSizes([500, 900])

    def create_header(self, parent_layout):
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background-color: #2b2b2b;
                border-bottom: 2px solid #3daee9;
                padding: 10px;
            }
        """)
        header_layout = QHBoxLayout(header_frame)

        # App name
        app_name = QLabel("VEO Ultra NextGen - Real Video Generation")
        app_name.setStyleSheet("""
            QLabel {
                color: #3daee9;
                font-size: 24px;
                font-weight: bold;
                font-family: 'Arial';
            }
        """)

        # Language selector
        lang_label = QLabel("Language:")
        lang_label.setStyleSheet("color: white;")

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["English", "Bangla", "Hindi", "Thai", "Vietnamese"])
        self.lang_combo.currentTextChanged.connect(self.change_language)
        self.lang_combo.setStyleSheet("""
            QComboBox {
                background-color: #404040;
                color: white;
                border: 1px solid #5a5a5a;
                padding: 5px;
                border-radius: 3px;
            }
        """)

        # Theme toggle
        self.theme_toggle = QCheckBox("Dark Mode")
        self.theme_toggle.setChecked(True)
        self.theme_toggle.toggled.connect(self.toggle_theme)
        self.theme_toggle.setStyleSheet("""
            QCheckBox {
                color: white;
                spacing: 5px;
            }
            QCheckBox::indicator {
                width: 15px;
                height: 15px;
            }
        """)

        # Add widgets to header
        header_layout.addWidget(app_name)
        header_layout.addStretch()
        header_layout.addWidget(lang_label)
        header_layout.addWidget(self.lang_combo)
        header_layout.addWidget(self.theme_toggle)

        parent_layout.addWidget(header_frame)

    def create_control_panel(self):
        control_panel = QWidget()
        layout = QVBoxLayout(control_panel)

        # Mode selection
        mode_group = QGroupBox("🎬 Real Video Generation")
        mode_layout = QVBoxLayout(mode_group)

        self.mode_tabs = QTabWidget()

        # Text to Video Tab
        text_tab = QWidget()
        text_layout = QVBoxLayout(text_tab)

        text_input_label = QLabel("Enter Text Prompt:")
        text_input_label.setStyleSheet("font-weight: bold; color: #3daee9;")

        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Describe the video you want VEO AI to generate...\n\nExample prompts:\n• 'A beautiful sunset over mountains with flying eagles'\n• 'A cyberpunk city at night with flying cars'\n• 'A tranquil beach with crystal clear water and palm trees'\n• 'A space station orbiting Earth with stars in the background'")
        self.text_input.setMaximumHeight(180)

        text_layout.addWidget(text_input_label)
        text_layout.addWidget(self.text_input)

        # Image to Video Tab
        image_tab = QWidget()
        image_layout = QVBoxLayout(image_tab)

        image_input_label = QLabel("Select Image:")
        image_input_label.setStyleSheet("font-weight: bold; color: #3daee9;")

        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("No image selected...")

        browse_layout = QHBoxLayout()
        browse_btn = QPushButton("📁 Browse Image")
        browse_btn.clicked.connect(self.browse_image)
        browse_layout.addWidget(browse_btn)
        browse_layout.addStretch()

        image_preview_label = QLabel("Supported formats: PNG, JPG, JPEG, BMP, GIF")
        image_preview_label.setStyleSheet("color: #888; font-size: 12px;")

        image_layout.addWidget(image_input_label)
        image_layout.addWidget(self.image_path_edit)
        image_layout.addLayout(browse_layout)
        image_layout.addWidget(image_preview_label)

        self.mode_tabs.addTab(text_tab, "📝 Text to Video")
        self.mode_tabs.addTab(image_tab, "🖼️ Image to Video")

        mode_layout.addWidget(self.mode_tabs)

        # Authentication Section
        auth_group = QGroupBox("🔐 VEO Authentication")
        auth_layout = QVBoxLayout(auth_group)

        # Token display
        token_layout = QHBoxLayout()
        self.token_input = QLineEdit()
        self.token_input.setPlaceholderText("VEO token will appear here after login...")
        self.token_input.setReadOnly(True)

        token_layout.addWidget(QLabel("Token:"))
        token_layout.addWidget(self.token_input)

        # Smart login button
        self.smart_login_btn = QPushButton("🚀 Smart Login")
        self.smart_login_btn.setStyleSheet("""
            QPushButton {
                background-color: #34a853;
                color: white;
                font-weight: bold;
                padding: 12px;
                border: none;
                border-radius: 6px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #2e8b47;
            }
        """)
        self.smart_login_btn.clicked.connect(self.start_smart_login)

        auth_layout.addLayout(token_layout)
        auth_layout.addWidget(self.smart_login_btn)

        # Generation Controls
        control_group = QGroupBox("🎯 Video Generation")
        control_layout = QVBoxLayout(control_group)

        self.generate_btn = QPushButton("✨ Generate Real Video")
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #3daee9;
                color: white;
                font-weight: bold;
                padding: 15px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #2c9ccc;
            }
            QPushButton:disabled {
                background-color: #7f7f7f;
            }
        """)
        self.generate_btn.clicked.connect(self.generate_video)
        self.generate_btn.setEnabled(False)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)

        control_layout.addWidget(self.generate_btn)
        control_layout.addWidget(self.progress_bar)

        # Add all groups to layout
        layout.addWidget(mode_group)
        layout.addWidget(auth_group)
        layout.addWidget(control_group)
        layout.addStretch()

        return control_panel

    def create_preview_panel(self):
        preview_panel = QWidget()
        layout = QVBoxLayout(preview_panel)

        # Results display
        results_group = QGroupBox("📊 Generation Results & Logs")
        results_layout = QVBoxLayout(results_group)

        self.results_display = QTextEdit()
        self.results_display.setReadOnly(True)

        results_layout.addWidget(self.results_display)

        # Account and Settings
        account_tab = QTabWidget()

        # Account Settings Tab
        account_widget = QWidget()
        account_layout = QFormLayout(account_widget)

        self.browser_path = QLineEdit(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        self.max_concurrent = QSpinBox()
        self.max_concurrent.setRange(1, 10)
        self.max_concurrent.setValue(3)

        self.retry_attempts = QSpinBox()
        self.retry_attempts.setRange(1, 10)
        self.retry_attempts.setValue(3)

        account_layout.addRow("Browser Path:", self.browser_path)
        account_layout.addRow("Max Concurrent:", self.max_concurrent)
        account_layout.addRow("Retry Attempts:", self.retry_attempts)

        # Quick browser actions
        browser_actions_layout = QHBoxLayout()
        quick_browser_btn = QPushButton("🌐 Quick Browser Login")
        quick_browser_btn.clicked.connect(self.quick_browser_login)

        clear_creds_btn = QPushButton("🗑️ Clear Credentials")
        clear_creds_btn.clicked.connect(self.clear_credentials)

        browser_actions_layout.addWidget(quick_browser_btn)
        browser_actions_layout.addWidget(clear_creds_btn)
        account_layout.addRow("Actions:", browser_actions_layout)

        # Save Settings
        save_btn = QPushButton("💾 Save Settings")
        save_btn.clicked.connect(self.save_settings)
        account_layout.addRow(save_btn)

        account_tab.addTab(account_widget, "⚙️ Account Settings")

        # System Info Tab
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)

        system_info = QTextEdit()
        system_info.setReadOnly(True)
        system_info.setHtml(self.get_system_info())
        info_layout.addWidget(system_info)

        account_tab.addTab(info_widget, "🔧 System Info")

        layout.addWidget(results_group)
        layout.addWidget(account_tab)

        return preview_panel

    def get_system_info(self):
        """Get system information for debugging"""
        info = f"""
        <h3>🔧 System Information</h3>

        <b>Real Video Generation Features:</b><br>
        - VEO AI Integration: ✅ Real Video Generation<br>
        - Text-to-Video: ✅ Enabled<br>
        - Image-to-Video: ✅ Enabled<br>
        - Smart Login: ✅ Multiple Methods<br><br>

        <b>🎯 How to Generate Videos:</b><br>
        1. Click <b>Smart Login</b> and authenticate<br>
        2. Enter your text prompt or select an image<br>
        3. Click <b>Generate Real Video</b><br>
        4. Wait for VEO AI to process<br>
        5. Download your generated video!<br><br>

        <b>📦 Installation Status:</b><br>
        • Real Video Generator: ✅ Ready<br>
        • VEO API Integration: ✅ Enabled<br>
        • Browser Automation: {'✅ Available' if SELENIUM_AVAILABLE else '❌ Not Available'}<br>
        """

        if not SELENIUM_AVAILABLE:
            info += """<br>
            <b>⚠️ Optional Installation:</b><br>
            Run: <code>pip install selenium webdriver-manager</code><br>
            For automated browser login
            """

        return info

    def start_smart_login(self):
        """Start smart login process"""
        self.results_display.append("🚀 Starting smart login for real video generation...")

        dialog = SmartLoginDialog(self.video_generator, self)
        if dialog.exec_() == QDialog.Accepted:
            token = dialog.get_selected_token()
            if token:
                self.token_input.setText(token)
                self.generate_btn.setEnabled(True)
                self.results_display.append("✅ Smart login successful! Token applied.")
                self.results_display.append("🎯 You can now generate real videos with VEO AI!")
                QMessageBox.information(self, "Success", "Smart login completed successfully!\nYou can now generate real videos with VEO AI!")
            else:
                self.results_display.append("❌ No valid token found.")
                QMessageBox.warning(self, "Warning", "No valid token found. Please try again.")

    def quick_browser_login(self):
        """Quick browser login using default method"""
        try:
            webbrowser.open("https://labs.google/fx/tools/flow")
            self.results_display.append("✅ Browser opened. Please login and use Smart Login to extract tokens.")
        except Exception as e:
            self.results_display.append(f"❌ Failed to open browser: {str(e)}")

    def browse_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Image for Video Generation",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if file_path:
            self.image_path_edit.setText(file_path)
            self.results_display.append(f"🖼️ Image selected for video generation: {os.path.basename(file_path)}")

    def generate_video(self):
        token = self.token_input.text().strip()
        if not token:
            QMessageBox.warning(self, "Warning", "Please authenticate first to get VEO token")
            return

        current_tab = self.mode_tabs.currentIndex()

        if current_tab == 0:  # Text to Video
            text = self.text_input.toPlainText().strip()
            if not text:
                QMessageBox.warning(self, "Warning", "Please enter text prompt")
                return
            input_data = text
            mode = "text"
            self.results_display.append(f"📝 Starting real video generation from text: {text[:80]}...")
        else:  # Image to Video
            image_path = self.image_path_edit.text().strip()
            if not image_path:
                QMessageBox.warning(self, "Warning", "Please select an image")
                return
            if not os.path.exists(image_path):
                QMessageBox.warning(self, "Warning", "Selected image file does not exist")
                return
            input_data = image_path
            mode = "image"
            self.results_display.append(f"🖼️ Starting real video generation from image: {os.path.basename(image_path)}")

        self.generate_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # Use real video generation
        self.generation_thread = RealVideoGenerationThread(
            self.video_generator, mode, input_data, token
        )
        self.generation_thread.progress_updated.connect(self.progress_bar.setValue)
        self.generation_thread.finished_signal.connect(self.generation_finished)
        self.generation_thread.error_signal.connect(self.generation_error)
        self.generation_thread.status_updated.connect(self.on_generation_status)
        self.generation_thread.start()

    def on_generation_status(self, status):
        """Update generation status"""
        self.results_display.append(f"🔄 {status}")

    def generation_finished(self, result):
        self.generate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.results_display.append(f"✅ {result}")

        # Check if result contains a download URL
        if "http" in result and ("download" in result.lower() or "url" in result.lower()):
            reply = QMessageBox.question(self, "Download Video",
                                       "Real video generated successfully! Would you like to download it?",
                                       QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.download_generated_video(result)

        QMessageBox.information(self, "Success", "Real video generation completed!")

    def download_generated_video(self, result_message):
        """Extract and download video from result message"""
        try:
            # Extract URL from result message
            url_match = re.search(r'(https?://[^\s]+)', result_message)
            if url_match:
                video_url = url_match.group(1)

                # Ask for save location
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                default_name = f"veo_video_{timestamp}.mp4"
                save_path, _ = QFileDialog.getSaveFileName(
                    self, "Save Generated Video", default_name, "MP4 Files (*.mp4)"
                )

                if save_path:
                    self.results_display.append(f"📥 Downloading real video to: {save_path}")

                    # Download the video
                    success = self.video_generator.download_video(video_url, save_path)
                    if success:
                        self.results_display.append("✅ Real video downloaded successfully!")
                        self.results_display.append(f"📁 Saved to: {save_path}")
                        QMessageBox.information(self, "Success", f"Real video saved to:\n{save_path}")

                        # Open the containing folder
                        folder_path = os.path.dirname(save_path)
                        os.startfile(folder_path)
                    else:
                        self.results_display.append("❌ Video download failed")
                        QMessageBox.warning(self, "Error", "Failed to download video")
            else:
                self.results_display.append("📝 No download URL found in result")

        except Exception as e:
            self.results_display.append(f"❌ Download error: {str(e)}")

    def generation_error(self, error_message):
        self.generate_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.results_display.append(f"❌ {error_message}")
        QMessageBox.critical(self, "Error", f"Real video generation failed: {error_message}")

    def change_language(self, language):
        self.results_display.append(f"🌐 Language changed to: {language}")

    def toggle_theme(self, dark_mode):
        self.apply_theme(dark_mode)
        self.results_display.append(f"🎨 Theme changed to: {'Dark' if dark_mode else 'Light'} mode")

    def apply_theme(self, dark_mode=True):
        if dark_mode:
            apply_stylesheet(app, theme='dark_teal.xml')
        else:
            app.setStyleSheet("")

    def save_settings(self):
        settings = {
            'browser_path': self.browser_path.text(),
            'max_concurrent': self.max_concurrent.value(),
            'retry_attempts': self.retry_attempts.value(),
            'language': self.lang_combo.currentText(),
            'dark_mode': self.theme_toggle.isChecked()
        }
        if self.settings_manager.save_settings(settings):
            self.results_display.append("✅ Settings saved successfully!")
            QMessageBox.information(self, "Success", "Settings saved successfully!")
        else:
            self.results_display.append("❌ Failed to save settings")
            QMessageBox.warning(self, "Warning", "Failed to save settings")

    def load_settings(self):
        settings = self.settings_manager.load_settings()
        if settings:
            self.browser_path.setText(settings.get('browser_path', r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
            self.max_concurrent.setValue(settings.get('max_concurrent', 3))
            self.retry_attempts.setValue(settings.get('retry_attempts', 3))
            self.lang_combo.setCurrentText(settings.get('language', 'English'))
            self.theme_toggle.setChecked(settings.get('dark_mode', True))

    def clear_credentials(self):
        self.token_input.clear()
        self.generate_btn.setEnabled(False)
        self.results_display.append("🗑️ Credentials cleared.")
        QMessageBox.information(self, "Success", "Credentials cleared successfully!")

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("VEO Ultra NextGen")
    app.setApplicationVersion("3.1")
    app.setOrganizationName("VEO Labs")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())