import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import UNOApp


def main():
    app = UNOApp()
    app.run()


if __name__ == "__main__":
    main()
