"""Transforma as medições em diagnóstico: onde está o gargalo e o que fazer.

Não acessa rede nem sistema — só regras. Por isso é 100% testável e a
mesma lógica serve no Windows, no Android ou num servidor.

IDIOMA: a análise NÃO gera frases. Cada achado é um CÓDIGO + números
(ex.: {"codigo": "wifi_sinal_fraco", "params": {"sinal": 40}}). O texto é
montado só na hora de mostrar (textos.py), no idioma atual do app. Assim,
se o usuário trocar o idioma, o mesmo diagnóstico é reexibido traduzido,
sem medir de novo.

Ideia central: medir a latência TRECHO POR TRECHO.
    PC ──► roteador ──► 1º equipamento do provedor ──► internet
    Se piora já no trecho PC→roteador, o problema é na casa.
    Se só piora depois do roteador, é o provedor.
    Se piora quando a rede está cheia, é fila (bufferbloat) — corrigível em casa.
"""

from __future__ import annotations

# Limites (ms / %). Ajustáveis depois com dados reais dos clientes.
LIMITES = {
    "roteador_cabo_mediana": 2.0,
    "roteador_cabo_jitter": 2.0,
    "roteador_wifi_mediana": 8.0,
    "roteador_wifi_jitter": 5.0,
    "provedor_acrescimo": 20.0,    # ms a mais do roteador até o provedor
    "internet_jitter": 10.0,
    "perda": 1.0,
    "dns_diferenca_relevante": 5.0,
}

AREAS_CASA = {"cabo", "placa", "wifi", "roteador", "bufferbloat"}
AREAS_PROVEDOR = {"provedor"}

# Nomes/valores das propriedades da placa aparecem no idioma do driver (EN/PT/ES).
_LIGADO = ("enabled", "habilitado", "ativado", "activado", "ligado", "on")
_ECONOMIA = ("energy efficient", "eficiente em energia", "eficiencia energetica",
             "eficiencia energética", "green ethernet", "power saving",
             "economia de energia", "ahorro de energia", "ahorro de energía", "eee")


def _achado(nivel: str, area: str, codigo: str, **params) -> dict:
    return {"nivel": nivel, "area": area, "codigo": codigo, "params": params}


def nota_bufferbloat(acrescimo_ms: float | None) -> str | None:
    """Mesma escala usada pelos testes de bufferbloat mais conhecidos."""
    if acrescimo_ms is None:
        return None
    for limite, nota in ((5, "A"), (30, "B"), (60, "C"), (200, "D")):
        if acrescimo_ms < limite:
            return nota
    return "F"


# ------------------------------------------------------------------ regras

def analisar_cabo(info: dict, plano: float | None) -> list[dict]:
    if info.get("conexao") != "cabo":
        return []
    link = info.get("velocidade_link_mbps")
    achados = []
    if link and link < 1000 and plano and link < plano * 0.95:
        achados.append(_achado("problema", "cabo", "cabo_limita_plano", link=link, plano=plano))
    elif link and link < 1000 and not plano:
        achados.append(_achado("atencao", "cabo", "cabo_lento", link=link))
    elif link and link >= 1000:
        achados.append(_achado("ok", "cabo", "cabo_ok", link=link))

    for nome, valor in info.get("avancado", {}).items():
        n = nome.lower()
        if ("speed" in n or "velocidad" in n) and "duplex" in n and "auto" not in valor.lower():
            achados.append(_achado("atencao", "placa", "placa_duplex_fixo", valor=valor))
    return achados


def analisar_placa(info: dict) -> list[dict]:
    achados = []
    for nome, valor in info.get("avancado", {}).items():
        n = nome.lower().replace("-", " ")
        if any(k in n for k in _ECONOMIA) and valor.lower().startswith(_LIGADO):
            achados.append(_achado("atencao", "placa", "placa_economia", nome=nome))
    return achados


def analisar_wifi(info: dict, plano: float | None) -> list[dict]:
    if info.get("conexao") != "wifi":
        return []
    w = info.get("wifi") or {}
    achados = [_achado("atencao", "wifi", "wifi_em_uso")]
    if w.get("banda_ghz") == 2.4:
        achados.append(_achado("problema", "wifi", "wifi_24ghz"))
    sinal = w.get("sinal_pct")
    if sinal is not None and sinal < 50:
        achados.append(_achado("problema", "wifi", "wifi_sinal_fraco", sinal=sinal))
    elif sinal is not None and sinal < 70:
        achados.append(_achado("atencao", "wifi", "wifi_sinal_medio", sinal=sinal))
    taxas = [t for t in (w.get("rx_mbps"), w.get("tx_mbps")) if t]
    if plano and taxas:
        real = min(taxas) * 0.6  # na prática o Wi-Fi entrega ~60% da taxa de conexão
        if real < plano * 0.9:
            achados.append(_achado("atencao", "wifi", "wifi_nao_acompanha",
                                   plano=plano, taxa=min(taxas), real=round(real)))
    return achados


def analisar_roteador(info: dict, ping_ocioso: dict) -> list[dict]:
    r = ping_ocioso.get("roteador") or {}
    if r.get("mediana_ms") is None:
        return [_achado("atencao", "roteador", "roteador_sem_resposta")]
    wifi = info.get("conexao") == "wifi"
    lim_med = LIMITES["roteador_wifi_mediana" if wifi else "roteador_cabo_mediana"]
    lim_jit = LIMITES["roteador_wifi_jitter" if wifi else "roteador_cabo_jitter"]
    if (r["mediana_ms"] > lim_med or r["jitter_ms"] > lim_jit
            or r["perda_pct"] > LIMITES["perda"]):
        return [_achado("problema", "wifi" if wifi else "roteador",
                        "casa_lenta_wifi" if wifi else "casa_lenta_cabo",
                        mediana=r["mediana_ms"], jitter=r["jitter_ms"],
                        perda=r["perda_pct"], limite=lim_med)]
    return [_achado("ok", "roteador", "roteador_ok", mediana=r["mediana_ms"])]


def analisar_provedor(ping_ocioso: dict) -> list[dict]:
    rot = ping_ocioso.get("roteador") or {}
    prov = ping_ocioso.get("provedor") or {}
    net = ping_ocioso.get("internet") or {}
    achados = []
    base = rot.get("mediana_ms") or 0

    if prov.get("mediana_ms") is not None:
        acrescimo = prov["mediana_ms"] - base
        if acrescimo > LIMITES["provedor_acrescimo"]:
            achados.append(_achado("atencao", "provedor", "provedor_acesso_lento",
                                   acrescimo=round(acrescimo)))

    if net.get("mediana_ms") is not None:
        # Só culpa a operadora se a casa estiver limpa (senão o problema vem de dentro)
        casa_ok = (rot.get("perda_pct", 0) <= LIMITES["perda"]
                   and (rot.get("jitter_ms") or 0) <= LIMITES["roteador_wifi_jitter"])
        if net["perda_pct"] > LIMITES["perda"] and casa_ok:
            achados.append(_achado("problema", "provedor", "provedor_perda", perda=net["perda_pct"]))
        if (net.get("jitter_ms") or 0) > LIMITES["internet_jitter"] and casa_ok:
            achados.append(_achado("problema", "provedor", "provedor_instavel", jitter=net["jitter_ms"]))
    if not achados and net.get("mediana_ms") is not None:
        achados.append(_achado("ok", "provedor", "provedor_ok", mediana=net["mediana_ms"]))
    return achados


def analisar_bufferbloat(info: dict, pings: dict) -> list[dict]:
    achados = []
    ocioso = (pings.get("ocioso") or {}).get("internet") or {}
    rot_ocioso = ((pings.get("ocioso") or {}).get("roteador") or {}).get("mediana_ms")
    for direcao in ("download", "upload"):
        carga = pings.get(direcao) or {}
        net = carga.get("internet") or {}
        if ocioso.get("mediana_ms") is None or net.get("mediana_ms") is None:
            continue
        acrescimo = round(net["mediana_ms"] - ocioso["mediana_ms"], 1)
        nota = nota_bufferbloat(acrescimo)
        dados = {"direcao": direcao, "nota": nota, "acrescimo": acrescimo}
        if nota in ("A", "B"):
            achados.append(_achado("ok", "bufferbloat", "bufferbloat_ok", **dados))
            continue
        rot_carga = (carga.get("roteador") or {}).get("mediana_ms")
        congestao_interna = (rot_ocioso is not None and rot_carga is not None
                             and rot_carga - rot_ocioso > 20)
        codigo = "bufferbloat_interno" if congestao_interna else "bufferbloat_roteador"
        achados.append(_achado("problema", "bufferbloat", codigo, **dados))
    return achados


def analisar_velocidade(info: dict, velocidade: dict, plano: float | None) -> list[dict]:
    down = (velocidade or {}).get("download_mbps")
    if not plano or not down:
        return []
    if down >= plano * 0.8:
        return [_achado("ok", "provedor", "velocidade_ok", down=down, plano=plano)]
    wifi = info.get("conexao") == "wifi"
    cabo_limita = (info.get("conexao") == "cabo"
                   and (info.get("velocidade_link_mbps") or 1e9) < plano * 0.95)
    if wifi or cabo_limita:
        return [_achado("atencao", "wifi" if wifi else "cabo", "velocidade_baixa_casa",
                        down=down, plano=plano)]
    return [_achado("atencao", "provedor", "velocidade_baixa_provedor", down=down, plano=plano)]


def analisar_nat(trechos: dict) -> list[dict]:
    if not trechos.get("nat_duplo"):
        return []
    return [_achado("atencao", "roteador", "nat_duplo")]


def analisar_dns(dns: list[dict]) -> list[dict]:
    if not dns:
        return []
    melhor = dns[0]
    atual = next((d for d in dns if d.get("atual")), None)
    if melhor.get("mediana_ms") is None:
        return [_achado("atencao", "dns", "dns_falhou")]
    if atual is None or atual is melhor or atual.get("mediana_ms") is None or (
            atual["mediana_ms"] - melhor["mediana_ms"] < LIMITES["dns_diferenca_relevante"]
            and atual["falhas_pct"] <= 10):
        return [_achado("ok", "dns", "dns_ok")]
    return [_achado("atencao", "dns", "dns_trocar", nome=melhor["nome"],
                    servidor=melhor["servidor"], atual_ms=atual["mediana_ms"],
                    melhor_ms=melhor["mediana_ms"])]


# ------------------------------------------------------------------ conclusão

def veredito(achados: list[dict], mediu_internet: bool = True) -> dict:
    problemas = [a for a in achados if a["nivel"] == "problema"]
    casa = [a for a in problemas if a["area"] in AREAS_CASA]
    provedor = [a for a in problemas if a["area"] in AREAS_PROVEDOR]
    if casa and provedor:
        local = "ambos"
    elif casa:
        local = "casa"
    elif provedor:
        local = "provedor"
    elif not mediu_internet:
        local = "inconclusivo"
    else:
        local = "nenhum"
    return {"local": local, "problemas_casa": len(casa), "problemas_provedor": len(provedor)}


def analisar(medicoes: dict) -> dict:
    info = medicoes.get("info") or {}
    plano = medicoes.get("plano_mbps")
    pings = medicoes.get("ping") or {}
    ocioso = pings.get("ocioso") or {}

    achados = (
        analisar_cabo(info, plano)
        + analisar_placa(info)
        + analisar_wifi(info, plano)
        + analisar_roteador(info, ocioso)
        + analisar_nat(medicoes.get("trechos") or {})
        + analisar_provedor(ocioso)
        + analisar_bufferbloat(info, pings)
        + analisar_velocidade(info, medicoes.get("velocidade") or {}, plano)
        + analisar_dns(medicoes.get("dns") or [])
    )
    ordem = {"problema": 0, "atencao": 1, "ok": 2}
    achados.sort(key=lambda a: ordem[a["nivel"]])
    mediu = (ocioso.get("internet") or {}).get("mediana_ms") is not None
    return {"veredito": veredito(achados, mediu), "achados": achados}
