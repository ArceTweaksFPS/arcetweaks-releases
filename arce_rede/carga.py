"""Gera tráfego pesado (download ou upload) por alguns segundos.

Serve para duas coisas ao mesmo tempo:
1. medir a velocidade real da internet (comparar com o plano contratado);
2. ver quanto o ping piora com a rede cheia — o "bufferbloat", maior
   causa de lag em jogo quando alguém da casa usa a internet.
"""

from __future__ import annotations

import threading
import time
import urllib.request

URL_DOWNLOAD = "https://speed.cloudflare.com/__down?bytes=200000000"
URL_UPLOAD = "https://speed.cloudflare.com/__up"
_BLOCO_UPLOAD = b"\0" * (2 * 1024 * 1024)


def _baixar(fim: float, contador: list, trava: threading.Lock):
    while time.monotonic() < fim:
        try:
            with urllib.request.urlopen(URL_DOWNLOAD, timeout=10) as r:
                while time.monotonic() < fim:
                    bloco = r.read(64 * 1024)
                    if not bloco:
                        break
                    with trava:
                        contador[0] += len(bloco)
        except OSError:
            time.sleep(0.5)


def _enviar(fim: float, contador: list, trava: threading.Lock):
    while time.monotonic() < fim:
        try:
            req = urllib.request.Request(URL_UPLOAD, data=_BLOCO_UPLOAD, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                r.read()
            with trava:
                contador[0] += len(_BLOCO_UPLOAD)
        except OSError:
            time.sleep(0.5)


def gerar_carga(direcao: str, segundos: float, conexoes: int = 6) -> dict:
    """Roda a carga em segundo plano. Retorna um objeto com .join() que dá os Mbps."""
    alvo = _baixar if direcao == "download" else _enviar
    contador, trava = [0], threading.Lock()
    inicio = time.monotonic()
    fim = inicio + segundos
    threads = [threading.Thread(target=alvo, args=(fim, contador, trava), daemon=True)
               for _ in range(conexoes)]
    for t in threads:
        t.start()

    def terminar() -> float:
        for t in threads:
            t.join(timeout=20)
        duracao = max(time.monotonic() - inicio, 0.001)
        return round(contador[0] * 8 / duracao / 1_000_000, 1)

    return {"terminar": terminar}
