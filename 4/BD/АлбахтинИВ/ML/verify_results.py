"""Verify selected current practices using their independent source checks."""
import importlib,sys
if __name__=='__main__':
    for number in [int(x) for x in sys.argv[1:]] or [5,6,7]:
        if number==5:importlib.import_module('verify_pr5').main()
        elif number in [6,7]:
            sys.argv[1:]=[str(number)]
            importlib.import_module('verify_text_vision').main()
        else:raise ValueError(number)
