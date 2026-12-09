#!/usr/bin/env python3
"""Comprueba events.json: un mismo canal en eventos que coinciden, variantes de nombre y nombres con notas.
Uso: python3 check_agenda.py events.json  (sale con 1 y la lista de problemas si los hay)."""
import json, re, sys, unicodedata
from datetime import datetime, timedelta
COUNTRY = {'es', 'esp', 'spain', 'espana'}
QUALITY = {'hd', 'fhd', 'uhd', 'sd', '4k', '8k', 'hdr', '1080', '1080p', '720', '720p', '2160p', 'hevc', 'h265', 'h264',
           '50fps', '60fps', 'bk', 'backup', 'alt', 'raw'}
# Plataformas que emiten cada evento por separado: pueden repetirse en eventos a la vez.
PLATFORMS = {'dazn', 'prime video', 'disney+', 'hbo max', 'red bull tv', 'youtube', 'twitch'}
# Los canales multi (Multi Champions, multifútbol…) van saltando entre los partidos que se emiten a la vez con sus mejores
# momentos: no son el canal de un partido. Su número cambia según la noche (en la Champions suele ser M+ Liga de Campeones 4
# y en la Europa League M+ Liga de Campeones 3), así que aquí solo se reconocen por el nombre; el número de cada noche lo
# comprueba quien prepara la agenda (es el canal que las guías ponen junto a todos los partidos a la vez).
MINUTES = {'futbol': 115, 'baloncesto': 125, 'ciclismo': 70, 'padel': 120, 'tenis': 150, 'motor': 120}

def key(name):  # la misma clave que usan las apps (docs/GUIA-DEPORTIVA.md, «Coincidencia de canales»)
    s = unicodedata.normalize('NFKD', name)
    s = ''.join(ch for ch in s if not unicodedata.category(ch).startswith('M')).lower()
    s = re.sub(r'[^a-z0-9+]', ' ', s)
    s = re.sub(r'\+(?=[a-z0-9])', '+ ', s)
    words = [w for w in s.split() if w.strip('+')]
    joined, i = [], 0
    while i < len(words):
        w, nxt = words[i], (words[i + 1] if i + 1 < len(words) else None)
        if w == 'la' and nxt == 'liga': joined.append('laliga'); i += 2
        elif w == 'movistar' and nxt in ('plus+', 'plus'): joined.append('movistar'); i += 2
        elif w in ('movistar+', 'm+'): joined.append('movistar'); i += 1
        else: joined.append(w); i += 1
    while joined and joined[0] in COUNTRY: joined.pop(0)
    joined = [w for w in joined if w not in QUALITY]
    split = []
    for w in joined: split.extend(re.sub(r'(?<=[a-z])(?=[0-9])|(?<=[0-9])(?=[a-z])', ' ', w).split())
    return ' '.join(w for w in split if w not in QUALITY)[:128].rstrip()

def problems(agenda):
    out, names, events = [], {}, agenda.get('events', [])
    for e in events:
        for c in e.get('channels', []):
            if re.search(r'[()/]', c) or 'previsto' in c.lower():
                out.append(f'Nombre con notas: «{c}» ({e["date"]} {e["time"]} {e["title"]}). Pon solo el canal y la nota en "note".')
            names.setdefault(key(c), set()).add(c)
            if re.search(r'\bmulti', c, re.I):
                out.append(f'Canal multi: «{c}» ({e["date"]} {e["time"]} {e["title"]}): va cambiando entre partidos. '
                           'Pon el canal propio del partido o «Por confirmar», y menciona el multi solo en "note".')
    out += [f'El mismo canal escrito de varias formas: {sorted(v)}. Usa una sola.' for v in names.values() if len(v) > 1]
    start = lambda e: datetime.strptime(e['date'] + ' ' + e['time'], '%Y-%m-%d %H:%M')
    for i, a in enumerate(events):
        for b in events[i + 1:]:
            first, second = (a, b) if start(a) <= start(b) else (b, a)
            if start(second) >= start(first) + timedelta(minutes=MINUTES.get(first.get('sport'), 120)):
                continue
            for c in set(map(key, a.get('channels', []))) & set(map(key, b.get('channels', []))):
                if c and c != 'por confirmar' and c not in PLATFORMS:
                    out.append(f'Mismo canal «{c}» en dos eventos que coinciden: {first["date"]} {first["time"]} {first["title"]} y '
                               f'{second["date"]} {second["time"]} {second["title"]}. Pon el canal exacto de cada uno o «Por confirmar».')
    return out

if __name__ == '__main__':
    found = problems(json.load(open(sys.argv[1], encoding='utf-8')))
    print('\n'.join(found) if found else 'Bien: ningún canal repetido en eventos que coinciden.')
    sys.exit(1 if found else 0)
