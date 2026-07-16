#!/usr/bin/env python3
"""
citas_api.py - API REST minima sobre citas.csv / resultados.csv
Sistema de Confirmacion de Citas - CUY5132

Endpoints:
  GET /citas                -> lista todas las citas
  GET /citas/<anexo>        -> cita puntual + ultimo resultado (si existe)
  GET /resultados           -> lista todos los resultados registrados
  GET /health               -> status simple
"""
import csv
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CITAS_CSV = "/var/lib/asterisk/agi-bin/citas.csv"
RESULTADOS_CSV = "/var/lib/asterisk/agi-bin/resultados.csv"
PORT = 8081


def leer_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def ultimo_resultado(anexo, resultados):
    filas = [r for r in resultados if r.get("anexo") == str(anexo)]
    return filas[-1] if filas else None


class Handler(BaseHTTPRequestHandler):
    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.rstrip("/")

        if path == "/health":
            return self._json(200, {"status": "ok"})

        if path == "/citas":
            return self._json(200, leer_csv(CITAS_CSV))

        if path == "/resultados":
            return self._json(200, leer_csv(RESULTADOS_CSV))

        m = re.fullmatch(r"/citas/(\d+)", path)
        if m:
            anexo = m.group(1)
            citas = leer_csv(CITAS_CSV)
            cita = next((c for c in citas if c.get("anexo") == anexo), None)
            if cita is None:
                return self._json(404, {"error": "cita no encontrada", "anexo": anexo})
            resultados = leer_csv(RESULTADOS_CSV)
            cita_resp = dict(cita)
            cita_resp["ultimo_resultado"] = ultimo_resultado(anexo, resultados)
            return self._json(200, cita_resp)

        return self._json(404, {"error": "ruta no encontrada", "path": self.path})

    def log_message(self, fmt, *args):
        pass  # silenciar el log por defecto de BaseHTTPRequestHandler


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"citas_api escuchando en 0.0.0.0:{PORT}")
    server.serve_forever()
