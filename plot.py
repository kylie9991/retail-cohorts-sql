from pathlib import Path
import csv
root=Path(__file__).parent
rows=lambda name:list(csv.DictReader((root/name).open(encoding='utf-8-sig')))
def start(title,subtitle,color,h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{h}" viewBox="0 0 960 {h}"><rect width="100%" height="100%" fill="#f3f6fa" rx="18"/><rect width="100%" height="95" fill="{color}"/><g font-family="Arial, sans-serif"><text x="32" y="41" font-weight="bold" font-size="25" fill="white">{title}</text><text x="32" y="72" font-size="16" fill="white">{subtitle}</text>']
def label(x,y,t,col='#193349',size=16):
    svg.append(f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}">{t}</text>')
def rect(x,y,w,h,color):
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" rx="4"/>')
def save():
    (root/'report.svg').write_text('\n'.join(svg+['</g></svg>']),encoding='utf8')
svg=start('Повторные покупки по месяцу первой покупки','Доля клиентов с покупкой в каждом следующем месяце, %    /    Пустая ячейка — нет наблюдения','#114959',630)
a=rows('retention.csv')
cohorts=sorted(set(r['cohort'] for r in a))
label(32,132,'Когорта');label(127,132,'База')
for i in range(1,12): label(201+67*(i-1),132,f'M{i}')
for r in a:
    k=int(r['k'])
    y=145+cohorts.index(r['cohort'])*35
    if not k:
        label(32,y+21,r['cohort']);label(127,y+21,r['n'])
        continue
    v=float(r['pct'])
    x=188+(k-1)*67
    rect(x,y,63,31,['#daeae9','#ade0d7','#64c7b5','#128776','#065646'][min(4,int(v//10))])
    label(x+12,y+21,f'{v:.1f}','white' if v>=30 else '#103a42')
label(32,601,'Каждый столбец — отдельный месяц. Клиент может вернуться после пропуска.','#34556a')
save()

