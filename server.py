#!/usr/bin/env python3
"""Servidor local del lector de Yoga. Sólo escucha en 127.0.0.1 y sólo usa la biblioteca estándar.

Publica el catálogo, los HTML registrados en catalogo.json y los audios
preparados (audio/<id>/*.mp3 y manifest.json) generados con scripts/generar-audios.py.
"""
from __future__ import annotations
import argparse, json, logging, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
VERSION = 1
SERVICIO = 'lector-yoga'  # distinto del de Folklore («lector-local», puerto 8765): ninguno detiene al otro
PUERTO = 8775
STATIC = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/index.html': ('index.html', 'text/html; charset=utf-8'),
    '/lector.js': ('lector.js', 'text/javascript; charset=utf-8'),
    '/lector.css': ('lector.css', 'text/css; charset=utf-8'),
    '/biblioteca.js': ('biblioteca.js', 'text/javascript; charset=utf-8'),
    '/biblioteca.css': ('biblioteca.css', 'text/css; charset=utf-8'),
    '/paleta.css': ('paleta.css', 'text/css; charset=utf-8'),
    '/yantra.webp': ('yantra.webp', 'image/webp'),
    '/logo.svg': ('logo.svg', 'image/svg+xml'),
    '/fuentes/eczar-latin.woff2': ('fuentes/eczar-latin.woff2', 'font/woff2'),
    '/fuentes/eczar-latin-ext.woff2': ('fuentes/eczar-latin-ext.woff2', 'font/woff2'),
    '/sw.js': ('sw.js', 'text/javascript; charset=utf-8'),
    '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'),
    '/icon-192.png': ('icon-192.png', 'image/png'),
    '/icon-512.png': ('icon-512.png', 'image/png'),
    '/catalogo.json': ('catalogo.json', 'application/json; charset=utf-8'),
}
IMAGE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
AUDIO_TYPES = {'.json': 'application/json; charset=utf-8', '.mp3': 'audio/mpeg'}


def catalog_files():
    files = dict(STATIC)
    try:
        catalog = json.loads((ROOT / 'catalogo.json').read_text())
        entries = catalog['texts'] + catalog.get('pending', [])
        for text in entries:
            entries.extend(text.get('chapters', []))
            for key, suffix, mime in [('file', '.html', 'text/html; charset=utf-8')]:
                name = text.get(key)
                if not isinstance(name, str):
                    continue
                target = (ROOT / name).resolve()
                if target.is_relative_to(ROOT) and target.suffix.lower() == suffix and target.is_file():
                    files['/' + name] = (name, mime)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return files


class Handler(BaseHTTPRequestHandler):
    server_version = 'LectorYoga/1.0'

    def reply(self, code, data, content_type='application/json; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-cache' if content_type.startswith(('application/json', 'text/')) else 'private, max-age=3600')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def json(self, code, value):
        self.reply(code, json.dumps(value, ensure_ascii=False).encode())

    def local_request(self):
        port = self.server.server_port
        hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}
        origin = self.headers.get('Origin')
        return self.headers.get('Host') in hosts and (origin is None or origin in {f'http://{h}' for h in hosts})

    def do_GET(self):
        if not self.local_request():
            return self.json(403, {'error': 'Acceso local únicamente.'})
        path = unquote(urlsplit(self.path).path)
        if path == '/api/status':
            return self.json(200, {'service': SERVICIO, 'ready': True, 'version': VERSION})
        partes = path.split('/')
        if len(partes) == 5 and partes[1] == 'textos' and partes[3] == 'imagenes':  # /textos/<libro>/imagenes/<archivo>
            target = (ROOT / path.lstrip('/')).resolve()
            if target.is_relative_to((ROOT / 'textos').resolve()) and target.is_file() and target.suffix.lower() in IMAGE_TYPES:
                return self.reply(200, target.read_bytes(), IMAGE_TYPES[target.suffix.lower()])
            return self.json(404, {'error': 'Imagen no encontrada.'})
        if path.startswith('/audio/'):
            target = (ROOT / path.lstrip('/')).resolve()
            if target.is_relative_to((ROOT / 'audio').resolve()) and target.is_file() and target.suffix in AUDIO_TYPES:
                return self.reply(200, target.read_bytes(), AUDIO_TYPES[target.suffix])
            return self.json(404, {'error': 'Audio no encontrado.'})
        files = catalog_files()
        if path not in files:
            return self.json(404, {'error': 'Archivo no encontrado.'})
        name, mime = files[path]
        return self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if not self.local_request():
            return self.json(403, {'error': 'Acceso local únicamente.'})
        if urlsplit(self.path).path == '/api/shutdown':
            if self.headers.get('Content-Type') != 'application/json':
                return self.json(400, {'error': 'Solicitud inválida.'})
            self.json(200, {'stopping': True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        return self.json(404, {'error': 'Ruta no encontrada.'})

    def log_message(self, fmt, *args):
        logging.info('%s %s', self.address_string(), fmt % args)


def stop_running(port):
    """Cierra los lectores de Yoga en marcha (este puerto u otros) y espera a que el puerto quede libre."""
    import os, re, signal
    me = os.getpid()
    pids = set()
    # Servidores lanzados en segundo plano desde esta carpeta (cualquier puerto)
    found = subprocess.run(['pgrep', '-f', re.escape(str(ROOT / 'server.py')) + ' --port'], capture_output=True, text=True).stdout.split()
    pids.update(int(p) for p in found if p.isdigit() and int(p) != me)
    # Lo que escuche en el puerto, si es un lector
    try:
        with urlopen(f'http://127.0.0.1:{port}/api/status', timeout=2) as response:
            if json.load(response).get('service') == SERVICIO:
                out = subprocess.run(['lsof', '-ti', f'tcp:{port}', '-sTCP:LISTEN'], capture_output=True, text=True).stdout.split()
                pids.update(int(p) for p in out if p.isdigit() and int(p) != me)
    except (OSError, ValueError):
        pass
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    for _ in range(40):
        alive = [p for p in pids if _alive(p)]
        if not alive:
            break
        time.sleep(.1)
    for pid in pids:
        if _alive(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    time.sleep(.2)


def _alive(pid):
    import os
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Lector local')
    parser.add_argument('--port', type=int, default=PUERTO)
    parser.add_argument('--open', action='store_true')
    parser.add_argument('--background', action='store_true')
    parser.add_argument('--stop', action='store_true')
    parser.add_argument('--restart', action='store_true', help='mata el lector de Yoga en marcha y lo levanta de nuevo en el mismo puerto')
    args = parser.parse_args()
    url = f'http://127.0.0.1:{args.port}/'
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    if args.stop:
        try:
            with urlopen(url + 'api/status', timeout=4) as response:
                if json.load(response).get('service') != SERVICIO:
                    raise SystemExit(f'En el puerto {args.port} hay otro programa, no el lector de Yoga: no se detuvo nada.')
            request = Request(url + 'api/shutdown', data=b'{}', headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=5) as response:
                response.read()
            print('Lector detenido.')
        except (OSError, ValueError, AttributeError):
            print('El lector ya estaba cerrado.')
        raise SystemExit(0)
    if args.restart:
        stop_running(args.port)
    try:
        with urlopen(url + 'api/status', timeout=4) as response:
            existing = json.load(response)
        if existing.get('service') == SERVICIO:
            if existing.get('version', 0) < VERSION:
                raise SystemExit('Cerrá el lector anterior (Detener lector.command) y volvé a abrir «Iniciar lector.command».')
            if args.open:
                webbrowser.open(url)
            print('El lector ya está abierto: ' + url)
            raise SystemExit(0)
    except (OSError, ValueError):
        pass
    if args.background:
        log_dir = ROOT / '.revision'
        log_dir.mkdir(exist_ok=True)
        with (log_dir / 'lector-server.log').open('ab') as log:
            process = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(args.port)], cwd=ROOT,
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True, close_fds=True)
        for _ in range(60):
            if process.poll() is not None:
                raise SystemExit('El lector no pudo iniciar. Revisá .revision/lector-server.log')
            try:
                with urlopen(url + 'api/status', timeout=4) as response:
                    status = json.load(response)
                if status.get('ready') and status.get('version') == VERSION:
                    if args.open:
                        webbrowser.open(url)
                    print('Lector listo en segundo plano: ' + url + '\nPodés cerrar Terminal. Para terminar, abrí «Detener lector.command».')
                    raise SystemExit(0)
            except (OSError, ValueError):
                pass
            time.sleep(.25)
        raise SystemExit('El lector todavía está iniciando. Revisá .revision/lector-server.log')
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    except OSError:
        raise SystemExit(f'El puerto {args.port} está ocupado. Probá: python3 server.py --port 8776 --open')
    print('Lector listo: ' + url + '\nPara cerrarlo, presioná Control+C en esta ventana.', flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nLector cerrado.')
    finally:
        server.server_close()
