"""Export the completed text notebook with its title and verified contents."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
BD=ROOT.parents[1]
sys.path.insert(0,str(BD/'scripts'))
from export_notebook_pdf import main
if __name__=='__main__':
    sys.argv[1:1]=['--notebook',str(ROOT/'Practice_6.ipynb'),
        '--execution',str(ROOT/'results/pr6/execution.json'),
        '--cover',str(BD/'ТИАБД_ПР6_АлбахтинИВ.pdf'),
        '--output',str(ROOT/'Practice_6.pdf'),
        '--work',str(BD.parents[1]/'.cache/tiabd-pr6-export'),
        '--continuous-subsections','--wrap-wide-tables']
    main()
