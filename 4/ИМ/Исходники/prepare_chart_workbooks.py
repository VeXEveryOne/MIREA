"""Add readable source notes to the native chart workbooks of an owned draft."""
from pathlib import Path
from io import BytesIO
from copy import copy
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
from openpyxl import load_workbook
from openpyxl.styles import Alignment

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('draft',type=Path);p.add_argument('source')
a=p.parse_args()
with ZipFile(a.draft) as z:parts={n:z.read(n) for n in z.namelist()}
count=0
for name,data in list(parts.items()):
    if '/embeddings/' not in name or not name.endswith('.xlsx'):continue
    wb=load_workbook(BytesIO(data))
    for ws in wb:
        row=ws.max_row+2;ws.cell(row,1,'Источник: '+a.source)
        ws.cell(row,1).alignment=Alignment(wrap_text=True,vertical='top')
        ws.row_dimensions[row].height=80
        for line in ws:
            for cell in line:
                if cell.value is not None:
                    f=copy(cell.font);f.name='Arial';f.sz=10.5 if cell.row==row else 12;cell.font=f
        ws.column_dimensions['A'].width=48;ws.column_dimensions['B'].width=28
    out=BytesIO();wb.save(out);parts[name]=out.getvalue();count+=1
if count!=1:raise RuntimeError(f'Expected one native chart workbook, found {count}')
with ZipFile(a.draft,'w',ZIP_DEFLATED) as z:
    for name,data in parts.items():z.writestr(name,data)
print('Prepared native chart workbook with source note')
