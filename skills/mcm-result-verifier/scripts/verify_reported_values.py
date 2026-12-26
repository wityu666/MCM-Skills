#!/usr/bin/env python3
"""Cross-check bilingual numeric phrases and formulas against local tables.

Read-only. Follows project-relative regular files only. Templates are literal
text with {name} placeholders; no expressions, regex or code evaluation.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
PLACEHOLDER = re.compile(r'\{([a-z][a-z0-9_]*)\}')
NAME = re.compile(r'[a-z][a-z0-9_]*')
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')


def _unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError('Duplicate key')
    return d


def _reject(value):
    raise ValueError('Nonfinite number: ' + value)


def _path(root, name):
    if not isinstance(name,str) or not name.strip() or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('Project-relative path required')
    p = (root / name).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError('Input must be a regular project file')
    return p


def _bound(root, item):
    if not isinstance(item,dict) or set(item) != {'path','sha256'}:
        raise ValueError('Each artifact requires path and sha256')
    p = _path(root,item['path'])
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        raise ValueError('Stale input ' + item['path'])
    return p,data


def _norm(text):
    # Adjacent table cells are not a single number. Keep a separator
    # between digits but permit spaces around units and arithmetic.
    return re.sub(r'(?<!\d)\s+|\s+(?!\d)', '', re.sub(r'\s+', ' ', text)).replace('−','-')


def _blocks(p, data):
    if p.suffix.lower() in ('.md','.txt'):
        return data.decode('utf-8-sig').splitlines()
    if p.suffix.lower() == '.docx':
        # Deliberately restrict to the main body. Complex equations, pictures,
        # headers, OCR and rendering still need independent visual checks.
        with ZipFile(io.BytesIO(data)) as z:
            if z.namelist().count('word/document.xml') != 1:
                raise ValueError('Missing or ambiguous document body')
            document = ET.fromstring(z.read('word/document.xml'))
        if any(True for _ in document.iter(WORD+'del')):
            raise ValueError('Resolve tracked deletions before checking')
        return [''.join(node.text or '' for node in paragraph.iter(WORD+'t'))
                for paragraph in document.iter(WORD+'p')]
    if p.suffix.lower()=='.pdf':
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise ValueError('Encrypted PDF')
            return [p.extract_text() or '' for p in reader.pages]
        except PdfReadError as exc:
            raise ValueError('Invalid PDF') from exc
    raise ValueError('Expected text, Markdown, DOCX or text-bearing PDF')


def _decimal(s):
    if not isinstance(s,str) or not NUMBER.fullmatch(s.strip()):
        raise ValueError('A numeric CSV field or numeric string is required')
    x = Decimal(s.strip())
    if len(x.as_tuple().digits)>100 or abs(x.as_tuple().exponent)>100:
        raise ValueError('Scale values before formatting')
    return x


def _data(data):
    reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'),newline=''),strict=True)
    cols = reader.fieldnames
    if not cols or len(cols)!=len(set(cols)) or not all(x.strip() for x in cols):
        raise ValueError('Invalid CSV headers')
    rows = list(reader)
    if not rows or any(None in r or None in r.values() for r in rows):
        raise ValueError('Empty or ragged CSV')
    return rows


def _format(spec,rows):
    if not isinstance(spec,dict) or set(spec)-{
            'table','op','column','where','threshold','places','percent','thousands'}:
        raise ValueError('Unsupported value field')
    op=spec.get('op')
    col=spec.get('column')
    where=spec.get('where',{})
    if (not isinstance(where,dict) or any(k not in rows[0] or not isinstance(v,str)
                                          or not v.strip() for k,v in where.items())):
        raise ValueError('Bad row condition')
    selected=[r for r in rows if all(r[k]==v for k,v in where.items())]
    if not selected:
        raise ValueError('Unknown or empty population')
    if ('threshold' in spec)!=(op=='count_ge'):
        raise ValueError('A threshold is used only by count_ge')
    if op=='rows':
        if 'column' in spec:
            raise ValueError('rows counts all selected records. Remove column')
        value=Decimal(len(selected))
    else:
        if col not in rows[0] or col in where:
            raise ValueError('Choose a separate numeric field')
        vals=[_decimal(r[col]) for r in selected]
        if op=='single' and len(vals)==1:
            value=vals[0]
        elif op=='sum':
            value=sum(vals,Decimal(0))
        elif op=='count_ge':
            boundary=_decimal(spec['threshold'])
            value=Decimal(sum(v>=boundary for v in vals))
        else:
            raise ValueError('Unsupported statistic or ambiguous single row')
    places=spec.get('places',0)
    percent=spec.get('percent',False)
    thousands=spec.get('thousands',False)
    if type(places) is not int or not 0<=places<=18 or type(percent) is not bool or type(thousands) is not bool:
        raise ValueError('Invalid formatting')
    value=(value*(100 if percent else 1)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)
    if value==0:
        value=abs(value)
    return format(value,(',' if thousands else '')+f'.{places}f')+('%' if percent else '')


def audit(root, manifest):
    root=Path(root).resolve(strict=True)
    raw=_path(root,manifest).read_bytes()
    d=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique,parse_constant=_reject)
    if not isinstance(d,dict) or set(d)!={'tables','documents','checks'}:
        raise ValueError('Give tables, documents and checks')
    if any(not isinstance(d[k],dict) or not d[k] for k in ('tables','documents')):
        raise ValueError('Empty artifact mapping')
    if not isinstance(d['checks'],list) or not d['checks']:
        raise ValueError('No numeric checks supplied')
    tables={}
    for key,ref in d['tables'].items():
        p,b=_bound(root,ref)
        if p.suffix.lower()!='.csv':
            raise ValueError('Input table must be CSV')
        tables[key]=_data(b)
    observed={}
    seen=set()
    for key,ref in d['documents'].items():
        p,b=_bound(root,ref)
        if p in seen:
            raise ValueError('Use distinct document paths')
        seen.add(p)
        observed[key]=[_norm(v) for v in _blocks(p,b)]
    ids=set()
    result=[]
    for check in d['checks']:
        if not isinstance(check,dict) or set(check)!={'id','values','phrases'}:
            raise ValueError('Check requires id, values and phrases')
        key=check['id']
        if not isinstance(key,str) or not key.strip() or key in ids:
            raise ValueError('Missing or repeated check id')
        ids.add(key)
        specs,phrases=check['values'],check['phrases']
        if (not isinstance(phrases,dict) or set(phrases)!=set(observed) or
                not isinstance(specs,dict) or not specs or not all(NAME.fullmatch(k) for k in specs)):
            raise ValueError('Supply all document phrases and plain value identifiers')
        with localcontext() as ctx:
            ctx.prec=450
            values={}
            for var,spec in specs.items():
                if not isinstance(spec,dict) or spec.get('table') not in tables:
                    raise ValueError('Unknown input table')
                values[var]=_format(spec,tables[spec['table']])
        for doc,template in phrases.items():
            if not isinstance(template,str) or set(PLACEHOLDER.findall(template))!=set(values):
                raise ValueError('Every phrase must refer to all declared values')
            fragment=PLACEHOLDER.sub(lambda m:values[m[1]],template)
            if '{' in fragment or '}' in fragment:
                raise ValueError('Use plain {name} placeholders only')
            # Do not accept "7" inside "17", "7.1" or "7%".
            phrase=_norm(fragment)
            # A prose comma may directly precede a number after whitespace
            # normalization. A thousands separator may not start a match.
            left=r'(?<![0-9.+%-])(?<![0-9],)(?<![0-9][eE])' if phrase[0].isdigit() else ''
            right=r'(?![0-9%]|[,.][0-9]|[eE][+-]?[0-9])' if phrase[-1].isdigit() else ''
            where=[i for i,s in enumerate(observed[doc],1) if re.search(left+re.escape(phrase)+right,s)]
            result.append(dict(id=key,document=doc,expected=fragment,blocks=where,
                               status='MATCH' if where else 'MISSING'))
    return dict(scope='declared_numeric_phrases_only',
                status='MATCH' if all(r['blocks'] for r in result) else 'MISMATCH',
                manifest_sha256=hashlib.sha256(raw).hexdigest(),results=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--manifest',required=True)
    args=p.parse_args()
    try:
        report=audit(args.root,args.manifest)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return int(report['status']!='MATCH')
    except (ValueError, TypeError, KeyError, OSError, csv.Error, InvalidOperation,
            RecursionError, ET.ParseError, BadZipFile, OverflowError, RuntimeError) as exc:
        print(json.dumps({'error':str(exc)}),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
