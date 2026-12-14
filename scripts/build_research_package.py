"""Build a citable software bundle from committed files and measured check outputs.

Run after committing the release. Requires reportlab only for PDF generation.
Usage: python scripts/build_research_package.py VALIDATION_JSON OUTPUT_DIRECTORY
"""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]


def main():
    validation_path, output = map(Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    validation = json.loads(validation_path.read_text('utf-8'))
    if any(c['exit_code'] != 0 for c in validation['checks']):
        raise ValueError('A required release check failed')
    if subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT).strip():
        raise ValueError('Commit all release changes before packaging')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if validation['source_commit'] != commit:
        raise ValueError('Validation belongs to another commit')
    version = json.loads((ROOT/'package.json').read_text('utf-8'))['version']
    pdf = output/f'qrat-methods-v{version}.pdf'
    make_pdf(pdf, commit, version)
    source = subprocess.check_output(['git', 'archive', '--format=zip', '--prefix=source/', commit], cwd=ROOT)
    archive = output/f'qrat-research-v{version}.zip'
    from research_verify import verify
    results = verify()
    manifest = {'schema': 'qrat.research-release/v1', 'version': version, 'source_commit': commit,
                'source_repository': 'https://github.com/quantum-immortal-rat/Quantum-immortal-rat',
                'date': '2026-12-14', 'peer_reviewed': False,
                'scope': 'Experimental research software; no demonstrated biological immortality or quantum advantage',
                'creator': 'Quantum Immortal Rat contributors',
                'licenses': {'project_source_and_report': 'MIT', 'third_party_assets': 'See source/docs/ASSETS.md and source/models/*provenance.json'},
                'independent_reproduction': False, 'files': {}}
    def pack_json(value):
        return (json.dumps(value, indent=2, ensure_ascii=True)+'\n').encode()
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as target:
        def add(name, data):
            parts = Path(name).parts
            if any(p in {'.env', '.git', '.data', '.venv', 'node_modules'} for p in parts):
                raise ValueError('Private path in export: '+name)
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 14, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, data)
            manifest['files'][name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        with zipfile.ZipFile(io.BytesIO(source)) as original:
            for name in sorted(original.namelist()):
                if not name.endswith('/'):
                    add(name, original.read(name))
        add(pdf.name, pdf.read_bytes())
        add('validation.json', pack_json(validation))
        add('measurement-summary.json', pack_json(results))
        add('START-HERE.txt', b'QRAT experimental research software v0.2.2\n\nRead qrat-methods-v0.2.2.pdf and source/docs/RESEARCH-PACKAGE.md.\nFrom source/: python scripts/research_verify.py\nThen follow source/README.md for npm tests and full setup.\nFiles are listed with SHA-256 in manifest.json; the manifest excludes itself.\nNo credentials or live database are supplied. Third-party licenses remain separate.\nNot peer reviewed. No DOI is asserted until Zenodo publishes the record.\n')
        target.writestr('manifest.json', pack_json(manifest))
    (output/'manifest.json').write_bytes(pack_json(manifest))
    (output/'validation.json').write_bytes(pack_json(validation))
    (output/'measurement-summary.json').write_bytes(pack_json(results))
    assets = [archive, pdf, output/'manifest.json', output/'validation.json', output/'measurement-summary.json']
    (output/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in assets), encoding='ascii')
    print(json.dumps({'source_commit': commit, 'archive': str(archive), 'bytes': archive.stat().st_size, 'pdf': str(pdf)}, indent=2))


def make_pdf(path, commit, version):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle('ReportBody', fontName='Helvetica', fontSize=10, leading=14, spaceAfter=9, textColor=colors.HexColor('#25332f'), splitLongWords=True))
    styles.add(ParagraphStyle('ReportCode', fontName='Courier', fontSize=8, leading=11, spaceAfter=8, splitLongWords=True))
    styles['Title'].fontName='Helvetica-Bold';styles['Title'].fontSize=28;styles['Title'].leading=32
    styles['Heading1'].textColor=colors.HexColor('#155443');styles['Heading1'].spaceBefore=14
    styles['Heading2'].textColor=colors.HexColor('#155443')
    story=[]
    text=(ROOT/'docs/RESEARCH-PACKAGE.md').read_text('utf-8')
    blocks=re.split(r'\n\s*\n',text.strip())
    page_sections={'## Data and methods','### Quantum measurement record','## Reproduction','## Validation and unresolved work','## References'}
    for block in blocks:
        if re.match(r'^1\. ', block):
            for reference in re.split(r'\n(?=\d+\. )', block):
                story.append(Paragraph(escape(' '.join(reference.splitlines())), styles['ReportBody']))
            continue
        if block in page_sections:story.append(PageBreak())
        if block.startswith('# '):
            story.append(Paragraph('QRAT<br/>Research Software Package',styles['Title']))
            story.append(Spacer(1,12));continue
        if block.startswith('## '):style=styles['Heading1'];block=block[3:]
        elif block.startswith('### '):style=styles['Heading2'];block=block[4:]
        elif block.startswith('    '):
            for line in block.splitlines():story.append(Paragraph(escape(line.strip()),styles['ReportCode']))
            continue
        else:style=styles['ReportBody']
        story.append(Paragraph(escape(' '.join(block.splitlines())),style))
    story.append(Spacer(1,12));story.append(Paragraph('Archived source commit: '+commit,styles['ReportCode']))
    def footer(canvas, doc):
        canvas.setStrokeColor(colors.HexColor('#b9cbc3'));canvas.line(42,40,A4[0]-42,40)
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#566b61'))
        canvas.drawString(42,27,f'QRAT {version} | Experimental software | Not peer reviewed')
        canvas.drawRightString(A4[0]-42,27,str(doc.page))
    doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=46,leftMargin=46,topMargin=45,bottomMargin=55,
                          title=f'QRAT research software package {version}',author='Quantum Immortal Rat contributors',invariant=1)
    doc.build(story,onFirstPage=footer,onLaterPages=footer)


if __name__ == '__main__':
    main()
