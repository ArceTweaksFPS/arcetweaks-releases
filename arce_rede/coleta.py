"""Coleta de dados da rede local — só LEITURA, nada é alterado.

Cada função tem duas partes: a que executa o comando do sistema e a que
interpreta a saída (parse_*). As de interpretação são testadas com saídas
reais de Windows em português e inglês (ver tests/).
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import statistics
import subprocess
import sys
import unicodedata

WINDOWS = sys.platform == "win32"
_SEM_JANELA = 0x08000000 if WINDOWS else 0  # CREATE_NO_WINDOW: não pisca console na interface


def _rodar(cmd: list[str], timeout: float = 60, codificacao: str | None = None) -> str:
    if codificacao is None:
        codificacao = "oem" if WINDOWS else "utf-8"
    try:
        r = subprocess.run(
            cmd, capture_output=True, timeout=timeout,
            creationflags=_SEM_JANELA,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.decode(codificacao, errors="replace")


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    ).lower().strip()


# ---------------------------------------------------------------- ping

# Só linhas de resposta têm TTL — evita pegar "Mínimo = 1ms" do resumo do Windows.
_RE_TEMPO = re.compile(r"[=<]\s*(\d+(?:[.,]\d+)?)\s*ms", re.I)


def parse_ping(saida: str) -> list[float]:
    tempos = []
    for linha in saida.splitlines():
        if "ttl" not in linha.lower():
            continue
        m = _RE_TEMPO.search(linha)
        if m:
            valor = float(m.group(1).replace(",", "."))
            if "<" in linha[m.start(): m.start() + 2]:
                valor = 0.5  # Windows mostra "<1ms"
            tempos.append(valor)
    return tempos


def ping(host: str, quantidade: int = 15) -> dict:
    if WINDOWS:
        cmd = ["ping", "-n", str(quantidade), "-w", "1000", host]
    else:
        cmd = ["ping", "-c", str(quantidade), "-i", "0.5", "-W", "1", host]
    tempos = parse_ping(_rodar(cmd, timeout=quantidade * 2 + 10))
    return resumir_ping(host, tempos, quantidade)


def resumir_ping(host: str, tempos: list[float], enviados: int) -> dict:
    perda = round(100 * (enviados - len(tempos)) / enviados, 1) if enviados else 100.0
    if not tempos:
        return {"host": host, "mediana_ms": None, "jitter_ms": None,
                "pior_ms": None, "perda_pct": perda, "amostras": 0}
    # Jitter = variação média entre respostas seguidas (o que causa "engasgo" no jogo)
    difs = [abs(a - b) for a, b in zip(tempos, tempos[1:])]
    return {
        "host": host,
        "mediana_ms": round(statistics.median(tempos), 1),
        "jitter_ms": round(statistics.mean(difs), 1) if difs else 0.0,
        "pior_ms": round(max(tempos), 1),
        "perda_pct": perda,
        "amostras": len(tempos),
    }


# ---------------------------------------------------------------- rota (traceroute)

_RE_IPV4 = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def parse_traceroute(saida: str) -> list[str | None]:
    """Lista de IPs por salto (None = salto não respondeu)."""
    saltos: list[str | None] = []
    for linha in saida.splitlines():
        m = re.match(r"\s*(\d+)\s+(.*)", linha)
        if not m:
            continue
        numero = int(m.group(1))
        if numero != len(saltos) + 1:
            continue
        ip = _RE_IPV4.search(m.group(2))
        saltos.append(ip.group(1) if ip else None)
    return saltos


def rota(destino: str = "1.1.1.1", max_saltos: int = 8) -> list[str | None]:
    if WINDOWS:
        cmd = ["tracert", "-d", "-h", str(max_saltos), "-w", "800", destino]
    else:
        cmd = ["traceroute", "-n", "-m", str(max_saltos), "-w", "1", "-q", "1", destino]
    return parse_traceroute(_rodar(cmd, timeout=max_saltos * 6 + 10))


_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def tipo_ip(ip: str | None) -> str:
    """'casa' (rede privada), 'provedor' (CGNAT/pública) ou 'desconhecido'."""
    if not ip:
        return "desconhecido"
    endereco = ipaddress.ip_address(ip)
    if endereco in _CGNAT:
        return "provedor"
    return "casa" if endereco.is_private else "provedor"


def separar_trechos(saltos: list[str | None]) -> dict:
    """Divide a rota em equipamentos da casa e o primeiro equipamento do provedor."""
    casa: list[str] = []
    salto_provedor = None
    for ip in saltos:
        if ip is None:
            continue
        if tipo_ip(ip) == "casa" and salto_provedor is None:
            casa.append(ip)
        elif tipo_ip(ip) == "provedor":
            salto_provedor = ip
            break
    # Dois roteadores 192.168.x.x seguidos = NAT duplo (modem da operadora + roteador próprio)
    nat_duplo = sum(1 for ip in casa if ip.startswith("192.168.")) >= 2
    return {"saltos_casa": casa, "salto_provedor": salto_provedor, "nat_duplo": nat_duplo}


# ---------------------------------------------------------------- placa de rede

_PS_REDE = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$r = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue |
     Sort-Object RouteMetric, InterfaceMetric | Select-Object -First 1
if (-not $r) { '{}' ; exit }
$a = Get-NetAdapter -InterfaceIndex $r.ifIndex
$adv = Get-NetAdapterAdvancedProperty -Name $a.Name -ErrorAction SilentlyContinue |
       Select-Object DisplayName, DisplayValue
$dns = (Get-DnsClientServerAddress -InterfaceIndex $r.ifIndex -AddressFamily IPv4).ServerAddresses
[pscustomobject]@{
  gateway        = $r.NextHop
  adaptador      = $a.Name
  descricao      = $a.InterfaceDescription
  velocidade_bps = $a.ReceiveLinkSpeed
  tipo_midia     = $a.PhysicalMediaType
  driver_versao  = $a.DriverVersion
  driver_data    = $a.DriverDate
  dns            = @($dns)
  avancado       = @($adv)
} | ConvertTo-Json -Depth 4
"""


def parse_info_windows(saida_json: str) -> dict:
    try:
        d = json.loads(saida_json or "{}")
    except json.JSONDecodeError:
        return {}
    if not d:
        return {}
    midia = str(d.get("tipo_midia") or "")
    return {
        "gateway": d.get("gateway"),
        "adaptador": d.get("adaptador"),
        "descricao": d.get("descricao"),
        "conexao": "wifi" if "802.11" in midia else "cabo",
        "velocidade_link_mbps": round((d.get("velocidade_bps") or 0) / 1_000_000) or None,
        "driver_versao": d.get("driver_versao"),
        "dns_atuais": [ip for ip in (d.get("dns") or []) if ip],
        "avancado": {
            str(p.get("DisplayName")): str(p.get("DisplayValue"))
            for p in (d.get("avancado") or []) if p and p.get("DisplayName")
        },
    }


def _info_linux() -> dict:
    saida = _rodar(["ip", "route", "show", "default"])
    m = re.search(r"default via (\S+) dev (\S+)", saida)
    if not m:
        return {}
    gateway, dev = m.groups()
    velocidade = None
    try:
        with open(f"/sys/class/net/{dev}/speed") as f:
            velocidade = int(f.read().strip()) or None
    except (OSError, ValueError):
        pass
    dns = []
    try:
        with open("/etc/resolv.conf") as f:
            dns = re.findall(r"^nameserver\s+(\d+\.\d+\.\d+\.\d+)", f.read(), re.M)
    except OSError:
        pass
    return {
        "gateway": gateway, "adaptador": dev, "descricao": dev,
        "conexao": "wifi" if os.path.isdir(f"/sys/class/net/{dev}/wireless") else "cabo",
        "velocidade_link_mbps": velocidade, "driver_versao": None,
        "dns_atuais": dns, "avancado": {},
    }


def info_rede() -> dict:
    if WINDOWS:
        saida = _rodar(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_REDE],
                       codificacao="utf-8")
        info = parse_info_windows(saida)
    else:
        info = _info_linux()
    if info.get("conexao") == "wifi" and WINDOWS:
        info["wifi"] = parse_netsh_wlan(_rodar(["netsh", "wlan", "show", "interfaces"]))
    return info


# ---------------------------------------------------------------- Wi-Fi

# Chaves do "netsh wlan show interfaces" em inglês e português (sem acento).
_CHAVES_WLAN = [
    ("ssid", "ssid"),
    ("radio type", "padrao"), ("tipo de radio", "padrao"),
    ("band", "banda"), ("banda", "banda"),
    ("channel", "canal"), ("canal", "canal"),
    ("receive rate", "rx_mbps"), ("taxa de rece", "rx_mbps"),
    ("transmit rate", "tx_mbps"), ("taxa de trans", "tx_mbps"),
    ("signal", "sinal_pct"), ("sinal", "sinal_pct"),
]


def parse_netsh_wlan(saida: str) -> dict:
    wifi: dict = {}
    for linha in saida.splitlines():
        if ":" not in linha:
            continue
        chave, _, valor = linha.partition(":")
        chave, valor = _sem_acento(chave), valor.strip()
        for prefixo, campo in _CHAVES_WLAN:
            if chave == prefixo or (chave.startswith(prefixo) and prefixo != "ssid"):
                if campo not in wifi:
                    wifi[campo] = valor
                break
    for campo in ("canal", "rx_mbps", "tx_mbps", "sinal_pct"):
        if campo in wifi:
            m = re.search(r"\d+(?:[.,]\d+)?", wifi[campo])
            wifi[campo] = float(m.group().replace(",", ".")) if m else None
    if wifi.get("canal") is not None:
        wifi["canal"] = int(wifi["canal"])
    banda = wifi.get("banda", "")
    if "6" in banda[:2]:
        wifi["banda_ghz"] = 6.0
    elif "5" in banda[:2]:
        wifi["banda_ghz"] = 5.0
    elif "2" in banda[:2]:
        wifi["banda_ghz"] = 2.4
    elif wifi.get("canal"):
        wifi["banda_ghz"] = 2.4 if wifi["canal"] <= 14 else 5.0
    return wifi
