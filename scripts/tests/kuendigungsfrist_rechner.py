# Prüft den Kündigungsfrist-Rechner mit 11 Fällen (lokaler Server Port 8765). Aufruf: python3 scripts/tests/kuendigungsfrist_rechner.py [fr|it|en]
import sys,re
from playwright.sync_api import sync_playwright
L=sys.argv[1] if len(sys.argv)>1 else ''
B='http://localhost:8765/'+(L+'/' if L else '')+'rechner/kuendigung.html'
C=[
 ('T1',dict(start='2020-01-01',notice='2026-03-10'),'31.05.2026'),
 ('T2',dict(start='2020-01-01',notice='2026-03-10',au1a='2026-04-15',au1b='2026-04-30'),'30.06.2026'),
 ('T3',dict(start='2020-01-01',notice='2026-03-10',au1a='2026-03-01',au1b='2026-03-20'),'21.03.2026'),
 ('T4',dict(start='2020-01-01',notice='2026-09-01',au1a='2026-03-01',au1b='2026-12-31'),'30.11.2026'),
 ('T5',dict(start='2022-06-01',notice='2026-03-15',au1a='2026-01-05',au1b='2026-02-28',au2a='2026-04-01',au2b='2026-06-30',au2r='1'),'31.07.2026'),
 ('T6',dict(start='2024-01-01',notice='2026-02-10',sw2='2026-09-01'),'23.12.2026'),
 ('T7',dict(start='2023-03-01',notice='2026-03-20',md1='2026-05-04',md2='2026-05-22'),'31.08.2026'),
 ('T8',dict(start='2026-01-05',notice='2026-02-09',au1a='2026-01-12',au1b='2026-01-16'),'16.02.2026'),
 ('T9',dict(start='2020-01-01',notice='2026-03-10',who='an',au1a='2026-04-15',au1b='2026-04-30'),'31.05.2026'),
 ('T10',dict(start='2025-01-01',notice='2026-03-10',frist='1',termin='any',au1a='2026-03-20',au1b='2026-03-25'),'16.04.2026'),
 ('T11',dict(start='2020-01-01',notice='2026-03-10',au1a='2026-04-15',au1b='2026-04-30',au2a='2026-05-10',au2b='2026-05-12'),'30.06.2026'),
]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome');pg=b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    for n,v,exp in C:
        pg.goto('about:blank');pg.goto(B);pg.wait_for_timeout(200)
        if any(k.startswith('au2') for k in v): pg.click('#au-plus')
        for k,x in v.items():
            if k in ('who','frist','termin','probe','au2r','au3r'): pg.select_option('#'+k,x)
            else: pg.fill('#'+k,x)
        pg.click('#f button[type=submit]');pg.wait_for_timeout(150)
        t=pg.inner_text('#res')
        ok=exp in t.split('\n')[0] or exp in t
        print(n,'OK' if ok else 'FALSCH',exp,'|',t.replace('\n',' / ')[:420] if (not ok or '-v' in sys.argv) else t.split('\n')[0])
    print('JS',errs);b.close()
