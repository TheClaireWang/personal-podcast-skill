"""Render editorial JSON as an offline HTML digest. Python 3.9+."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json, re, sys

def clock(s):
    return f'{s//60:02}:{s%60:02}'

def render(data):
    items = data['episodes']
    budget = data['budget']
    if type(budget) != int or budget < 0:
        raise ValueError('budget must be nonnegative seconds')
    cards, sources, picks = [], [], []
    used = total = 0
    seen = set()
    for item in items:
        if item['id'] in seen:
            raise ValueError('merge duplicate episode IDs first')
        seen.add(item['id'])
        length = item['seconds']
        if length is not None:
            if type(length) != int or length < 0:
                raise ValueError('invalid duration')
            total += length
        title = escape(item['title'])
        state = item['status']
        full = state in ('全文','已转写')
        readable = full or state == '部分正文'
        tag = escape(item['advice']) if full else ('仅评片段' if readable else '证据不足')
        sources.append(title+' · '+escape(state)+' · '+escape(item['coverage']))
        desc = clock(length) if length is not None else '时长未知'
        card = '<section><details'+(' open' if not cards else '')+'><summary>'+title+'<small>'+desc+' · '+escape(state)+' · '+tag+'</small></summary>'
        if readable:
            card += '<b>一句话总结</b><p>'+escape(item['summary'])+'</p><b>这期讲了什么</b><p>'+escape(item['case'])+'</p>'
            last = 0
            for start,end,reason in item.get('clips',[]):
                if not (item.get('timed') is True and type(start)==type(end)==int and last<=start<end and (length is None or end<=length)):
                    raise ValueError('check timestamps or merge overlaps')
                last = end
                if used+end-start > budget:
                    continue
                used += end-start
                stamp = clock(start)+'–'+clock(end)
                picks.append((title+'　'+stamp,escape(reason)))
                card += '<b>精听 '+stamp+'</b><p>'+escape(reason)+'</p>'
            card += '<b>为什么推荐给我</b><p>'+escape(item['why'])+'</p><details><summary>摘录与详细总结</summary><p>'+escape(item['detail'])+'</p></details>'
        else:
            card += '请补充字幕或文字稿。'
        url = item.get('url','')
        if url.startswith(('https://','http://')) and urlsplit(url).hostname:
            card += '<p><a href="'+escape(url)+'">▷ 前往原播客</a></p>'
        cards.append(card+'</details></section>')
    pick,why = picks[0] if picks else ('今天没有可计时的推荐','请查看卡片中的文字定位或补充材料。')
    duration = clock(total) if all(x['seconds'] is not None for x in items) else '未齐'
    stats = ''.join(f'<div><strong>{n}</strong><small>{k}</small></div>' for n,k in [(len(items),'收录节目'),(duration,'原长 · 分:秒'),(escape(data['read']),'预计阅读'),(clock(used),'精听 · 分:秒')])
    out = dict(stats=stats,pick=pick,why=why,cards=''.join(cards),sources='<br>'.join(sources))
    for k in ('date','compare','action'):
        out[k] = escape(data[k])
    template = (Path(__file__).resolve().parents[1]/'assets/report.html').read_text(encoding='utf8')
    return re.sub(r'{{(\w+)}}',lambda m:out[m[1]],template)

if __name__ == '__main__':
    Path(sys.argv[2]).write_text(render(json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))),encoding='utf8')
