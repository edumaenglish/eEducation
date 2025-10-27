
import subprocess
import time
import pyautogui

def verify_ui():
    # Start the application
    process = subprocess.Popen(["python", "VEO_Ultra_NextGen/main.py"])

    # Give the application time to load
    time.sleep(5)

    # Take a screenshot
    screenshot = pyautogui.screenshot()
    screenshot.save("jules-scratch/verification/verification.png")

    # Close the application
    process.terminate()

if __name__ == "__main__":
    verify_ui()
