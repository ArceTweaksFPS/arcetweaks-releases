"""Transforma as medições em diagnóstico: onde está o gargalo e o que fazer.

Não acessa rede nem sistema — só regras. Por isso é 100% testável e a
mesma lógica serve no Windows, no Android ou num servidor.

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

_LIGADO = ("enabled", "habilitado", "ativado", "ligado", "on")
_ECONOMIA = ("energy efficient", "eficiente em energia", "eficiencia energetica",
             "green ethernet", "power saving", "economia de energia", "eee")


def _achado(nivel, area, titulo, explicacao, solucao=""):
    return {"nivel": nivel, "area": area, "titulo": titulo,
            "explicacao": explicacao, "solucao": solucao}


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
    if link and link < 1000 and (plano is None or link < plano * 0.95):
        nivel = "problema" if plano and link < plano * 0.95 else "atencao"
        achados.append(_achado(
            nivel, "cabo",
            f"Conexão de cabo negociada a apenas {link} Mbps",
            "Placas e roteadores modernos ligam a 1000 Mbps. Quando fica em 100 Mbps, "
            "quase sempre o cabo é antigo (Cat5), está danificado/mal crimpado, ou a "
            "porta do roteador é de 100 Mbps."
            + (f" Seu plano é de {plano:g} Mbps, então o cabo está travando sua internet." if plano else ""),
            "Troque por um cabo Cat6 (ou Cat5e) e teste outra porta do roteador. "
            "Se continuar em 100 Mbps, a placa de rede ou a porta do roteador é o limite.",
        ))
    elif link and link >= 1000:
        achados.append(_achado("ok", "cabo", f"Cabo e placa a {link} Mbps",
                               "O cabo não é gargalo."))

    for nome, valor in info.get("avancado", {}).items():
        n = nome.lower()
        if ("speed" in n and "duplex" in n) or ("velocidade" in n and "duplex" in n):
            if "auto" not in valor.lower():
                achados.append(_achado(
                    "atencao", "placa", f"Velocidade da placa fixada manualmente em \"{valor}\"",
                    "A placa foi forçada a uma velocidade fixa. Isso pode limitar a conexão "
                    "ou causar erros se não combinar com o roteador.",
                    "Volte a opção para \"Negociação automática\".",
                ))
    return achados


def analisar_placa(info: dict) -> list[dict]:
    achados = []
    for nome, valor in info.get("avancado", {}).items():
        n = nome.lower().replace("-", " ")
        if any(k in n for k in _ECONOMIA) and valor.lower().startswith(_LIGADO):
            achados.append(_achado(
                "atencao", "placa", f"Economia de energia ativa na placa: \"{nome}\"",
                "Recursos de economia de energia desligam partes da placa nos intervalos "
                "do tráfego e podem somar alguns milissegundos e picos de latência.",
                f"Desativar \"{nome}\" nas propriedades avançadas da placa.",
            ))
    return achados


def analisar_wifi(info: dict, plano: float | None) -> list[dict]:
    if info.get("conexao") != "wifi":
        return []
    w = info.get("wifi") or {}
    achados = [_achado(
        "atencao", "wifi", "Você está jogando pelo Wi-Fi",
        "Mesmo com sinal bom, o Wi-Fi tem mais variação de ping (jitter) e perda de "
        "pacotes do que o cabo, porque o ar é compartilhado com vizinhos e outros aparelhos.",
        "Para jogar, o ideal é cabo. Se não for possível, use 5 GHz perto do roteador "
        "ou um sistema mesh com ligação por cabo entre os pontos.",
    )]
    if w.get("banda_ghz") == 2.4:
        achados.append(_achado(
            "problema", "wifi", "Conectado na rede 2,4 GHz",
            "A faixa de 2,4 GHz é lenta e muito congestionada (vizinhos, micro-ondas, "
            "Bluetooth). Ela aumenta o ping e a variação.",
            "Conecte na rede de 5 GHz. Se o roteador usa o mesmo nome para as duas, "
            "separe os nomes (ex.: \"Casa\" e \"Casa-5G\").",
        ))
    sinal = w.get("sinal_pct")
    if sinal is not None and sinal < 50:
        achados.append(_achado(
            "problema", "wifi", f"Sinal do Wi-Fi fraco ({sinal:g}%)",
            "Com sinal fraco o Wi-Fi reenvia pacotes, e cada reenvio vira lag.",
            "Aproxime o PC do roteador, tire obstáculos ou use repetidor mesh/cabo.",
        ))
    elif sinal is not None and sinal < 70:
        achados.append(_achado(
            "atencao", "wifi", f"Sinal do Wi-Fi médio ({sinal:g}%)",
            "O sinal é utilizável, mas oscila e pode gerar picos de ping.",
            "Se possível, aproxime o PC do roteador.",
        ))
    taxas = [t for t in (w.get("rx_mbps"), w.get("tx_mbps")) if t]
    if plano and taxas:
        real = min(taxas) * 0.6  # na prática o Wi-Fi entrega ~60% da taxa de conexão
        if real < plano * 0.9:
            achados.append(_achado(
                "atencao", "wifi", f"O Wi-Fi não acompanha o plano de {plano:g} Mbps",
                f"A conexão Wi-Fi está em {min(taxas):g} Mbps, o que na prática rende uns "
                f"{real:.0f} Mbps. O gargalo é o Wi-Fi, não o provedor.",
                "Use 5 GHz/Wi-Fi 6, fique mais perto do roteador ou use cabo.",
            ))
    return achados


def analisar_roteador(info: dict, ping_ocioso: dict) -> list[dict]:
    r = ping_ocioso.get("roteador") or {}
    if r.get("mediana_ms") is None:
        return [_achado("atencao", "roteador", "O roteador não respondeu ao ping",
                        "Alguns roteadores bloqueiam ping; o trecho da casa não pôde ser medido.")]
    wifi = info.get("conexao") == "wifi"
    lim_med = LIMITES["roteador_wifi_mediana" if wifi else "roteador_cabo_mediana"]
    lim_jit = LIMITES["roteador_wifi_jitter" if wifi else "roteador_cabo_jitter"]
    ruim = (r["mediana_ms"] > lim_med or r["jitter_ms"] > lim_jit
            or r["perda_pct"] > LIMITES["perda"])
    meio = "Wi-Fi" if wifi else "cabo"
    if ruim:
        return [_achado(
            "problema", "wifi" if wifi else "roteador",
            f"Latência alta dentro de casa (PC → roteador pelo {meio})",
            f"Até o roteador: {r['mediana_ms']} ms, variação {r['jitter_ms']} ms, perda "
            f"{r['perda_pct']}%. Pelo {meio} isso deveria ficar abaixo de {lim_med:g} ms "
            "sem perdas. O problema está ANTES da internet, dentro da casa.",
            "Sinal Wi-Fi/interferência" if wifi else
            "Cabo, porta do roteador ou roteador sobrecarregado (reinicie e atualize o firmware)",
        )]
    return [_achado("ok", "roteador", f"Trecho PC → roteador saudável ({r['mediana_ms']} ms)",
                    "A rede dentro de casa não está atrasando.")]


def analisar_provedor(ping_ocioso: dict) -> list[dict]:
    rot = ping_ocioso.get("roteador") or {}
    prov = ping_ocioso.get("provedor") or {}
    net = ping_ocioso.get("internet") or {}
    achados = []
    base = rot.get("mediana_ms") or 0

    if prov.get("mediana_ms") is not None:
        acrescimo = prov["mediana_ms"] - base
        if acrescimo > LIMITES["provedor_acrescimo"]:
            achados.append(_achado(
                "atencao", "provedor",
                f"O primeiro trecho do provedor já soma {acrescimo:.0f} ms",
                "Da saída do seu roteador até o primeiro equipamento da operadora a "
                "latência deveria ser baixa (fibra: menos de 10 ms). Um valor alto indica "
                "rede de acesso congestionada, tecnologia via rádio/cabo coaxial ou "
                "problema no sinal da fibra/ONU.",
                "Mostre este relatório ao suporte da operadora e peça verificação do sinal (dBm) da ONU.",
            ))

    if net.get("mediana_ms") is not None:
        casa_ok = (rot.get("perda_pct", 0) <= LIMITES["perda"]
                   and (rot.get("jitter_ms") or 0) <= LIMITES["roteador_wifi_jitter"])
        if net["perda_pct"] > LIMITES["perda"] and casa_ok:
            achados.append(_achado(
                "problema", "provedor", f"Perda de pacotes na internet ({net['perda_pct']}%)",
                "Dentro de casa não há perda, mas na internet há. Pacote perdido em jogo é "
                "teleporte, tiro que não registra e desconexão. A origem está depois do "
                "seu roteador: na operadora.",
                "Registre um chamado na operadora com este relatório (horário + perda medida).",
            ))
        if (net.get("jitter_ms") or 0) > LIMITES["internet_jitter"] and casa_ok:
            achados.append(_achado(
                "problema", "provedor", f"Ping instável na internet (variação {net['jitter_ms']} ms)",
                "A variação aparece só depois do roteador, então vem da rede da operadora.",
                "Teste em outros horários; se repetir à noite, é congestionamento da operadora.",
            ))
    if not achados and net.get("mediana_ms") is not None:
        achados.append(_achado("ok", "provedor", f"Provedor estável ({net['mediana_ms']} ms até a internet)",
                               "Não há sinal de problema na operadora neste momento."))
    return achados


def analisar_bufferbloat(info: dict, pings: dict) -> list[dict]:
    achados = []
    ocioso = (pings.get("ocioso") or {}).get("internet") or {}
    rot_ocioso = ((pings.get("ocioso") or {}).get("roteador") or {}).get("mediana_ms")
    for direcao, rotulo in (("download", "baixando"), ("upload", "enviando")):
        carga = pings.get(direcao) or {}
        net = carga.get("internet") or {}
        if ocioso.get("mediana_ms") is None or net.get("mediana_ms") is None:
            continue
        acrescimo = round(net["mediana_ms"] - ocioso["mediana_ms"], 1)
        nota = nota_bufferbloat(acrescimo)
        if nota in ("A", "B"):
            achados.append(_achado("ok", "bufferbloat",
                                   f"Ping com a rede cheia ({rotulo}): nota {nota} (+{acrescimo} ms)",
                                   "Mesmo com a internet em uso, o ping quase não sobe."))
            continue
        rot_carga = (carga.get("roteador") or {}).get("mediana_ms")
        congestao_interna = (rot_ocioso is not None and rot_carga is not None
                              and rot_carga - rot_ocioso > 20)
        if congestao_interna:
            onde = ("A fila está DENTRO de casa: o próprio trecho até o roteador fica lento "
                    "quando a rede enche (típico de Wi-Fi saturado).")
            solucao = "Use cabo ou 5 GHz e limite a banda de outros aparelhos no roteador."
        else:
            onde = ("A fila está no seu roteador/modem, na saída para a internet: quando "
                    "alguém baixa ou envia algo, os pacotes do jogo ficam esperando na fila.")
            solucao = ("Ative SQM / Smart Queue / QoS adaptativo no roteador, com limite de "
                       "~90% da velocidade real. Se o roteador não tiver, ele é o gargalo — "
                       "trocar por um com SQM resolve.")
        achados.append(_achado(
            "problema", "bufferbloat",
            f"Bufferbloat {rotulo}: nota {nota} (ping sobe +{acrescimo} ms com a rede cheia)",
            "Seu ping parado é bom, mas dispara quando a internet é usada. É isso que causa "
            "lag \"do nada\" quando alguém em casa assiste vídeo, baixa jogo ou faz backup. " + onde,
            solucao,
        ))
    return achados


def analisar_velocidade(info: dict, velocidade: dict, plano: float | None) -> list[dict]:
    down = (velocidade or {}).get("download_mbps")
    if not plano or not down:
        return []
    if down >= plano * 0.8:
        return [_achado("ok", "provedor", f"Velocidade entregue: {down:g} de {plano:g} Mbps",
                        "O provedor está entregando o contratado.")]
    limitado_em_casa = (
        (info.get("conexao") == "cabo" and (info.get("velocidade_link_mbps") or 1e9) < plano * 0.95)
        or info.get("conexao") == "wifi"
    )
    return [_achado(
        "atencao", "wifi" if info.get("conexao") == "wifi" else ("cabo" if limitado_em_casa else "provedor"),
        f"Velocidade abaixo do plano: {down:g} de {plano:g} Mbps",
        ("Sua conexão local (Wi-Fi/cabo) não comporta o plano, então o limite é em casa."
         if limitado_em_casa else
         "O cabo e a placa comportam o plano, então a diferença vem da operadora "
         "(ou do servidor de teste). Repita em outros horários antes de reclamar."),
        "",
    )]


def analisar_nat(trechos: dict) -> list[dict]:
    if not trechos.get("nat_duplo"):
        return []
    return [_achado(
        "atencao", "roteador", "NAT duplo: dois roteadores em sequência",
        "O modem da operadora e o seu roteador estão os dois fazendo roteamento. Isso "
        "deixa o NAT \"estrito\" nos jogos (dificulta achar partida e chat de voz) e "
        "soma uma fila a mais.",
        "Coloque o modem da operadora em modo bridge, ou o seu roteador em modo access point.",
    )]


def analisar_dns(dns: list[dict]) -> list[dict]:
    if not dns:
        return []
    melhor = dns[0]
    atual = next((d for d in dns if d.get("atual")), None)
    if melhor.get("mediana_ms") is None:
        return [_achado("atencao", "dns", "Não foi possível testar o DNS", "")]
    nota = ("Lembrete: DNS acelera a CONEXÃO a sites e servidores, mas não muda o ping "
            "durante a partida.")
    if atual is None or atual is melhor or atual.get("mediana_ms") is None or (
            atual["mediana_ms"] - melhor["mediana_ms"] < LIMITES["dns_diferenca_relevante"]
            and atual["falhas_pct"] <= 10):
        return [_achado("ok", "dns", "Seu DNS atual já está entre os mais rápidos",
                        f"Diferença para o melhor é pequena. {nota}")]
    return [_achado(
        "atencao", "dns",
        f"DNS mais rápido disponível: {melhor['nome']} ({melhor['servidor']})",
        f"Atual: {atual['mediana_ms']} ms; {melhor['nome']}: {melhor['mediana_ms']} ms. {nota}",
        f"Trocar o DNS para {melhor['servidor']} (de preferência no roteador, vale para a casa toda).",
    )]


# ------------------------------------------------------------------ conclusão

def veredito(achados: list[dict], mediu_internet: bool = True) -> dict:
    problemas = [a for a in achados if a["nivel"] == "problema"]
    casa = [a for a in problemas if a["area"] in AREAS_CASA]
    provedor = [a for a in problemas if a["area"] in AREAS_PROVEDOR]
    if casa and provedor:
        local, resumo = "ambos", "Há problemas dentro de casa E na operadora. Resolva primeiro os da casa (dependem de você) e depois acione a operadora com este relatório."
    elif casa:
        local, resumo = "casa", "O lag vem de DENTRO da sua casa (equipamento, cabo, Wi-Fi ou fila do roteador). A operadora não é a culpada — e isso tem solução sem trocar de plano."
    elif provedor:
        local, resumo = "provedor", "Sua rede interna está saudável; o problema aparece depois do roteador, na OPERADORA. Use este relatório ao abrir o chamado."
    elif not mediu_internet:
        local, resumo = "inconclusivo", "Não foi possível medir a latência (o ping foi bloqueado ou a internet caiu). Verifique a conexão e rode de novo."
    else:
        local, resumo = "nenhum", "Nenhum problema grave encontrado. Veja os pontos de atenção para extrair o máximo."
    return {"local": local, "resumo": resumo,
            "problemas_casa": len(casa), "problemas_provedor": len(provedor)}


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
