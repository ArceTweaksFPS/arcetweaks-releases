"""Teste de velocidade de servidores DNS.

Monta a consulta DNS na mão (UDP, porta 53) para medir o tempo exato de
resposta de cada servidor, sem depender do cache do Windows nem de
comandos do sistema. Funciona igual em Windows, Linux e Android.
"""

from __future__ import annotations

import random
import socket
import statistics
import struct
import time

# Servidores públicos comparados com o DNS atual do usuário.
DNS_PUBLICOS = {
    "Cloudflare": "1.1.1.1",
    "Google": "8.8.8.8",
    "Quad9": "9.9.9.9",
    "OpenDNS": "208.67.222.222",
}

# Domínios usados por jogos, lojas e voz — o que o jogador realmente resolve.
DOMINIOS_TESTE = [
    "steampowered.com",
    "riotgames.com",
    "epicgames.com",
    "battle.net",
    "ea.com",
    "xboxlive.com",
    "playstation.net",
    "discord.com",
    "youtube.com",
    "google.com",
]


def montar_consulta(dominio: str, id_transacao: int) -> bytes:
    """Pacote DNS de consulta tipo A, com recursão pedida."""
    cabecalho = struct.pack(">HHHHHH", id_transacao, 0x0100, 1, 0, 0, 0)
    nome = b"".join(
        bytes([len(parte)]) + parte.encode("idna")
        for parte in dominio.strip(".").split(".")
    ) + b"\x00"
    return cabecalho + nome + struct.pack(">HH", 1, 1)


def consultar(servidor: str, dominio: str, timeout: float = 2.0) -> float | None:
    """Tempo de resposta em ms, ou None se não respondeu / deu erro."""
    id_transacao = random.randint(0, 0xFFFF)
    pacote = montar_consulta(dominio, id_transacao)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            inicio = time.perf_counter()
            s.sendto(pacote, (servidor, 53))
            while True:
                dados, _ = s.recvfrom(4096)
                if len(dados) >= 12 and struct.unpack(">H", dados[:2])[0] == id_transacao:
                    break
            ms = (time.perf_counter() - inicio) * 1000
    except OSError:  # timeout, rede inacessível, etc.
        return None
    rcode = dados[3] & 0x0F
    # 0 = ok, 3 = domínio não existe (ainda é uma resposta válida e rápida)
    return ms if rcode in (0, 3) else None


def medir_servidor(servidor: str, dominios=DOMINIOS_TESTE, repeticoes: int = 3) -> dict:
    """Mede um servidor. A 1ª consulta de cada domínio é 'fria' (o servidor
    pode precisar buscar na internet); as seguintes são 'quentes' (cache)."""
    frias, quentes, falhas, total = [], [], 0, 0
    for dominio in dominios:
        for i in range(repeticoes):
            total += 1
            ms = consultar(servidor, dominio)
            if ms is None:
                falhas += 1
            elif i == 0:
                frias.append(ms)
            else:
                quentes.append(ms)
    todas = frias + quentes
    return {
        "servidor": servidor,
        "mediana_ms": round(statistics.median(todas), 1) if todas else None,
        "mediana_fria_ms": round(statistics.median(frias), 1) if frias else None,
        "mediana_quente_ms": round(statistics.median(quentes), 1) if quentes else None,
        "falhas_pct": round(100 * falhas / total, 1) if total else 100.0,
    }


def comparar(dns_atuais: list[str], publicos: dict[str, str] = DNS_PUBLICOS) -> list[dict]:
    """Mede o DNS atual e os públicos. Retorna lista ordenada do melhor ao pior."""
    candidatos: dict[str, str] = {}
    for i, ip in enumerate(dns_atuais):
        candidatos[ip] = "Atual" if i == 0 else f"Atual {i + 1}"
    for nome, ip in publicos.items():
        candidatos.setdefault(ip, nome)

    resultados = []
    for ip, nome in candidatos.items():
        r = medir_servidor(ip)
        r["nome"] = nome
        r["atual"] = nome.startswith("Atual")
        resultados.append(r)
    return ordenar(resultados)


def ordenar(resultados: list[dict]) -> list[dict]:
    """Servidores instáveis (>10% de falhas) vão para o fim da lista."""
    def chave(r):
        instavel = r["falhas_pct"] > 10 or r["mediana_ms"] is None
        return (instavel, r["mediana_ms"] if r["mediana_ms"] is not None else 1e9)
    return sorted(resultados, key=chave)
