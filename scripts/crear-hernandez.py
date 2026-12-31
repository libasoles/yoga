#!/usr/bin/env python3
"""Crea la edición de lectura de «Claves del Yoga. Teoría y práctica» de Danilo Hernández (Swami Digambarananda Saraswati)
(La Liebre de Marzo; 1.ª ed. 1997, 14.ª reimpresión 2013).

Fuente: libros originales/hernandez-claves-del-yoga.pdf (378 páginas escaneadas a 408 ppp; no se versiona). El folio impreso es
siempre la página del PDF menos 2. Se rehace el OCR con Tesseract (español, modelo «best») DENTRO DE DOCKER, con las figuras y
los cuadros tapados, y se coteja palabra por palabra con la capa de texto de Acrobat que trae el PDF:

    python3 scripts/crear-hernandez.py --ocr            # imágenes, OCR y grosor de letra → .revision/hernandez/ (unos 15 min)
    python3 scripts/crear-hernandez.py --resumen        # partes, párrafos, palabras y figuras
    python3 scripts/crear-hernandez.py --volcar 19      # bloques de una página del PDF
    python3 scripts/crear-hernandez.py --diferencias    # palabras en que Tesseract y Acrobat no coinciden, y cuál se eligió
    python3 scripts/crear-hernandez.py --raras          # palabras que no están en el diccionario (hunspell, en Docker)
    python3 scripts/crear-hernandez.py                  # escribe textos/hernandez-claves-del-yoga/*.html, las figuras y el catálogo

Después, los audios:
    uv run --no-project --with edge-tts scripts/generar-audios.py hernandez-claves-del-yoga

Las figuras y los cuadros (coordenadas, textos alternativos y tablas transcritas) están en scripts/hernandez_figuras.py.
Las erratas comprobadas contra el escaneo, en CORRECCIONES. Las erratas del libro impreso se conservan.
"""
from __future__ import annotations

import collections
import csv
import difflib
import html
import json
import re
import statistics
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hernandez_figuras import BORRAR, CUADROS, FIGURAS  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PDF = RAIZ / 'libros originales' / 'hernandez-claves-del-yoga.pdf'
LIBRO = 'hernandez-claves-del-yoga'
SALIDA = RAIZ / 'textos' / LIBRO
PLANTILLA = Path(__file__).resolve().parent / 'plantilla'
CACHE = RAIZ / '.revision' / 'hernandez'
TITULO_LIBRO = 'Claves del Yoga'
AUTORIA = 'Danilo Hernández'
EDICION = 'Teoría y práctica · La Liebre de Marzo, 1997 (14.ª reimpresión, 2013)'
SECCION = 'yoga'
DIFERENCIA = 2                      # página del PDF − folio impreso

HATHA = 'VI. La práctica del Hatha Yoga'
RAJA = 'VII. La práctica del Raja Yoga'
# (archivo, título, folio inicial, folio final, grupo del índice)
PARTES = [
    ('preliminares', 'Dedicatoria y preámbulo', 3, 9, None),
    ('prologo', 'Prólogo', 11, 11, None),
    ('prefacio', 'Prefacio', 13, 13, None),
    ('introduccion', 'Introducción', 15, 16, None),
    ('capitulo-1', 'I. Yoga', 19, 44, 'Primera parte: La teoría'),
    ('capitulo-2', 'II. Tantra', 45, 63, 'Primera parte: La teoría'),
    ('capitulo-3', 'III. El universo y el hombre', 65, 101, 'Primera parte: La teoría'),
    ('capitulo-4', 'IV. Claves del Hatha Yoga', 103, 117, 'Primera parte: La teoría'),
    ('capitulo-5', 'V. Claves del Raja Yoga', 119, 143, 'Primera parte: La teoría'),
    ('capitulo-6-respiracion', f'{HATHA}: Neti y la respiración', 147, 159, 'Segunda parte: La práctica'),
    ('capitulo-6-asanas', f'{HATHA}: las asanas', 160, 172, 'Segunda parte: La práctica'),
    ('capitulo-6-salutaciones', f'{HATHA}: salutaciones al Sol y a la Luna', 173, 187, 'Segunda parte: La práctica'),
    ('capitulo-6-invertidas', f'{HATHA}: posturas invertidas', 188, 209, 'Segunda parte: La práctica'),
    ('capitulo-6-flexion-extension', f'{HATHA}: flexión y extensión', 210, 227, 'Segunda parte: La práctica'),
    ('capitulo-6-torsion-equilibrio', f'{HATHA}: torsión, inclinación y equilibrio', 228, 237, 'Segunda parte: La práctica'),
    ('capitulo-6-meditacion-relajacion', f'{HATHA}: posturas de meditación y relajación', 238, 251, 'Segunda parte: La práctica'),
    ('capitulo-6-bandhas', f'{HATHA}: bandhas', 252, 259, 'Segunda parte: La práctica'),
    ('capitulo-6-pranayama', f'{HATHA}: pranayama', 260, 277, 'Segunda parte: La práctica'),
    ('capitulo-6-mudras', f'{HATHA}: mudras', 278, 281, 'Segunda parte: La práctica'),
    ('capitulo-7-yoga-nidra', f'{RAJA}: Yoga Nidra', 283, 294, 'Segunda parte: La práctica'),
    ('capitulo-7-practica-yoga-nidra', f'{RAJA}: la práctica de Yoga Nidra', 295, 307, 'Segunda parte: La práctica'),
    ('capitulo-7-antar-mouna', f'{RAJA}: Antar Mouna', 308, 324, 'Segunda parte: La práctica'),
    ('capitulo-7-trataka', f'{RAJA}: Trataka', 325, 334, 'Segunda parte: La práctica'),
    ('capitulo-7-nada-ajapa', f'{RAJA}: Nada Yoga y Ajapa Japa', 335, 347, 'Segunda parte: La práctica'),
    ('apendice', 'Apéndice: consideraciones finales', 349, 361, 'Apéndices'),
    ('glosario', 'Glosario', 363, 371, 'Apéndices'),
    ('bibliografia', 'Bibliografía', 373, 376, 'Apéndices'),
]

# ───────────────────────────── OCR (Docker) ─────────────────────────────

DOCKERFILE = """FROM debian:stable-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-spa python3-opencv python3-numpy hunspell hunspell-es && rm -rf /var/lib/apt/lists/*
ADD https://github.com/tesseract-ocr/tessdata_best/raw/main/spa.traineddata /best/spa.traineddata
RUN chmod 644 /best/spa.traineddata && cp -r /usr/share/tesseract-ocr/5/tessdata/configs /best/
"""

# Tapa figuras y cuadros, limpia las sombras del borde y las motas (menos de 7 píxeles).
ENMASCARAR = '''
import cv2, glob, json, numpy as np, os
R = {}
for p, b in json.load(open('regiones.json')): R.setdefault(p, []).append(b)
os.makedirs('masc', exist_ok=True)
for f in sorted(glob.glob('img/p-*.png')):
    n = int(f[-7:-4]); im = cv2.imread(f, 0)
    for x0, y0, x1, y1 in R.get(n, []): im[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = 255
    im[:, :60] = 255; im[:, -30:] = 255
    _, l, s, _ = cv2.connectedComponentsWithStats((im < 150).astype('uint8'), connectivity=8)
    im[np.isin(l, [i for i, c in enumerate(s) if i and c[4] < 7])] = 255
    cv2.imwrite(f'masc/p-{n:03d}.png', im)
'''

# Grosor medio del trazo de cada palabra (para distinguir la negrita de los títulos).
GROSOR = '''
import csv, cv2, glob, json, numpy as np
res = {}
for f in sorted(glob.glob('best/p-*.tsv')):
    n = int(f[-7:-4]); b = (cv2.imread(f'masc/p-{n:03d}.png', 0) < 140).astype('uint8'); d = res[n] = {}
    for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\\t', quoting=csv.QUOTE_NONE):
        if r['level'] != '5' or not r['text'].strip(): continue
        x, y, w, h = (int(r[c]) for c in ('left', 'top', 'width', 'height'))
        if not (3 < w < 900 and 3 < h < 200): continue
        c = np.pad(b[y:y + h, x:x + w], 1)
        cont, _ = cv2.findContours(c, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        d[f'{x},{y}'] = round(2 * int(c.sum()) / max(sum(cv2.arcLength(k, True) for k in cont), 1), 2)
json.dump(res, open('trazos.json', 'w'))
'''


def en_docker(orden: str, entrada: str | None = None) -> str:
    return subprocess.run(['docker', 'run', '--rm', '-i', '-e', 'OMP_THREAD_LIMIT=1', '-v', f'{CACHE}:/w', '-w', '/w', 'yoga-ocr',
                           'sh', '-c', orden], input=entrada, capture_output=True, text=True, check=True).stdout


def hacer_ocr():
    for c in ('img', 'best'):
        (CACHE / c).mkdir(parents=True, exist_ok=True)
    subprocess.run(['docker', 'build', '-q', '-t', 'yoga-ocr', '-'], input=DOCKERFILE.encode(), check=True)
    subprocess.run(['pdftoppm', '-r', '300', '-gray', '-png', str(PDF), str(CACHE / 'img' / 'p')], check=True)
    capa = subprocess.run(['pdftohtml', '-xml', '-i', '-hidden', '-stdout', str(PDF)], capture_output=True, check=True).stdout
    (CACHE / 'capa.xml').write_bytes(capa)
    (CACHE / 'regiones.json').write_text(json.dumps([f[:2] for f in FIGURAS] + [c[:2] for c in CUADROS]))
    en_docker('python3 -', ENMASCARAR)
    en_docker('ls masc/*.png | xargs -P 8 -I{} sh -c "b=\\$(basename {} .png); tesseract {} best/\\$b --tessdata-dir /best '
              '-l spa --dpi 300 --psm 4 tsv >/dev/null 2>&1"')
    en_docker('python3 -', GROSOR)


# ───────────────────────────── lectura del OCR ─────────────────────────────

LETRA = 'A-Za-zÁÉÍÓÚÑÜáéíóúñüàèìòùâêîôûçº'
SUELTAS = {}


def regiones(n: int) -> list[dict]:
    """Figuras y cuadros de una página, con su caja y su HTML."""
    res, k = [], 0
    for p, caja, clase, alt, pie in FIGURAS:
        if p == n:
            archivo = f'p{n - DIFERENCIA:03d}-{k + 1}.webp'
            ancho = max(16, min(100, round((caja[2] - caja[0] + 24) / 1500 * 100)))
            h = (f'<figure class="{clase}"><img src="imagenes/{archivo}" alt="{html.escape(alt)}" width="{caja[2] - caja[0] + 24}" '
                 f'height="{caja[3] - caja[1] + 24}" style="width:{ancho}%" loading="lazy">'
                 + (f'<figcaption>{esc(pie)}</figcaption>' if pie else '') + '</figure>')
            res.append({'caja': caja, 'html': h, 'archivo': archivo, 'indice': k, 'tipo': 'figura'})
            k += 1
    for p, caja, h in CUADROS:
        if p == n:
            res.append({'caja': caja, 'html': h, 'tipo': 'cuadro'})
    return sorted(res, key=lambda r: r['caja'][1])


def renglones(n: int) -> list[dict]:
    ruta = CACHE / 'best' / f'p-{n:03d}.tsv'
    if not ruta.exists():
        return []
    if not SUELTAS:
        SUELTAS.update(json.loads((CACHE / 'trazos.json').read_text()))
    grosor = SUELTAS.get(str(n), {})
    lineas: dict = collections.OrderedDict()
    for f in csv.DictReader(ruta.open(encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
        if f['level'] != '5' or not f['text'].strip():
            continue
        x, y, w, h = (int(f[c]) for c in ('left', 'top', 'width', 'height'))
        if h > 130 and len(f['text']) < 4 or (y < 40):
            continue
        lineas.setdefault((f['block_num'], f['par_num'], f['line_num']), []).append(
            {'x': x, 'y': y, 'w': w, 'h': h, 't': f['text'], 'c': float(f['conf']), 'g': grosor.get(f'{x},{y}', 0)})
    res: list[dict] = []
    for ws in sorted(lineas.values(), key=lambda ws: statistics.median(w['y'] + w['h'] / 2 for w in ws)):
        medio = statistics.median(w['y'] + w['h'] / 2 for w in ws)
        if res and abs(medio - res[-1]['medio']) < 14:           # un mismo renglón partido en dos bloques
            res[-1]['w'] += ws
        else:
            res.append({'w': ws, 'medio': medio})
    for L in res:
        L['w'].sort(key=lambda w: w['x'])
        while len(L['w']) > 1 and re.fullmatch(r"[.,'`´‘’\-_~|:;“”\"\\/]+", L['w'][0]['t']):   # motas al margen
            L['w'].pop(0)
        while len(L['w']) > 1 and L['w'][-1]['x'] > 1640 and L['w'][-1]['c'] < 60 and len(L['w'][-1]['t']) < 3 \
                and re.fullmatch(r"[^\w]+", L['w'][-1]['t']):
            L['w'].pop()
        medir(L)
    return [L for L in res if L['t'].strip(" .,'`´‘’-_~|:;“”\"\\/*°")]


def medir(L: dict):
    ws = L['w']
    L['x0'], L['x1'] = ws[0]['x'], max(w['x'] + w['w'] for w in ws)
    L['y0'], L['y1'] = min(w['y'] for w in ws), max(w['y'] + w['h'] for w in ws)
    L['t'] = ' '.join(w['t'] for w in ws)
    gs = [w['g'] for w in ws if w['g'] and len(w['t']) > 2] or [w['g'] for w in ws if w['g']]
    L['g'] = statistics.median(gs) if gs else 0
    altos = [w['h'] for w in ws if len(w['t']) > 2] or [w['h'] for w in ws]
    L['h'] = statistics.median(altos)
    if len(ws) == 1:
        L['medio'] = ws[0]['y'] + ws[0]['h'] / 2


# ─────────────────── cotejo con la capa de texto de Acrobat ───────────────────

PELADO = re.compile(rf'^[^{LETRA}0-9]+|[^{LETRA}0-9]+$')
DIFERENCIAS: list[tuple] = []


# (página del PDF, lectura de Tesseract) comprobadas en la imagen: vale la de Acrobat / vale la de Tesseract.
DE_ACROBAT = {(116, 'a'), (18, 'coro'), (25, 'Ta'), (26, 'sí'), (44, 'lave'), (92, 'aya'), (115, 'ya'), (119, 'aya'),
              (136, 'Noto'), (139, 'lama'), (149, 'medió'), (150, 'ala'), (151, 'Jota'), 
              (163, 'Jugares'), (184, 'asta'), (199, 'Ja'), (18, '7'), (317, 'menta')}
DE_TESSERACT = {(24, 'torno'), (124, 'torne'), (155, 'tornado'), (160, 'tornará'), (168, 'torno'),
                (34, 'Vichara'), (205, 'fluída'), (267, 'fluída'), (285, 'estadío'), (307, 'constituído'), (375, 'Blay'), (273, 'RET'),
                (166, 'fluído')}


def pelar(w: str) -> str:
    return PELADO.sub('', w)


def norm(w: str) -> str:
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))


def sin_tilde(w: str) -> str:
    return w.translate(str.maketrans('áéíóúÁÉÍÓÚ', 'aeiouAEIOU'))


def capa() -> dict[int, list[str]]:
    if not hasattr(capa, 'datos'):
        capa.datos = {}
        txt = (CACHE / 'capa.xml').read_text(encoding='utf-8', errors='replace')
        for m in re.finditer(r'<page number="(\d+)".*?</page>', txt, re.S):
            capa.datos[int(m.group(1))] = [w for t in re.findall(r'<text[^>]*>(.*?)</text>', m.group(0), re.S)
                                           for w in html.unescape(re.sub(r'<[^>]+>', '', t)).split()]
    return capa.datos


def desconocidas() -> set[str]:
    """Palabras (en minúscula o como están) que el diccionario español no reconoce. Se calcula una vez, en Docker."""
    if not hasattr(desconocidas, 'datos'):
        ruta = CACHE / 'desconocidas.txt'
        if not ruta.exists():
            todas = {pelar(w) for ws in capa().values() for w in ws}
            todas |= {pelar(w['t']) for n in range(1, 379) for L in renglones(n) for w in L['w']}
            lista = sorted(w for w in todas if re.fullmatch(rf'[{LETRA}]+', w))
            ruta.write_text(en_docker('hunspell -d es_ES -i utf-8 -l', '\n'.join(lista)), encoding='utf-8')
        desconocidas.datos = set(ruta.read_text(encoding='utf-8').split())
    return desconocidas.datos


def frecuencias() -> collections.Counter:
    if not hasattr(frecuencias, 'datos'):
        frecuencias.datos = collections.Counter(pelar(w['t']).lower() for n in range(1, 379) for L in renglones(n) for w in L['w'])
    return frecuencias.datos


def conocida(w: str) -> bool:
    w = pelar(w)
    return bool(w) and re.fullmatch(rf'[{LETRA}]{{2,}}', w) is not None and w not in desconocidas()


def cotejar(n: int, ls: list[dict]):
    """Donde Tesseract y Acrobat discrepan en una palabra, se elige la que conoce el diccionario o la más repetida en el libro."""
    ws = [w for L in ls for w in L['w']]
    otra = capa().get(n, [])
    sm = difflib.SequenceMatcher(None, [norm(w['t']) for w in ws], [norm(w) for w in otra], autojunk=False)
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i1 - i0 == j1 - j0):
            for w, a in zip(ws[i0:i1], otra[j0:j1]):
                t, pt, pa = w['t'], pelar(w['t']), pelar(a)
                if pt == pa or not pt or not pa or t.endswith('-') != a.endswith('-'):
                    continue
                if norm(pt) == norm(pa) and pt == sin_tilde(pa) and len(pt) > 2 and re.search('[a-z]', pt) \
                        and (conocida(pa) or t.endswith('-') or not conocida(pt) and frecuencias()[pt.lower()] < 4):   # Tesseract pierde tildes
                    DIFERENCIAS.append((n, t, a, t.replace(pt, pa), 'tilde'))
                    w['t'] = t.replace(pt, pa)
                    continue
                if t.endswith('-'):
                    DIFERENCIAS.append((n, t, a, t, 'corte'))
                    continue
                if (n, pt) in DE_ACROBAT or (n, pt) in DE_TESSERACT:
                    elegida = t.replace(pt, pa) if (n, pt) in DE_ACROBAT else t
                    DIFERENCIAS.append((n, t, a, elegida, 'revisada'))
                    w['t'] = elegida
                    continue
                pegada = pt[:-len(pa)] if len(pa) > 1 and pt.endswith(pa) and not conocida(pt) else ''
                if pegada and pa.islower() and pegada[1:].islower() | (len(pegada) == 1) and (conocida(pegada) or pegada in 'aeoyuAEOY') and conocida(pa):   # «Loideal» / «ideal» → «Lo ideal»
                    elegida, por = t.replace(pt, f'{pegada} {pa}'), 'pegada'
                elif re.search(r'\d', pt + pa):
                    elegida, por = t, 'número'
                elif not conocida(pt) and conocida(pa) and frecuencias()[pt.lower()] >= 5 and len(pt) > 2:      # yoga, chakra, gñana…
                    elegida, por = t, 'frecuente'
                elif not conocida(pt) and difflib.SequenceMatcher(None, norm(pt), norm(pa)).ratio() < .4:
                    elegida, por = t, 'distintas'
                elif conocida(pt) != conocida(pa):
                    elegida, por = (t, 'dicc') if conocida(pt) else (t.replace(pt, pa), 'dicc')
                elif not conocida(pt):
                    ft, fa = frecuencias()[pt.lower()], frecuencias()[pa.lower()]
                    elegida, por = (t, 'frec') if ft >= fa else (t.replace(pt, pa), 'frec')
                else:
                    elegida, por = t, 'ambas'
                DIFERENCIAS.append((n, t, a, elegida, por))
                w['t'] = elegida
        elif tag == 'replace':
            DIFERENCIAS.append((n, ' '.join(w['t'] for w in ws[i0:i1]), ' '.join(otra[j0:j1]), '=', 'grupo'))
        elif tag == 'delete':
            DIFERENCIAS.append((n, ' '.join(w['t'] for w in ws[i0:i1]), '', '=', 'solo tess'))
        elif tag == 'insert':
            DIFERENCIAS.append((n, '', ' '.join(otra[j0:j1]), '=', 'solo acrobat'))
    for L in ls:
        L['t'] = ' '.join(w['t'] for w in L['w'])


# ───────────────────────────── bloques ─────────────────────────────

FIN = re.compile(r'[.:!?…»”"’)\]*]\s*$')
VINETA = re.compile(r'^(?:[eo0Oc9*•+«»°ºQ@¢s.·*]|[eo][.,]|\*)$')
NUMERO = re.compile(r'^(\d{1,2})[.,]$')
LITERAL = re.compile(r'^([a-zñ0-9]|ce)\)$')
CABECERAS = re.compile(r'^\W*(claves del|la pr[aá]ctica del|yoga\W*$|tantra\W*$|el universo y|[íi]ndice\W*$|ap[eé]ndice\W*$|glosario\W*$)', re.I)
COMPUESTOS = {'frío-calor', 'mental-emocional', 'positiva-negativa', 'concentración-meditación', 'inafectado-manteniendo',
              'cuerpo-mente', 'psíquico-energético', 'psíquico-energéticos', 'expansión-replegamiento', 'eliminación-expulsión',
              'integrador-coordinador', 'contrayendo-destrabando'}


UNIONES: list[tuple[str, str]] = []


def cortar(a: str, b: str) -> str:
    """Une dos renglones; la palabra cortada con guion se recompone."""
    a = a.rstrip()
    m = re.search(rf'([{LETRA}]+)-$', a)
    if m and re.match(rf'[{LETRA}]', b):
        sig = re.match(rf'[{LETRA}]+', b).group(0)
        if f'{m.group(1)}-{sig}'.lower() in COMPUESTOS or (sig[0].isupper() and not m.group(1).isupper()):
            return a + b
        UNIONES.append((m.group(1), sig))
        return a[:-1] + b
    return f'{a} {b}'


def limpiar(t: str) -> str:
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([,.;:!?”»)\]])', r'\1', t)
    t = re.sub(r'([¿¡«“(\[])\s+', r'\1', t)
    return t


def bloques_de_pagina(n: int) -> tuple[list[dict], list[dict]]:
    ls = renglones(n)
    cotejar(n, ls)
    regs = regiones(n)
    alto = 2560
    ls = [L for L in ls if not (L['y0'] < 175 and CABECERAS.match(L['t']) and L['x0'] != 0 and L['h'] < 34)]
    ls = [L for L in ls if not (L['y0'] > alto and re.fullmatch(r'\W*[\dOoIl]{1,4}\W*', L['t']))]
    # notas al pie: desde el primer renglón «3) …» del pie de la página
    notas: list[dict] = []
    corte = next((i for i, L in enumerate(ls) if L['y0'] > 1700 and re.match(r'^\d{1,2}\)', L['t']) and L['h'] <= 31), None)
    if corte is not None:
        for L in ls[corte:]:
            m = re.match(r'^(\d{1,2})\)\s*(.*)$', L['t'])
            if m:
                notas.append({'num': m.group(1), 'texto': m.group(2), 'pag': n - DIFERENCIA})
            elif notas:
                notas[-1]['texto'] = cortar(notas[-1]['texto'], L['t'])
        ls = ls[:corte]
    if not ls:
        return [{'tipo': 'html', 'texto': r['html'], 'pag': n - DIFERENCIA, 'reg': r} for r in regs], notas
    anchos = [L for L in ls if L['x1'] - L['x0'] > 1100] or ls
    def con_marca(L):
        p = L['w'][0]['t']
        return len(L['w']) > 1 and (VINETA.match(p) or NUMERO.match(p) or LITERAL.match(p))
    xs = sorted(L['x0'] for L in ls if not con_marca(L)) or sorted(L['x0'] for L in ls)
    izq = next((x for x, y in zip(xs, xs[1:]) if y - x <= 14), xs[0])
    der = statistics.quantiles([L['x1'] for L in anchos], n=10)[-1] if len(anchos) > 1 else 1650
    for L in ls:                                               # márgenes reales del renglón, según las figuras que tenga al lado
        L['izq'], L['der'] = izq, der
        for r in regs:
            x0, y0, x1, y1 = r['caja']
            if y0 - 60 < L['medio'] < y1 + 45 and r['tipo'] == 'figura':
                if x0 >= L['x1'] - 20 and x0 > 900:
                    L['der'] = min(L['der'], x0 - 40)
                elif x1 <= L['x0'] + 20 and x1 < 1100:
                    L['izq'] = L['x0'] if L['x0'] - x1 < 60 else max(L['izq'], x1 + 30)
    bs: list[dict] = []
    for i, L in enumerate(ls):
        ws = L['w']
        prim = ws[0]['t']
        previo = ls[i - 1] if i else None
        hueco = previo is None or L['medio'] - previo['medio'] > 66
        marca = None
        if len(ws) > 1:
            if VINETA.match(prim) and ws[0]['w'] < 40 and ws[1]['x'] - (ws[0]['x']) > 26 and ws[1]['x'] - ws[0]['x'] < 75 \
                    and (hueco or FIN.search(previo['t']) or (bs and bs[-1]['marca'] == '•' and abs(ws[1]['x'] - bs[-1]['cuelga']) < 9)) \
                    and (not re.match(r'[a-zñ]', ws[1]['t']) or L['x0'] > izq + 14):
                marca = '•'
            elif NUMERO.match(prim):
                marca = NUMERO.match(prim).group(1) + '.'
            elif LITERAL.match(prim):
                marca = prim
            elif bs and bs[-1]['marca'] and bs[-1]['cuelga'] and abs(ws[1]['x'] - bs[-1]['cuelga']) < 9 \
                    and ws[0]['x'] < bs[-1]['cuelga'] - 22 and abs(ws[0]['x'] - bs[-1]['ls'][0]['x0']) < 16:
                marca = '•' if bs[-1]['marca'] == '•' else '?)' if bs[-1]['marca'].endswith(')') else '?.'
                if re.fullmatch(r'[A-ZÁÉÍÓÚ][a-záéíóúñ]*', prim):     # la viñeta se perdió y la primera palabra ocupa su sitio
                    marca = marca if marca == '•' else None
                    ws = [ws[0], *ws]
        if marca:
            L['t'] = marca + ' ' + ' '.join(w['t'] for w in ws[1:])
        elif re.match(r'^[—–-]\s+[A-ZÁÉÍÓÚ]', L['t']):
            L['t'] = re.sub(r'^[—–-]\s+', '', L['t'])
        L['t'] = re.sub(r'-\s+[.,\'`:;*]$', '-', L['t'])
        nuevo = hueco or bool(marca)
        if not nuevo:
            b = bs[-1]
            ult = b['ls'][-1]
            corto = ult['x1'] < ult['der'] - 130 and FIN.search(ult['t'])
            sangra = (len(b['ls']) > 1 or not b['marca']) and L['x0'] > ult['x0'] + 38 and L['x0'] - L['izq'] < 110 and FIN.search(ult['t'])
            if n - DIFERENCIA >= 363:                          # glosario y bibliografía: cada entrada es un párrafo
                nuevo = bool(re.match(rf'^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ() -]{{2,}}\s*[-–—]\s*\S', L['t'])) if n - DIFERENCIA < 373 else bool(
                    FIN.search(ult['t']) and L['t'][:3].isupper())
            else:
                nuevo = bool(corto and not b['marca'] or sangra)
        if nuevo:
            bs.append({'ls': [L], 'marca': marca, 'cuelga': (bs[-1]['cuelga'] if ws[0] is ws[1] else ws[1]['x']) if marca else 0})
        else:
            bs[-1]['ls'].append(L)
    ordenar_marcas(bs, n)
    out: list[dict] = []
    for b in bs:
        texto = b['ls'][0]['t']
        for L in b['ls'][1:]:
            texto = cortar(texto, L['t'])
        L0 = b['ls'][0]
        # versos y fórmulas: varios renglones, todos cortos
        versos = (not b['marca'] and len(b['ls']) > 1 and all(L['x1'] < L['der'] - 200 for L in b['ls']))
        if not b['marca'] and re.match(r'^[eo*•] [A-ZÁÉÍÓÚÑ]', texto):
            b['marca'] = '•'
            texto = '• ' + texto[2:]
        if not b['marca'] and n not in (335, 336) and re.match(r'^a [A-ZÁÉÍÓÚÑ]', texto):
            b['marca'], texto = '•', '• ' + texto[2:]
        fila = {'tipo': 'p', 'texto': limpiar(texto), 'pag': n - DIFERENCIA, 'marca': b['marca'], 'x0': L0['x0'] - izq, 'y0': L0['y0'],
                'h': statistics.median(L['h'] for L in b['ls']), 'g': statistics.median(L['g'] for L in b['ls']), 'n': len(b['ls']),
                'x1': b['ls'][-1]['x1'], 'der': b['ls'][-1]['der'], 'izq': L0['izq'] - izq,
                'renglones': [limpiar(L['t']) for L in b['ls']], 'versos': versos}
        clasificar(fila, n)
        out.append(fila)
    k = 1
    while k < len(out):                                        # título en dos renglones muy separados
        a, b = out[k - 1], out[k]
        if a['tipo'] == b['tipo'] == 'h2' and b['y0'] - a['y0'] < 92 and not a['texto'].endswith('.'):
            a['texto'] += ' ' + b['texto']
            del out[k]
        else:
            k += 1
    for r in regs:
        k = next((k for k, b in enumerate(out) if b['tipo'] != 'html' and b['y0'] >= (r['caja'][3] if r['html'].startswith('<p>{') else r['caja'][1] - (45 if r['tipo'] == 'figura' else 0))), len(out))
        out.insert(k, {'tipo': 'html', 'texto': r['html'], 'pag': n - DIFERENCIA, 'reg': r, 'y0': r['caja'][1]})
    return out, notas


AVISOS: list[str] = []


def ordenar_marcas(bs: list[dict], n: int):
    """Las letras y números de lista mal leídos («ce)», «5)» por «b)», «5,») se corrigen por su orden."""
    prev = ordenar_marcas.previa if bs and bs[0]['marca'] else None
    ordenar_marcas.previa = None
    for b in bs:
        m = b['marca']
        if not m or m == '•':
            continue
        if prev and m[-1] == prev['marca'][-1]:
            k = prev['marca'][:-1]
            espera = (str(int(k) + 1) if k.isdigit() else chr(ord(k) + 1) if len(k) == 1 else k) + m[-1]
            salto = (m[:-1].isdigit() and k.isdigit() and int(m[:-1]) > int(k) + 1) or (
                len(m) == 2 and m[0].isalpha() and len(k) == 1 and k.isalpha() and m[0] > espera[0] and (m[0], espera[0]) != ('e', 'c'))
            if salto:
                AVISOS.append(f'PDF {n}: después de «{prev["marca"]}» viene «{m}» · {b["ls"][0]["t"][:50]}')
            elif m != espera and not m.startswith(('1.', 'a)', '1)')):
                AVISOS.append(f'PDF {n}: marca «{m}» → «{espera}» · {b["ls"][0]["t"][:50]}')
                t = b['ls'][0]['t']
                b['ls'][0]['t'] = espera + t[len(m):] if t.startswith(m) else t
                b['marca'] = espera
        elif m[0] in '?' or (m[-1] == ')' and m[0].isdigit()):
            AVISOS.append(f'PDF {n}: marca dudosa «{m}» · {b["ls"][0]["t"][:50]}')
        prev = b
        ordenar_marcas.previa = b if b is bs[-1] or b is bs[-2] else None


ordenar_marcas.previa = None


def clasificar(b: dict, n: int):
    """Decide si un bloque es título (h2/h3), cita, firma o párrafo."""
    t = b['texto']
    if n in (p + DIFERENCIA for p in range(363, 377)):
        if re.fullmatch(r'(GLOSARIO|BIBLIOGRAF[ÍI]A)', t):
            b['tipo'] = 'cab'
        elif re.fullmatch(r'[A-ZÑ]|\(0\)', t):
            b['tipo'] = 'h3'
        b['versos'] = False
        return
    if b['marca']:
        return
    mayus = re.match(r'^[¿"“]?(?:[A-ZÁÉÍÓÚÑÜ]{3,}|LA|EL|LAS|LOS)\b', t) is not None
    corto = b['n'] <= 3 and len(t) < 130 and b['x0'] - b['izq'] < 45
    if re.match(r'^[A-ZÁÉÍÓÚÑ -]+: ?[a-záéíóú]', t):
        return
    if corto and (b['h'] >= 39 or mayus) and not re.search(r'[a-z],? [a-z].{70,}', t) and not re.search(r'[:;,]$', t):
        b['tipo'] = 'h2' if (len(re.sub(r'[^A-ZÁÉÍÓÚÑ]', '', t)) > .6 * len(re.sub(r'[^A-Za-zÁÉÍÓÚÑáéíóúñ]', '', t))) else 'h3'
    elif corto and t[:1].isupper() and not re.search(r'[.:;,!…]$', t) and not b['versos'] and len(t) < 95:
        b['tipo'] = 'h3'
    elif corto and re.match(r'^(Posición(es)? n|\d ?[-–] [A-Z]|Fase [IV]+ ?[-–]|Técnica [IV]+ ?[-–]|Ejercicio)', t) and len(t) < 110:
        b['tipo'] = 'h3'
    elif b['x0'] > 480 and len(t) < 90 and b['n'] <= 3:
        b['clase'] = 'firma'
    elif b['x0'] - b['izq'] > 130 and b['n'] >= 2:
        b['clase'] = 'cita'


# ───────────────────────────── el libro ─────────────────────────────

# Bloques de portadilla que se quitan al comienzo de capítulo (ya están en el <h2> de la parte): folio → cuántos.
PORTADILLA = {19: 2, 45: 2, 65: 2, 103: 3, 119: 3, 147: 3, 283: 3, 349: 2, 363: 1, 373: 1, 11: 1, 13: 1, 15: 1}


def bloques_del_libro() -> dict[str, dict]:
    por_parte = {}
    for slug, titulo, f0, f1, _ in PARTES:
        bloques: list[dict] = []
        notas: list[dict] = []
        for f in range(f0, f1 + 1):
            if f in (4, 5, 6, 7, 8, 10, 102):
                continue
            bs, ns = bloques_de_pagina(f + DIFERENCIA)
            notas += ns
            bs = [b for b in bs if b['tipo'] != 'cab'][PORTADILLA.get(f, 0) if f not in (363, 373) else 0:]
            for b in bs:
                aplicar_manual(b, f)
            bs = [b for b in bs if b['tipo'] != 'nada']
            bs = [x for b in bs for x in partir(b)]
            # el párrafo que sigue de la página anterior se une a ella
            primero = next((b for b in bs if b['tipo'] != 'html'), None)
            ultimo = next((b for b in reversed(bloques) if b['tipo'] != 'html'), None)
            if primero and ultimo and primero['tipo'] == 'p' and ultimo['tipo'] == 'p' and ultimo.get('clase') != 'firma' and not primero['marca'] \
                    and f not in NO_UNIR and (not re.search(r'[.:!?…»”)]\s*$', ultimo['texto']) or primero['texto'][:1].islower()):
                ultimo['texto'] = limpiar(cortar(ultimo['texto'], primero['texto']))
                bs.remove(primero)
            bloques += bs
        for b in bloques:
            if b['tipo'] != 'html':
                b['texto'] = corregir(b['texto'])
                b['renglones'] = [corregir(t) for t in b.get('renglones', [])]
        ordenar_titulos(bloques)
        for x in notas:
            x['texto'] = corregir(limpiar(x['texto']))
        por_parte[slug] = {'bloques': bloques, 'notas': notas}
    return por_parte


# ───────────────────────────── correcciones ─────────────────────────────

NO_UNIR: set[int] = {75}
# (folio, comienzo del texto del bloque): cambios de tipo o de texto, vistos en el escaneo.
MANUAL: dict[tuple[int, str], dict] = {
    (31, '“El Tao que'): {'clase': 'cita'}, (195, '(2b) (3)'): {'tipo': 'nada'}, (374, '3/74'): {'texto': 'Pandit, M.P.:'},
    (53, 'Durga ya'): {'tipo': 'nada'}, (75, 'ETER'): {'tipo': 'nada'}, (75, 'AIRE'): {'tipo': 'nada'}, (75, 'FUEGO'): {'tipo': 'nada'},
    (76, 'AGUA'): {'tipo': 'nada'}, (76, 'TIERRA'): {'tipo': 'nada'},
    (30, 'ASANA.'): {'tipo': 'h3', 'versos': False}, (50, 'LOS CAMINOS DE'): {'tipo': 'h2', 'versos': False}, (221, 'SHALABHASANA.'): {'tipo': 'h2', 'versos': False},
    (332, 'Ejercicio D -'): {'tipo': 'h3', 'versos': False}, (332, '“AUM” representa'): {'tipo': 'p', 'versos': False}, (86, 'se ve condicionada'): {'tipo': 'nada'}, (82, 'CORRESPONDENCIA'): {'tipo': 'h3', 'clase': ''}, (88, 'BRAHMA'): {'clase': ''},
    (90, 'CHAKRAS PRINCIPALES'): {'tipo': 'nada'}, (90, 'LOS CHAKRAS PRINCIPALES'): {'tipo': 'h2'},
    (152, 'A Ll'): {'tipo': 'nada'}, (173, '=>'): {'tipo': 'nada'}, (181, 'Espirando'): {'clase': ''}, (183, '(A'): {'tipo': 'nada'},
    (189, '(3) (4)'): {'tipo': 'nada'}, (165, 'Pautas generales'): {'tipo': 'h3', 'versos': False}, 
    (163, 'La actitud mental'): {'tipo': 'h3', 'versos': False}, (302, '“El camino”'): {'tipo': 'h3', 'versos': False},
    (303, '“Toma de consciencia y vis'): {'tipo': 'h3', 'versos': False}, (304, '“Los tres cuerpos”'): {'tipo': 'h3', 'versos': False}, (169, '9. Meditación:'): {'tipo': 'h3'},
    (255, 'ra ECC'): {'tipo': 'nada'}, (255, 'posición de pie'): {'tipo': 'p', 'texto': 'Para aprender uddiyana bandha es más fácil iniciarse en la posición de pie.'}, (280, '—_'): {'tipo': 'nada'},
    (239, 'Repite el'): {'tipo': 'p'},
    **{(245, t): {'clase': ''} for t in ('La sesión', 'Existen', 'El proceso', 'Puedes', 'A continuación', 'Antes de')},
    (245, 'LA RELAJACIÓN'): {'tipo': 'h2'},
}
# folio → [(leído, impreso)]: palabras que los dos motores no resuelven solos, comprobadas en la imagen de la página.
PUNTUALES: dict[int, list[tuple[str, str]]] = {
    9: [('Digambar Madrid', 'Digambar\nMadrid')],
    11: [('Moya Director', 'Moya\nDirector')],
    13: [('el autor 0,', 'el autor o,')],
    16: [('Angel M* Robles', 'Angel Mª Robles')],
    97: [('control! sobre', 'control sobre')],
    301: [('Al! mismo', 'Al mismo')],
    24: [('resueltos. La actitud', 'resueltos.\nf) La actitud')],
    32: [('NI YOGA. Yoga de la en', 'KUNDALINI YOGA. Yoga de la en')],
    20: [('7:va', 'jiva')],
    62: [('971', 'guru')],
    162: [('Pvita realizar', 'Evita realizar')],
    266: [('fases 1 y II', 'fases I y II'), ('fase L,', 'fase I,')],
    328: [('Técnica 1 -', 'Técnica I -')],
    35: [('de J.C.,.cuando', 'de J.C., cuando')],
    44: [('RAJA YOGA: e ASTHANGA', 'RAJA YOGA:\n• ASTHANGA')],
    49: [('1) Yoga', 'l) Yoga'), ('2) Medicina', 'm) Medicina'), ('3) Ciencia', 'n) Ciencia'),
         ('4) Arte', 'o) Arte')],
    54: [('energía _ sexual', 'energía sexual')],
    58: [('TANTRISMO HINDU', 'TANTRISMO HINDÚ')],
    68: [('7hwa', 'Jihwa')],
    72: [('ahamka- 7a', 'ahamkara'), ('71anas', 'manas')],
    73: [('7agrat', 'jagrat')],
    84: [('7da', 'ida')],
    85: [('a7na', 'ajna')],
    88: [('el. apego', 'el apego')],
    90: [('Ls', 'LOS CHAKRAS PRINCIPALES')],
    92: [('los * karmas', 'los karmas')],
    99: [('aguje- 70s', 'agujeros')],
    121: [('7a/a yogui', 'raja yogui')],
    125: [('ser<==i=1 > interiorización', 'sensorial o interiorización')],
    133: [('178una', 'nirguna'), ('Brahma. El practicante', 'Brahma.\nEl practicante')],
    149: [('/lota', 'lota')],
    164: [('Movimiento: * Lento e Fluido e Relajado', 'Movimiento:\n• Lento\n• Fluido\n• Relajado'),
          ('Respiración: * Abdominal * Lenta y amplia * Coordinada', 'Respiración:\n• Abdominal\n• Lenta y amplia\n• Coordinada')],
    165: [('Actitud mental: * Consciencia', 'Actitud mental:\n• Consciencia')],
    177: [('simul- > táneamente', 'simultáneamente')],
    182: [('1spirando', 'Inspirando')],
    184: [('princi piantes', 'principiantes')],
    191: [('CL ADITARIA ACANTA Dactauen enhra ac hnmhrne', 'SARVANGASANA. Postura sobre los hombros.')],
    193: [('kerani', 'karani')],
    195: [('shivshasana', 'shirshasana')],
    203: [('sa7- vangasana', 'sarvangasana')],
    207: [('cielo. "2. Espirando', 'cielo.\n2. Espirando')],
    208: [('sa7vangasana', 'sarvangasana')],
    219: [('manipura chaa', 'manipura chakra'), ('advasana', 'shavasana')],
    245: [('puede í practicarse', 'puede practicarse')],
    256: [('manipu- 7a', 'manipura')],
    268: [('cora- _—_— zón', 'corazón')],
    269: [('7asagra', 'nasagra')],
    270: [('3-0M', '3-OM')],
    280: [('AANMUVUMMM', 'AAAUUUMMM')],
    287: [('samadh1', 'samadhi')],
    304: [('manipua', 'manipura'), ('SWadhisthana', 'Swadhisthana')],
    310: [('inmersión * hacia', 'inmersión hacia')],
    327: [('17ataka', 'trataka')],
    331: [('capítulo VD)', 'capítulo VI)')],
    336: [('12 Parte', '1ª Parte'), ('22 Parte', '2ª Parte')],
    338: [('gu74', 'guru')],
    339: [('270ham', 'aroham')],
    340: [('SOOOO00O', 'SOOOOOO')],
    341: [('HASAMMM', 'HAAAMMM')],
    109: [('tattas', 'tattwas')],
    127: [('salia de un', 'salta de un'), ('naturaleza”', 'naturaleza.”')],
    154: [('descienda. - Cuando', 'descienda. Cuando')],
    238: [('1) Toda', 'f) Toda')],
    359: [('gu7u4', 'guru'), ('El gu en', 'El guru en')],
    368: [('(0)', 'O'), ('Inspiración, Fase', 'Inspiración. Fase')],
    373: [('EXTASIS', 'ÉXTASIS'), ('SERPENTINO,.', 'SERPENTINO.'), ('RELAJACION', 'RELAJACIÓN')],
    374: [('Pierre:, YOGA', 'Pierre:\nYOGA'), ('MEDITATION, Ball', 'MEDITATION. Ball')],
    375: [('PSYCHOTHERAFY', 'PSYCHOTHERAPY'), ('1984. - TATTWA', '1984.\nTATTWA'), ('Swami:, CONC', 'Swami:\nCONC'),
          ('Michael:, MIS', 'Michael:\nMIS'), ('NIDRA. Editados', 'NIDRA.\nEditados')],
    376: [('Trust, Rish', 'Trust. Rish'), ('1979,', '1979.')],
}
# Errores de reconocimiento que se repiten (expresión regular, reemplazo).
# Segunda vuelta: anomalías de puntuación y palabras cortadas detectadas en el texto ya armado.
for _folio, _pares in {
    49: [('La) La', 'a) La'), ('astronomía,', 'astronomía.')],
    30: [('física,', 'física.'), ('(rana)', '(prana)')],
    50: [('(Techa)', '(Iccha)'), ('NIVRITTI,', 'NIVRITTI.')],
    221: [('saltamontes,', 'saltamontes.')],
    74: [('Vayu — (', 'Vayu ('), ('(Éter) — -1', '(Éter) -1')],
    77: [('princi pio', 'principio')],
    82: [('sutil junto con', 'sutil (junto con')],
    84: [('. ida parte', '. Ida parte')],
    86: [('cerebral >....', 'cerebral se ve condicionada por el flujo de los nadis y la respiración nasal.')],
    358: [('pure-Za', 'pureza')],
    100: [('inexpre-. sable', 'inexpresable')],
    130: [('que. dejar', 'que dejar')],
    136: [('asaltado. por', 'asaltado por')],
    152: [('abdo-- men', 'abdomen')],
    153: [('ner-Vioso', 'nervioso')],
    188: [('intuición,, niveles', 'intuición, niveles')],
    211: [('arriba. o', 'arriba.')],
    241: [('> Se realiza', 'Se realiza')],
    246: [('contacto” entre', 'contacto entre')],
    257: [('ashwisni', 'ashwini')],
    260: [('Raja” Yoga', 'Raja Yoga')],
    269: [('apo- A yarse', 'apoyarse')],
    288: [('encontrarse. en', 'encontrarse en')],
    308: [('sucesi-Vos', 'sucesivos')],
    316: [('tú..Consciente', 'tú. Consciente'), ('inafectado-manteniendo', 'inafectado- manteniendo')],
    317: [('ch:- dakasha', 'chidakasha')],
    318: [('creencias” rel', 'creencias rel')],
    337: [('cabeza. de forma', 'cabeza, de forma'), ('pul gares', 'pulgares')],
    339: [('que-ha', 'que ha')],
}.items():
    PUNTUALES.setdefault(_folio, []).extend(_pares)

CORRECCIONES: list[tuple[str, str]] = [
    (r'(?<=\]),\.(?=[a-z])', ', '), (r'(?<=\)),\.(?=[a-z])', ', '),    (r'(?<=\d)\.(?=[A-Z][a-z])', '. '), (r"\by['’]?(?=30\.0)", 'y '),(r'chídakasha', 'chidakasha'), (r'\bsushummna', 'sushumna'), (r'Swami Satyananda\. Saraswati', 'Swami Satyananda Saraswati'),
    (r'(?<=[a-zñáéíóú]), (?=(?:El|La|Los|Las|Su|En|Cuando) [a-zñáéíóú])', '. '), (r'(Respiración: \w+) [-–—>L ]+(?=Chakra)', r'\1 '), (r'(?<=Respiración: espirar) [->]+', ''), (r'\(0 (?=“V”)', '(o '),
    (r'\bVi(?:gh|gi)anamaya', 'Vigñanamaya'), (r'\bvi(?:gh|gi)anamaya', 'vigñanamaya'), (r'\bVIGNANAMAYA', 'VIGÑANAMAYA'),
    (r'\bGhanendriya', 'Gñanendriya'), (r'\b(?:gh|eñ)anendriya', 'gñanendriya'), (r'\bGRANA\b', 'GÑANA'),
    (r'\bGhana\b', 'Gñana'), (r'\bghana\b', 'gñana'), (r'\bXarna', 'Karna'), (r'\bXapal', 'Kapal'), (r'\bWutkrama', 'Vyutkrama'),
    (r'\bwana\b', 'vyana'), (r'\bDuwesha', 'Dwesha'), (r'\bSuwadhyaya', 'Swadhyaya'), (r'\bAPAÑNA', 'APANA'), (r'\bbrana\b', 'prana'),
    (r'\b(?:br|pral)at?yahara', 'pratyahara'), (r'\bpralyahara', 'pratyahara'), (r'\bs(?:ae|e)madhi', 'samadhi'), (r'\bMumubshutva', 'Mumukshutva'),
    (r'\bEhagra', 'Ekagra'), (r'\bKUNDALINT\b', 'KUNDALINI'), (r'\bkundalint\b', 'kundalini'), (r'\b([Vv])ishud(?:dht|ahi)\b', r'\1ishuddhi'),
    (r'\bSHANKHINT', 'SHANKHINI'), (r'\bYASHASVINT', 'YASHASVINI'), (r'\bGANDHARTI', 'GANDHARI'), (r'\bBANDIIA', 'BANDHA'),
    (r'\bKOS(?:HI|IH)A', 'KOSHA'), (r'\bVAITRAGYA', 'VAIRAGYA'), (r'\bJIVANMUKRTA', 'JIVANMUKTA'), (r'\bDEARANA', 'DHARANA'),
    (r'\bUadiyana', 'Uddiyana'), (r'\bVjjayi', 'Ujjayi'), (r'(?:4//|77|u5/?|u//|u/|/|uj/|ujj/)ay[ií1]\b', 'ujjayi'), (r'(?<=\()ay[ií]\b', 'ujjayi'), (r'\b[uU]/+jay[ií]', 'ujjayi'),
    (r'\bYriksasana', 'Vriksasana'), (r'\bSHTVAYA', 'SHIVAYA'), (r'\bAsampragyaia', 'Asampragyata'),
    (r'\bRISHIT\b', 'RISHI'), (r'\bSHAMBHAYVI', 'SHAMBHAVI'), (r'\bDiyana\b', 'Dhyana'), (r'\bdayana\b', 'dhyana'), (r'\bIL?DA\b', 'IDA'),
    (r'\bpraenayama', 'pranayama'), (r'\bCANAL PSIQUICO', 'CANAL PSÍQUICO'), (r'\bCUERPO PRANICO', 'CUERPO PRÁNICO'), (r'\bPRITEHIVI', 'PRITHIVI'), (r'\bt[áa]mbate', 'túmbate'), (r'\bpsiíquico', 'psíquico'), (r'\bajua\b', 'ajna'), (r'\bAina\b', 'Ajna'),
    (r'muladha- 7a', 'muladhara'), (r'\B/ujjayi', 'ujjayi'), (r'¿da(?= (?:y|nadi|tiene|por)\b|\.)', 'ida'), (r'¿(?=japa\b|jalandhara\b)', ''),
    (r'(?<![\d,.:-])(?<!\. )\b0\b(?= [a-záéíóú])', 'o'), (r'\bCap\. ?II\b', 'Cap. II'),
    (r'KUNDALIKUNDALINI', 'KUNDALINI'), (r'\bYVayu', 'Vayu'), (r'\bEntray\b', 'Entra y'), (r'\bAyudaa\b', 'Ayuda a'), (r'\b([Ss])imbolo', r'\1ímbolo'),
    (r'(?<=[Cc]apítulo )IL\b', 'II'), (r'(H\. Y\. P\.?”) IL\.? 2', '“H. Y. P.” II. 2'), (r'““H', '“H'), (r'^(.*[A-Z]{4}), Postura', r'\1. Postura'),
    (r'^ASANAS, ', 'ASANAS. '), (r'^DHARANA, ', 'DHARANA. '),
    (r'\bUbkkatasana', 'Ukkatasana'), (r'\bGuftasana', 'Guptasana'), (r'\bzeti\b', 'neti'), (r'\bbilta\b', 'pitta'), (r'\bDEANURASANA', 'DHANURASANA'),
    (r'\bmuladhaya', 'muladhara'), (r'\bshivaisla', 'shivaista'), (r'\bNah\b(?=,)', 'Nath'), (r'\bPay\)', 'Payu)'), (r'\bChakshz\b', 'Chakshu'),
    (r'\bs(?:hatkerma|hatkaerma)', 'shatkarma'), (r'\bS(?:ambkhya)\b', 'Samkhya'),
    (r'\bEsel\b', 'Es el'), (r'\bEnel\b', 'En el'), (r'\benel\b', 'en el'), (r'\bEselejercicio', 'Es el ejercicio'),
    (r'\bLaactitud', 'La actitud'), (r'\bLarespiración', 'La respiración'), (r'\blLarepetición', 'La repetición'), (r'\blafase', 'la fase'),
    (r'\besla\b', 'es la'), (r'\blavirtud', 'la virtud'), (r'\bParaevitar', 'Para evitar'), (r'\bPararealizar', 'Para realizar'),
    (r'\bclavepara', 'clave para'), (r'\bdejarir\b', 'dejar ir'), (r'\bestreñiimiento', 'estreñimiento'), (r'\bsiemnpre', 'siempre'),
    (r'\bmimsmo', 'mismo'), (r'\bsts\b', 'sus'), (r'\bverdadeya', 'verdadera'), (r'\bverdaderó\b', 'verdadero'), (r'\bAfñanza', 'Afianza'),
    (r'\bexistericia', 'existencia'), (r'\bTanira\b', 'Tantra'), (r'TRA@45', 'TANTRA'), (r'\balo largo\b', 'a lo largo'), (r'\balos\b', 'a los'),
    (r'\bala (?=influencia|altura|vez|derecha|izquierda|Luna|vida)', 'a la '), (r'\basi\b(?= )', 'así'),
    (r'escuelaQGyogabindu', 'escuela@yogabindu'), (r'bybQyogavision', 'byb@yogavision'),
    (r'\bPosici[oó]n(es)?\s+(?:n|ne|ra|mi|no|ID)[*°º]*\s*(\d+)', r'Posición\1 nº \2'),
    (r'\b(Capítulo|Técnica|Fase|FASE|Apartado|fase|CAPÍTULO)( [-–] )? ?(?:Il|IL|Ll|ll)\b', r'\1\2 II'),
    (r'([A-ZÑ]{4,}),\. ', r'\1. '), (r'^([A-ZÑ]{4,}(?: [A-ZÑ]{4,})*), (?=[A-Z][a-zé]+ )', r'\1. '),
    (r'\b(\d)[*%] ([Ff]ase)\b', r'\1ª \2'), (r'\b(\d) (?=Parte -)', r'\1ª '), (r'¿es(?= el único)', 'es'), (r'(?<=\()agrat\b', 'jagrat'), (r'\bsushupt\?\)', 'sushupti)'), (r'(?<=VAYU)[\'’]', ''), (r'\[La sens', 'La sens'), (r' -(?=a ciertas áreas)', ' '), (r'visualizar tus - sue', 'visualizar tus sue'), (r'interdepen- - dencia', 'interdependencia'), (r'\boí Yoga', 'of Yoga'), (r'“firmeza “y', '“firmeza” y'), (r'Upanishad“describe', 'Upanishad” describe'), (r'Respiración: espirar [L>]$', 'Respiración: espirar'), (r'\bAla hora\b', 'A la hora'), (r'tendrán\. ninguna', 'tendrán ninguna'),
    (r'(\d)\*(?= [a-z])', r'\1ª'), (r'\bPosiciónes\b', 'Posiciones'),
    (r', n[*°] (\d) y n[*o°]+ (\d)', r', nº \1 y nº \2'), (r'(?<= )0(?= un acto)', 'o'),
    (r'\s*[-–]\s*$', ''), (r'(?<=\w[.,;:]) > (?=\w)', ' '),
]


USADAS: set[tuple] = set()


def partir(b: dict) -> list[dict]:
    """Un salto de línea puesto en PUNTUALES o MANUAL separa el bloque en varios."""
    if b['tipo'] == 'html' or '\n' not in b['texto']:
        return [b]
    res = []
    for i, t in enumerate(b['texto'].split('\n')):
        m = re.match(r'(•|\d{1,2}\.|[a-zñ]\)) ', t)
        res.append({**b, 'texto': t, 'renglones': [t], 'versos': False, 'marca': m.group(1) if m else None,
                    'clase': b.get('clase') if (i == 0 or b['pag'] < 14) and not m else None})
    return res


SUPERIORES = re.compile(r'^(LA PRÁCTICA|POSTURAS|ASANAS CLÁSICAS|EJERCICIO|VARIANTE|LA SESIÓN|ELEMENTOS|LA RESPIRACIÓN|LA PREPARACIÓN|'
                        r'LA RELAJACIÓN|CONSIDERACIONES|ALIMENTACIÓN|EL LABERINTO|YOGA,)')


# títulos de los capítulos I–V cuyo nivel no se deduce del tipo de letra: (folio, comienzo) → nivel
NIVEL = {**{(f, t): 'h2' for f, t in [(50, 'LOS CAMINOS DE'), (51, 'MANDALA, YANTRA'), (54, 'VAMA MARGA'), (54, 'LA SEXUALIDAD'), (74, 'LOS CINCO KOSHAS'),
                                      (84, 'LOS NADIS'), (87, 'LOS CHAKRAS'), (103, 'IDA Y PINGALA'), (112, 'PRANA Y APANA'),
                                      (114, 'BINDU Y NADA'), (120, 'RAJA YOGA'), (121, 'YOGA SUTRAS')]},
         **{(f, t): 'h3' for f, t in [(51, 'MANDALA'), (52, 'YANTRA'), (52, 'MANTRA'), (56, 'EL CEREMONIAL'), (58, 'SHAKTAS'), (59, 'SHIVAISMO'),
                                      (59, 'VAISNAVAS'), (59, 'SAURAS'), (60, 'GANAPATYAS'), (60, 'NYINGMAPA'), (60, 'GELUGPA'), (61, 'KAGYUPA'),
                                      (61, 'SAKYAPA'), (62, 'GURU'), (63, 'GURU'), (71, 'AHAMKARA'), (90, 'MULADHARA'), (91, 'SWADHISTHANA'),
                                      (134, 'LA POSTURA'), (134, 'LA RESPIRACIÓN'), (135, 'LOS CANALES'), (136, 'EL SÍMBOLO')]}}


def ordenar_titulos(bs: list[dict]):
    """Une el nombre de la técnica con su traducción («BHRAMARI PRANAYAMA. / Respiración de la abeja…») y fija el nivel."""
    k = 1
    while k < len(bs):
        a, b = bs[k - 1], bs[k]
        if a['tipo'] in ('h2', 'h3') and b['tipo'] in ('h3', 'p') and not b.get('marca') and a['pag'] == b['pag'] and b['y0'] - a['y0'] < 110 \
                and len(b['texto']) < 90 and (re.search(r'[A-ZÁÉÍÓÚÑ]{2}\.?$', a['texto']) and re.match(r'[A-ZÁÉ(][a-záéíóú]', b['texto'])
                                              and not re.match(r'(Técnica|Ritual|Introducción|Elabor|Preparación|Peso|Fase|Apartado|Kaula)', b['texto'])
                                              and (a['texto'].endswith('.') or b['texto'].startswith('(')) or b['texto'][:1].islower() and b['tipo'] == 'h3'):
            a['texto'] += ' ' + b['texto']
            a['tipo'] = 'h3'
            del bs[k]
        else:
            k += 1
    for b in bs:
        t = b.get('texto', '')
        if re.match(r'^(Posición(es)? nº \d|\d[ªº] (Fase|Parte)\b)', t) and len(t) < 110 and b['tipo'] == 'p':
            b['tipo'] = 'h3'
        if b['tipo'] in ('h2', 'h3') and b['pag'] < 147:
            b['tipo'] = next((v for (f, ini), v in NIVEL.items() if f == b['pag'] and t.startswith(ini)), b['tipo'])
        if b['tipo'] in ('h2', 'h3') and t.endswith(',') or b['tipo'] == 'p' and len(t) > 60 and t.endswith(',') and not b.get('versos'):      # punto final leído como coma
            b['texto'] = t[:-1] + '.'
        if b['tipo'] in ('h2', 'h3') and 147 <= b['pag'] < 363:
            if re.match(r'^[A-ZÑ]{4,}[A-ZÑ ]*\. [A-Z][a-zé]', t):
                b['tipo'] = 'h2'
            elif b['tipo'] == 'h2' and not SUPERIORES.match(t):
                b['tipo'] = 'h3'


def aplicar_manual(b: dict, f: int):
    if b['tipo'] != 'html':
        for leido, impreso in PUNTUALES.get(f, []):
            if leido in b['texto']:
                USADAS.add((f, leido))
                b['texto'] = b['texto'].replace(leido, impreso)
                b['renglones'] = [t.replace(leido, impreso) for t in b['renglones']]
        partido = b['texto'] if b['pag'] != 78 else re.sub(r'(?<=[a-z)”][.:;]) [-–—] (?=[A-ZÁÉÍÓÚ][A-Za-záéíóú])', '\n', b['texto'])        # listas con raya
        if partido != b['texto']:
            b['texto'] = partido
        b['texto'] = re.sub(r'(Respiración: \w+) (?:[-–—L>]+ )+(?=Chakra)', r'\1 ', b['texto'])
        m = re.search(r'(Respiración: .*?) (Chakra: \w+) (Bijamantra: .*)$', b['texto'])
        if m:                                                 # ficha de cada posición de la Salutación al Sol
            b.update(tipo='p', texto=m.group(0), renglones=list(m.groups()), versos=True, clase='')
    for (folio, inicio), cambio in MANUAL.items():
        if folio == f and b['tipo'] != 'html' and b['texto'].startswith(inicio):
            USADAS.add((f, inicio))
            b.update({'renglones': [cambio['texto']], 'versos': False} if 'texto' in cambio else {})
            b.update(cambio)


def corregir(t: str) -> str:
    for patron, rep in CORRECCIONES:
        t = re.sub(patron, rep, t)
    return t


# ───────────────────────────── HTML ─────────────────────────────

def esc(t: str) -> str:
    return html.escape(t, quote=False)


def en_linea(t: str) -> str:
    """Texto de un bloque; las llamadas de nota «[3]» del libro van como superíndice (no se leen en voz alta)."""
    return re.sub(r'\s*\[(\d{1,2})\]', r'<sup>[\1]</sup>', esc(t))


def indice_lateral(actual: str, datos) -> str:
    items, grupo = [], None
    for slug, titulo, f0, _, g in PARTES:
        if g != grupo:
            grupo = g
            items.append(f'<li><span class="toc-group">{esc(g)}</span></li>')
        marca = ' aria-current="page"' if slug == actual else ''
        sub = ''
        if slug == actual:
            hs = [b for b in datos[slug]['bloques'] if b['tipo'] == 'h2' and b.get('ancla')]
            if len(hs) > 1:
                sub = '<ul>' + ''.join(f'<li><a href="#{b["ancla"]}">{esc(sin_punto(b["texto"]))} <small>{b["pag"]}</small></a></li>' for b in hs) + '</ul>'
        items.append(f'<li><a class="toc-heading" href="{slug}.html#p{datos[slug]["folios"][0]}"{marca}>{esc(titulo)} <small>{f0}</small></a>{sub}</li>')
    return f'<ul class="toc">{"".join(items)}</ul>'


def sin_punto(t: str) -> str:
    return re.sub(r'(?<!\.)\.$', '', re.sub(r'\s*\[\d+\]', '', t))


ESTILO = '''
.notas-capitulo{font:13px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:var(--muted);border-top:1px solid var(--line);margin:30px 0 10px;padding-top:12px}.notas-capitulo summary{cursor:pointer;font-weight:600}.nota{margin:10px 0}.nota small{opacity:.7}.toc [aria-current=page]{color:var(--ink);font-weight:650}#reading h2,#reading h3{scroll-margin-top:105px}.page h2+h2{margin-top:8px}#reading sup{font-size:.6em;line-height:0}
#reading p.item{margin:.45em 0 .45em 1.6em;text-indent:-1.1em}#reading p.cita{margin-left:2.4em;font-style:italic}#reading p.firma{text-align:right}#reading p.verso{margin:.1em 0 .1em 2.4em}#reading p.entrada{margin:.6em 0}#reading p.autor{margin:1.3em 0 0;font-weight:650}
#reading figure{text-align:center}#reading figure img{display:inline-block;max-width:100%;border-radius:4px}#reading figure.trazo img{mix-blend-mode:multiply}body.dark #reading figure.trazo img{filter:invert(1);mix-blend-mode:screen}body.dark #reading figure.trama img{filter:brightness(.88)}
.tabla{overflow-x:auto;margin:26px 0}.tabla table{border-collapse:collapse;width:100%;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}.tabla table.ancha{min-width:1080px;font-size:13px}.tabla table.ritmo{width:auto;min-width:50%;margin-left:2.4em}.tabla th,.tabla td{border:1px solid var(--line);padding:9px 11px;text-align:center;vertical-align:middle}.tabla th{background:var(--soft);font-weight:650}
@media(max-width:780px){#reading p.item{margin-left:1.1em}#reading p.cita,#reading p.verso{margin-left:1.2em}.tabla table{font-size:13px}}
'''


def parrafos(b: dict) -> str:
    if b['tipo'] == 'html':
        return b['texto']
    if b['tipo'] in ('h2', 'h3'):
        ancla = f' id="{b["ancla"]}"' if b.get('ancla') else ''
        return f'<{b["tipo"]}{ancla}>{en_linea(b["texto"])}</{b["tipo"]}>'
    if b.get('versos') and b['renglones'] and not b.get('marca'):
        return ''.join(f'<p class="verso">{en_linea(t)}</p>' for t in b['renglones'])
    clase = 'item' if b.get('marca') else 'autor' if b['pag'] >= 373 and b['texto'].endswith(':') else 'entrada' if b['pag'] >= 363 else b.get('clase')
    return f'<p{f" class={chr(34)}{clase}{chr(34)}" if clase else ""}>{en_linea(b["texto"])}</p>'


def preparar(datos):
    for slug, titulo, f0, f1, _ in PARTES:
        d = datos[slug]
        k = 0
        for b in d['bloques']:
            if b['tipo'] == 'h2':
                k += 1
                b['ancla'] = f's{k}'
        d['folios'] = sorted({b['pag'] for b in d['bloques']})


def construir(i: int, datos) -> str:
    slug, titulo, f0, f1, grupo = PARTES[i]
    doc_id = f'{LIBRO}-{slug}'
    d = datos[slug]
    folios = d['folios']
    palabras = sum(len(b['texto'].split()) for b in d['bloques'] if b['tipo'] != 'html')
    paginas = {f: '' for f in folios}
    paginas[folios[0]] = f'<h2>{esc(titulo)}</h2>'
    for b in d['bloques']:
        paginas[b['pag']] += parrafos(b)
    secciones = [f'<section class="page" id="p{f}" data-page="{f}"><div class="page-label">Página {f}</div>{h}</section>'
                 for f, h in paginas.items()]
    if d['notas']:
        lista = ''.join(f'<div class="nota"><b>{x["num"]}</b> {esc(x["texto"])} <small>(p. {x["pag"]})</small></div>' for x in d['notas'])
        secciones[-1] = secciones[-1][:-len('</section>')] + (
            f'<details class="notas-capitulo"><summary>Notas ({len(d["notas"])})</summary>{lista}</details></section>')
    enlaces = ''
    if i:
        enlaces += f'<a rel="prev" href="{PARTES[i - 1][0]}.html"><span>← Anterior</span>{esc(PARTES[i - 1][1])}</a>'
    if i + 1 < len(PARTES):
        enlaces += f'<a rel="next" href="{PARTES[i + 1][0]}.html"><span>Siguiente →</span>{esc(PARTES[i + 1][1])}</a>'
    nota = ('Danilo Hernández (Swami Digambarananda Saraswati), «Claves del Yoga. Teoría y práctica», La Liebre de Marzo, 1997 '
            '(14.ª reimpresión, 2013). Texto reconocido (OCR) del escaneo, cotejado con una segunda lectura '
            'automática y corregido en parte a mano: puede conservar errores, sobre todo en los términos sánscritos. Los números de '
            'página son los del libro; el párrafo que pasa de una página a otra queda entero en la primera. Las figuras se recortaron '
            'del escaneo. No se conservan las cursivas. Las notas van plegadas al final y no se leen en voz alta.')
    mapa = json.dumps({str(f): f'{p[0]}.html' for p in PARTES for f in datos[p[0]]['folios']}, separators=(',', ':'))
    todos = sorted(f for p in PARTES for f in datos[p[0]]['folios'])
    css = (PLANTILLA / 'capitulos.css').read_text(encoding='utf-8') + ESTILO
    js = (PLANTILLA / 'capitulo-lectura.js').read_text(encoding='utf-8').replace('@PREFS@', f'{LIBRO}-prefs') \
        .replace('@ID@', doc_id).replace('@MAPA@', mapa)
    # Este libro no enlaza el escaneo: se quita el visor de páginas originales que trae la plantilla.
    js = re.sub(r"document\.querySelectorAll\('\.original'\).*?e\.target\.close\(\)\}\};", '', js, flags=re.S)
    ultimo = (PLANTILLA / 'capitulo-ultimo.js').read_text(encoding='utf-8').replace('@ULTIMO@', f'{LIBRO}-ultimo-capitulo') \
        .replace('@MAPA@', mapa)
    contexto = f'{TITULO_LIBRO} · {AUTORIA}' + (f' · {grupo.split(":")[0]}' if grupo and ':' in grupo else '')
    rango = f'PÁGINAS {folios[0]}–{folios[-1]}' if len(folios) > 1 else f'PÁGINA {folios[0]}'
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>{esc(titulo)} · {TITULO_LIBRO}</title>
<style>
{css}
</style>@CABEZA@</head><body data-audio-prefix="../../audio/" id="top" data-document-id="{doc_id}"><header data-reader-header></header><aside aria-label="Índice del libro"><h2>ÍNDICE DEL LIBRO</h2><nav aria-label="Contenido del libro">{indice_lateral(slug, datos)}</nav><form class="jumper" id="jump"><input type="number" id="pageNumber" min="{todos[0]}" max="{todos[-1]}" placeholder="{folios[0]}" aria-label="Número de página"><button>Ir a página</button></form><div class="sidebar-foot">{TITULO_LIBRO} · {AUTORIA}<br>Tu avance se guarda en este navegador.</div></aside><main><div class="book"><section class="cover"><div class="eyebrow">{esc(contexto)}</div><h1>{esc(titulo)}</h1><p class="author">{AUTORIA} · {esc(EDICION)}</p><div class="meta"><span>{rango}</span><span>{palabras:,} PALABRAS</span></div><div class="cover-bottom"><a class="start" href="#p{folios[0]}">Empezar a leer ↘</a></div><a class="resume" id="resume" href="#p{folios[0]}">Continuar leyendo →</a></section><div class="note">{esc(nota)}</div><article id="reading">{"".join(secciones)}</article><footer><nav class="chapter-links" aria-label="Capítulos">{enlaces}</nav><div class="footer-links"><a href="../../">Biblioteca</a><a href="#top">Volver al comienzo ↑</a></div></footer></div></main><a class="toplink" href="#top" aria-label="Volver arriba">↑</a>@PIE@<script>
{js}
</script><script>{ultimo}</script>@LECTOR@</body></html>
'''


def marco() -> dict[str, str]:
    """Enlaces a lector.css, íconos y scripts, copiados de una edición vigente para no quedar con versiones viejas."""
    modelo = (RAIZ / 'scripts' / 'crear-coomaraswamy.py').read_text(encoding='utf-8')
    cabeza = re.search(r'</style>(<link rel="stylesheet" href="../../lector\.css.*?)</head>', modelo).group(1)
    pie = re.search(r'</dialog>(<script src="../../biblioteca\.js.*?)<script>\n\{js\}', modelo, re.S).group(1)
    lector = re.search(r'<script src="../../lector\.js[^>]*></script>', modelo).group(0)
    return {'@CABEZA@': cabeza, '@PIE@': pie, '@LECTOR@': lector}


def recortar_figuras():
    destino = SALIDA / 'imagenes'
    destino.mkdir(parents=True, exist_ok=True)
    vigentes = set()
    for n in sorted({f[0] for f in FIGURAS}):
        for r in regiones(n):
            if r['tipo'] != 'figura':
                continue
            x0, y0, x1, y1 = r['caja']
            vigentes.add(r['archivo'])
            orden = ['magick', str(CACHE / 'img' / f'p-{n:03d}.png'), '-fill', 'white']
            for a, b, c, e in BORRAR.get((n, r['indice']), []):
                orden += ['-draw', f'rectangle {a},{b} {c},{e}']
            orden += ['-crop', f'{x1 - x0}x{y1 - y0}+{x0}+{y0}', '+repage', '-bordercolor', 'white', '-border', '12',
                      '-define', 'webp:lossless=true', '-define', 'webp:method=6', str(destino / r['archivo'])]
            if not (destino / r['archivo']).exists() or '--figuras' in sys.argv:
                subprocess.run(orden, check=True)
    for viejo in destino.iterdir():
        if viejo.name not in vigentes:
            viejo.unlink()


def catalogo(datos):
    ruta = RAIZ / 'catalogo.json'
    entrada = {
        'id': LIBRO,
        'title': 'Claves del Yoga. Teoría y práctica',
        'author': 'Danilo Hernández',
        'file': f'textos/{LIBRO}/{PARTES[0][0]}.html',
        'description': 'Manual de la escuela de Satyananda. La teoría: qué es el yoga y sus sendas, el tantra, los koshas, los nadis y los '
                       'chakras. La práctica: asanas paso a paso, salutaciones, bandhas, pranayama y mudras, Yoga Nidra, Antar Mouna, '
                       'Trataka y Ajapa Japa. La Liebre de Marzo (1997; 14.ª reimpresión, 2013). Edición en '
                       f'{len(PARTES)} partes, con voz, {len(FIGURAS)} figuras y glosario. Texto de OCR del escaneo, corregido en parte.',
        'section': SECCION,
        'chapters': [{'id': f'{LIBRO}-{p[0]}', 'title': p[1], 'file': f'textos/{LIBRO}/{p[0]}.html',
                      'pages': [datos[p[0]]['folios'][0], datos[p[0]]['folios'][-1]]} for p in PARTES],
    }
    cat = json.loads(ruta.read_text(encoding='utf-8'))          # se relee justo antes de escribir
    cat['texts'] = [entrada] + [t for t in cat['texts'] if t['id'] != LIBRO]
    ruta.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    if '--ids' in sys.argv:
        for p in PARTES:
            print(f'{LIBRO}-{p[0]}')
        return
    if '--ocr' in sys.argv:
        hacer_ocr()
        return
    if '--volcar' in sys.argv:
        f = int(sys.argv[sys.argv.index('--volcar') + 1]) - DIFERENCIA
        for d in bloques_del_libro().values():
            for b in d['bloques']:
                if b['pag'] == f:
                    print(f"[{b['tipo']}{'.' + b['clase'] if b.get('clase') else ''}] {b['texto']}\n")
            for x in d['notas']:
                if x['pag'] == f:
                    print(f"[nota {x['num']}] {x['texto']}\n")
        return
    datos = bloques_del_libro()
    preparar(datos)
    if '--diferencias' in sys.argv:
        for n, t, a, e, por in DIFERENCIAS:
            print(n, por, repr(t), repr(a), '→', e, sep='\t')
        return
    if '--raras' in sys.argv:
        donde = collections.defaultdict(list)
        for d in datos.values():
            for b in d['bloques'] + [{'tipo': 'p', **x} for x in d['notas']]:
                if b['tipo'] != 'html':
                    for w in re.findall(rf'[{LETRA}]+', b['texto']):
                        donde[w].append(b['pag'])
        malas = en_docker('hunspell -d es_ES -i utf-8 -l', '\n'.join(sorted(donde))).split()
        for w in malas:
            print(len(donde[w]), w, *donde[w][:4])
        return
    if '--resumen' in sys.argv:
        total = [0, 0]
        for p in PARTES:
            d = datos[p[0]]
            ts = [b['texto'] for b in d['bloques'] if b['tipo'] != 'html']
            pal, car = sum(len(t.split()) for t in ts), sum(len(t) for t in ts)
            total = [total[0] + pal, total[1] + car]
            print(f"{p[0]:<34} pp. {p[2]}–{p[3]:<4} {len(ts):>4} bloques {pal:>6} palabras {car:>7} caracteres "
                  f"{sum(b['texto'].startswith('<figure') for b in d['bloques']):>3} figuras {len(d['notas'])} notas")
        print('Total:', total[0], 'palabras,', total[1], 'caracteres,', len(FIGURAS), 'figuras')
        print('\n'.join(AVISOS))
        print('Correcciones sin efecto:', [k for k in [*MANUAL, *((f, a) for f, l in PUNTUALES.items() for a, _ in l)] if k not in USADAS])
        return
    recortar_figuras()
    marcos = marco()
    for i, p in enumerate(PARTES):
        h = construir(i, datos)
        for k, v in marcos.items():
            h = h.replace(k, v)
        (SALIDA / f'{p[0]}.html').write_text(h, encoding='utf-8')
    if '--sin-catalogo' not in sys.argv:
        catalogo(datos)
    print('escritas', len(PARTES), 'partes en', SALIDA)


if __name__ == '__main__':
    main()
