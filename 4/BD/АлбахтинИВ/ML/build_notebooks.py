"""Build selected current notebooks without executing or inventing outputs."""
import importlib
import sys
if __name__ == '__main__':
    for number in [int(x) for x in sys.argv[1:]] or [5,6,7]:
        if number not in [5,6,7]:raise ValueError(number)
        importlib.import_module(f'build_pr{number}_notebook').main()
