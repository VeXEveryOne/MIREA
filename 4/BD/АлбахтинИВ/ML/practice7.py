"""Run the current PR7 notebook in a fresh kernel. See build_pr7_notebook.py."""
import sys
from run_notebook import main
if __name__ == '__main__':
    sys.argv[1:] = ['7']
    main()
