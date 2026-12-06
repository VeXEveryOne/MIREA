"""Run the current PR6 notebook in a fresh kernel. See build_pr6_notebook.py."""
import sys
from run_notebook import main
if __name__ == '__main__':
    sys.argv[1:] = ['6']
    main()
