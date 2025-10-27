
import webbrowser

class BrowserLauncher:
    def launch_browser(self, path):
        try:
            webbrowser.open("https://labs.google/fx/tools/flow")
            return True
        except:
            return False
