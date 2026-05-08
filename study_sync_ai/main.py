from pathlib import Path

try:
    from gui.app import StudySyncApp
except ImportError:
    from study_sync_ai.gui.app import StudySyncApp


def main():
    root_path = Path(__file__).parent
    app = StudySyncApp(str(root_path))
    app.run()


if __name__ == "__main__":
    main()
