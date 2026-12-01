"""Entry point: python3 -m lightgui"""

import sys

from lightgui.app import main


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
