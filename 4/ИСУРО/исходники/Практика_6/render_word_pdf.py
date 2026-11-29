"""Rasterize a PDF printed from the DOCX in Word using the packaged renderer.

The Windows runtime has no bundled LibreOffice. PDF generation is performed
through Word UI; this helper reuses render_docx.py for the PNG verification.
"""
from pathlib import Path
import argparse, importlib.util
p=argparse.ArgumentParser()
p.add_argument('docx',type=Path)
p.add_argument('pdf',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
assert a.docx.is_file() and a.pdf.is_file()
assert a.pdf.stat().st_mtime >= a.docx.stat().st_mtime, 'Export PDF after rebuilding DOCX'
renderer=Path('C:/Users/ilalb/.codex/plugins/cache/openai-primary-runtime/documents/26.1123.11515/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('packaged_render_docx',renderer)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.convert_to_pdf=lambda *args,**kwargs:(str(a.pdf.resolve()),'PDF exported through Word UI')
for image in m.rasterize(str(a.docx),str(a.output),150,False,False): print(image)
