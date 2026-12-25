#!/usr/bin/env python3
"""Servidor rig-view (protótipo): recebe resumos dos agentes e serve o app.

Sem dependências além da biblioteca padrão. Estado em memória + arquivo
JSON ao lado, suficiente para o teste com poucas rigs.
"""
import json, os, secrets, string, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ARQUIVO = os.path.join(os.path.dirname(__file__), "dados.json")
APP = os.path.join(os.path.dirname(__file__), "..", "app", "index.html")
try:
    DADOS = json.load(open(ARQUIVO))
except Exception:
    DADOS = {}


def salvar():
    json.dump(DADOS, open(ARQUIVO, "w"))


class Handler(BaseHTTPRequestHandler):
    def responder(self, corpo, tipo="application/json"):
        if isinstance(corpo, (dict, list)):
            corpo = json.dumps(corpo).encode()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        caminho = urlparse(self.path).path
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if caminho == "/api/conta":
            kryptex = str(corpo.get("kryptex", "")).strip()
            if not kryptex:
                return self.responder({"erro": "informe o usuário da Kryptex"})
            alfabeto = string.ascii_lowercase + string.digits
            codigo = "rv-" + "".join(secrets.choice(alfabeto) for _ in range(10))
            DADOS[codigo] = {"kryptex": kryptex, "historico": []}
            salvar()
            return self.responder({"conta": codigo, "kryptex": kryptex})
        if caminho != "/api/resumo":
            return self.send_error(404)
        resumo = corpo
        conta = resumo.pop("conta")
        historico = DADOS.setdefault(conta, {"historico": []})["historico"]
        historico.append(resumo)
        del historico[:-1440]  # 24 h de pontos de 1 min
        DADOS[conta]["ultimo"] = resumo
        salvar()
        self.responder({"ok": True})

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/status":
            conta = parse_qs(url.query).get("conta", [""])[0]
            registro = DADOS.get(conta)
            if not registro or "ultimo" not in registro:
                if registro:
                    return self.responder({"erro": "conta criada, aguardando o agente enviar os primeiros dados"})

                return self.responder({"erro": "sem dados para esta conta"})
            return self.responder({"ultimo": registro["ultimo"],
                                   "idadeSeg": int(time.time()) - registro["ultimo"]["quando"]})
        if url.path in ("/", "/index.html"):
            return self.responder(open(APP, "rb").read(), "text/html; charset=utf-8")
        self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", "8090"))
    print(f"rig-view em http://0.0.0.0:{porta}")
    ThreadingHTTPServer(("0.0.0.0", porta), Handler).serve_forever()
