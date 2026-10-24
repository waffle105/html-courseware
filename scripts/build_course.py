#!/usr/bin/env python3
"""Validate teaching data and build a standalone interactive HTML course."""
import argparse
import base64
import copy
import json
import math
import mimetypes
from pathlib import Path
import re
import sys

SKILL = Path(__file__).resolve().parents[1]
TYPES = {'cover','closing','chapter','agenda','points','checklist','flow','tabs','prompt','script','compare','quiz','chart','image'}
IMAGE_MIMES = {'image/png','image/jpeg','image/gif','image/webp','image/avif'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value, at, optional=False):
    require(isinstance(value, str) and (optional or value.strip()), f'{at} must be a nonempty string')


def sequence(value, at):
    require(isinstance(value, list) and bool(value), f'{at} must be a nonempty array')
    return value


def number(value, at, minimum=0, strict=False):
    require(isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value), f'{at} must be finite')
    require(value > minimum if strict else value >= minimum, f'{at} is out of range')


def normalize(data, base):
    require(isinstance(data,dict), 'Course must be an object')
    data=copy.deepcopy(data)
    text(data.get('title'),'title')
    data.setdefault('instructor','一宏老师')
    text(data['instructor'],'instructor')
    for key in ['subtitle','description']:
        if key in data: text(data[key],key,True)
    slides=sequence(data.get('slides'),'slides')
    require(len(slides)>=2, 'Course needs a cover and a closing')
    require(isinstance(slides[0],dict) and slides[0].get('type')=='cover', 'First slide must be cover')
    require(isinstance(slides[-1],dict) and slides[-1].get('type')=='closing', 'Last slide must be closing')
    require(isinstance(data.get('theme',{}),dict),'theme must be an object')
    for k,v in data.get('theme',{}).items():
        require(k in {'ink','paper','accent','muted','line','teal'} and isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',v), f'Invalid theme color: {k}')
    media=data.get('media',{})
    require(isinstance(media,dict), 'media must be an object')

    def image(value):
        text(value,'image')
        if value.startswith('@'):
            require(value[1:] in media, f'Missing media key: {value}')
            value=media[value[1:]]
            text(value,'media reference')
        if value.startswith('data:'):
            m=re.fullmatch(r'data:([^;,]+);base64,([A-Za-z0-9+/=\s]+)',value)
            require(m is not None and m.group(1) in IMAGE_MIMES, 'Image must be a supported base64 raster image')
            try: base64.b64decode(m.group(2),validate=True)
            except Exception as exc: raise ValueError('Invalid image base64') from exc
            return value
        require(not re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*://',value), 'Use local image files, not remote image URLs')
        p=(base/Path(value)).resolve()
        require(p.is_file(), f'Missing image: {p}')
        mime=mimetypes.guess_type(str(p))[0]
        require(mime in IMAGE_MIMES, f'Unsupported image type: {p.suffix}')
        return f'data:{mime};base64,'+base64.b64encode(p.read_bytes()).decode('ascii')

    for i,s in enumerate(slides,1):
        at=f'slide {i}'
        require(isinstance(s,dict),f'{at} must be an object')
        t=s.get('type')
        require(t in TYPES,f'{at}: unsupported type {t!r}')
        text(s.get('title'),at+'.title')
        for k in ['subtitle','notes','eyebrow','caption','text','imageCaption','explanation','question','metricLabel','definition']:
            if k in s: text(s[k],at+'.'+k,True)
        if 'image' in s: s['image']=image(s['image'])
        if t=='image': require('image' in s,at+' needs an image')
        if t in {'points','checklist'} or (t=='agenda' and 'items' in s):
            for item in sequence(s.get('items'),at+'.items'):
                if isinstance(item,str):
                    require(t!='agenda',at+' agenda items need label/page')
                    text(item,at+'.item')
                else:
                    require(isinstance(item,dict),at+' item must be text or object')
                    text(item.get('label'),at+'.item.label')
                    for k in ['detail','description']:
                        if k in item: text(item[k],at+'.item.'+k,True)
                    if t=='agenda':
                        require(type(item.get('page')) is int and 1<=item['page']<=len(slides),at+' agenda page is invalid')
        if t=='flow':
            for step in sequence(s.get('steps'),at+'.steps'):
                require(isinstance(step,dict),at+' step must be an object')
                text(step.get('label'),at+'.step.label');text(step.get('detail'),at+'.step.detail')
        if t in {'tabs','prompt'}:
            for part in sequence(s.get('sections'),at+'.sections'):
                require(isinstance(part,dict),at+' section must be an object')
                text(part.get('label'),at+'.section.label');text(part.get('text'),at+'.section.text')
                if 'url' in part:
                    text(part['url'],at+'.section.url')
                    require(re.match(r'^https://[^\s]+$',part['url']) is not None,at+' link must use HTTPS')
        if t=='script':
            if 'paragraphs' in s:
                for p in sequence(s['paragraphs'],at+'.paragraphs'): text(p,at+'.paragraph')
            else: text(s.get('text'),at+'.text')
        if t=='compare':
            text(s.get('before'),at+'.before');text(s.get('after'),at+'.after')
        if t=='quiz':
            for option in sequence(s.get('options'),at+'.options'): text(option,at+'.option')
            require(len(s['options'])>=2,at+' needs at least two options')
            require(type(s.get('answer')) is int and 0<=s['answer']<len(s['options']),at+' answer is out of range')
            text(s.get('explanation'),at+'.explanation')
        if t=='chart':
            rows=sequence(s.get('rows'),at+'.rows');require(len(rows)<=6,at+' supports up to six chart rows')
            text(s.get('definition'),at+'.definition')
            require(type(s.get('simulated',True)) is bool,at+' simulated must be boolean')
            for row in rows:
                require(isinstance(row,dict),at+' row must be an object')
                text(row.get('label'),at+'.row.label')
                number(row.get('numerator'),at+'.numerator')
                number(row.get('denominator'),at+'.denominator',strict=True)
    data.pop('media',None)
    return data


def build(data, template):
    raw=(template/'index.html').read_text(encoding='utf-8')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    values={'/*__CSS__*/':(template/'style.css').read_text(encoding='utf-8'),'/*__JS__*/':(template/'app.js').read_text(encoding='utf-8'),'/*__DATA__*/':payload}
    for marker in values: require(raw.count(marker)==1,f'Template needs one {marker} marker')
    # One substitution pass: user content containing marker text is never reinterpreted.
    return re.sub(r'/\*__(?:CSS|JS|DATA)__\*/',lambda m:values[m.group()],raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('course',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--template-dir',type=Path,default=SKILL/'assets/template')
    args=parser.parse_args()
    try:
        data=normalize(json.loads(args.course.read_text(encoding='utf-8-sig')),args.course.resolve().parent)
        html=build(data,args.template_dir)
        if not args.check:
            require(args.out is not None,'Supply --out or --check')
            args.out.mkdir(parents=True,exist_ok=True)
            (args.out/'index.html').write_text(html,encoding='utf-8')
            (args.out/'course.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            (args.out/'使用说明.txt').write_text(f'{data["title"]}\n分享者：{data["instructor"]}\n\n用Chrome/Edge打开index.html，可离线演示。\n←/→、空格：翻页；O：目录；N：讲师提示；F：全屏；Home/End：首尾。\n全屏不受支持时请使用浏览器F11。\n正文、图片和脚本已内嵌；工具外链需要联网。\n数据保留在course.json，可继续修改再生成。\n',encoding='utf-8')
        print(json.dumps({'ok':True,'slides':len(data['slides']),'instructor':data['instructor'],'html_bytes':len(html.encode('utf-8')),'output':str(args.out.resolve()) if args.out and not args.check else None},ensure_ascii=True))
        return 0
    except (ValueError,OSError) as exc:
        print('Course build failed: '+str(exc),file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
