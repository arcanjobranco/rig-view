#!/usr/bin/env python3
"""Agente rig-view: somente leitura.

Lê as placas com nvidia-smi e o hashrate na API pública da Kryptex e
envia um resumo a cada 60 s para o servidor rig-view. Não altera
overclock, não reinicia minerador, não conecta em pool, não pede senha.
"""
import argparse, json, subprocess, time, urllib.request

SERVIDOR_PADRAO = "https://rig-view.exemplo.invalid"  # definido no teste
MOEDAS = {"prl": "TH/s", "xmr": "kH/s"}


def placas():
    saida = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,temperature.gpu,power.draw,fan.speed",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=15).stdout
    lista = []
    for linha in saida.strip().splitlines():
        nome, temp, watts, fan = [p.strip() for p in linha.split(",")]
        lista.append({"nome": nome, "temp": float(temp),
                      "watts": float(watts), "fan": float(fan)})
    return lista


def kryptex(usuario):
    resultado = {}
    for moeda in MOEDAS:
        url = f"https://pool.kryptex.com/{moeda}/api/v3/miner/workers/{usuario}"
        req = urllib.request.Request(url, headers={"User-Agent": "rig-view-agent/0.1"})
        with urllib.request.urlopen(req, timeout=15) as r:
            workers = json.load(r)["results"]
        div = 1e12 if moeda == "prl" else 1e3
        resultado[moeda] = {
            "hashrate30m": sum(float(w["avg_hashrate_30m"]) for w in workers) / div,
            "hashrate24h": sum(float(w["avg_hashrate_24h"]) for w in workers) / div,
            "unidade": MOEDAS[moeda],
            "online": any(w["status"] == "online" for w in workers),
            "shares": [sum(int(w.get(k) or 0) for w in workers)
                       for k in ("valid", "stale", "invalid")],
        }
    return resultado


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conta", required=True, help="código da conta no rig-view")
    ap.add_argument("--kryptex", required=True, help="nome de conta na Kryptex")
    ap.add_argument("--servidor", default=SERVIDOR_PADRAO)
    args = ap.parse_args()
    while True:
        try:
            resumo = {"conta": args.conta, "quando": int(time.time()),
                      "placas": placas(), "kryptex": kryptex(args.kryptex)}
            req = urllib.request.Request(
                args.servidor.rstrip("/") + "/api/resumo",
                data=json.dumps(resumo).encode(),
                headers={"Content-Type": "application/json",
                         "User-Agent": "rig-view-agent/0.1"})
            urllib.request.urlopen(req, timeout=15).read()
        except Exception as e:  # rig segue minerando; tenta no próximo ciclo
            print("rig-view:", e, flush=True)
        time.sleep(60)


if __name__ == "__main__":
    main()
