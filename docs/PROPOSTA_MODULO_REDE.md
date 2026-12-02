# ArceTweaks — Módulo de Rede (proposta e decisões)

## 1. Módulo dentro do ArceTweaksFPS ou produto separado?

**Recomendação: módulo dentro do ArceTweaksFPS, vendido como recurso do plano pago
(ou "add-on"), com um diagnóstico grátis limitado como isca.**

Por quê:
- **Mesmo cliente, mesma dor.** Quem compra otimização de FPS/input lag também sofre com
  lag de rede. Para o jogador é tudo "lag"; ele não quer dois apps.
- **Reaproveita o que já existe:** licença (`arce_license.py`), backup/desfazer
  (`backup.py`), i18n, instalador e assinatura digital. Um produto separado repetiria tudo.
- **Aumenta o valor percebido** do ArceTweaks sem custo de aquisição novo.
- O motor é um pacote isolado (`arce_rede/`), então **se um dia fizer sentido vender
  separado** (ex.: versão para lan houses ou provedores), basta empacotar de novo.

Modelo sugerido:
| Grátis | Pago |
|---|---|
| Diagnóstico completo + "onde está o problema" | Correções automáticas (DNS, placa de rede, prioridade) |
| Relatório na tela | Relatório PDF para mostrar à operadora |
| — | Monitor contínuo (avisa quando o ping piorar) |

## 2. Windows ou também Android?

**Recomendação: Windows primeiro. Android depois, como app de diagnóstico (não de ajuste).**

| | Windows | Android |
|---|---|---|
| Medir ping, rota, bufferbloat, DNS | ✅ | ✅ |
| Ver velocidade do cabo / placa | ✅ | ❌ (não tem cabo) |
| Ver detalhes do Wi-Fi | ✅ | ✅ |
| **Trocar DNS automaticamente** | ✅ | ⚠️ só via "DNS privado" (manual) ou app VPN local |
| Ajustar placa de rede | ✅ | ❌ sistema não permite |
| Linguagem | Python (já usada) | Kotlin — código novo, mas a **lógica de análise** pode ser portada 1:1 |

No Android o app teria valor principalmente para **mobile gamers** (Free Fire, CoD Mobile)
diagnosticarem o Wi-Fi e o provedor. É um segundo produto, com custo de loja (Google Play)
e regras próprias. Faz sentido depois de validar o Windows.

## 3. Arquitetura do motor (`arce_rede/`)

```
coleta.py     lê placa, Wi-Fi, rota, ping        (único arquivo que depende do sistema)
carga.py      enche a rede (download/upload)      → mede velocidade e bufferbloat
dns_bench.py  testa DNS por UDP direto            → independe do sistema
analise.py    regras → diagnóstico                → puro, testado, portável
relatorio.py  texto para o usuário
```

Medição trecho a trecho, ao mesmo tempo:
`PC → roteador → 1º equipamento da operadora → internet`, com a rede parada e cheia.
Isso separa **casa × operadora** com evidência.

## 4. Roteiro

1. **Fase 1 (feito — protótipo):** diagnóstico só leitura + relatório.
2. **Fase 2:** testar nos PCs reais (seu + clientes beta), ajustar limites com dados reais;
   integrar na interface do ArceTweaksFPS.
3. **Fase 3:** correções automáticas no PC **com backup e desfazer**: DNS, economia de
   energia da placa, velocidade/duplex automático, prioridade (QoS DSCP) para o jogo.
4. **Fase 4:** integração com roteadores que permitem (OpenWrt, ASUS, TP-Link com API)
   e modo guiado para os demais.
5. **Fase 5 (opcional):** base anônima "melhor DNS por operadora e cidade".

## 5. Direitos, segurança e LGPD

### LGPD — Lei Geral de Proteção de Dados (Lei 13.709/2018)
Lei brasileira que regula **qualquer dado que identifique uma pessoa**. Para este app,
contam como dado pessoal: **IP público**, nome da rede Wi-Fi (SSID), endereço MAC,
cidade, e-mail da licença, ID do computador (HWID).

O que fazer:
- **Por padrão, tudo fica no PC do cliente.** O protótipo não envia nada a servidor nosso.
- Se coletar dados (fase 5): pedir **consentimento claro** (caixa desmarcada por padrão),
  dizer **o que** coleta e **para quê**, enviar **anonimizado** (ex.: só operadora +
  cidade + tempos, sem IP/SSID/MAC), permitir **apagar** os dados.
- Ter uma **Política de Privacidade** e **Termos de Uso** no site e no instalador.
- Nomear um responsável (encarregado/DPO). Para empresa pequena pode ser o próprio dono.
- Vazamento de dados deve ser comunicado à ANPD e aos afetados.
- Multas: até 2% do faturamento, limitadas a R$ 50 milhões por infração.

### Código de Defesa do Consumidor
- **Não prometer resultado garantido** ("reduz 50% do ping"). Prometer diagnóstico e
  otimizações; o ganho depende da rede de cada um.
- **Direito de arrependimento: 7 dias** para compra on-line (art. 49) — reembolso integral.

### Segurança do software
- **Sempre backup antes de alterar** e botão "desfazer tudo".
- **Assinatura digital (code signing)** do .exe — sem ela o Windows SmartScreen e os
  antivírus bloqueiam apps de "tweak".
- **Nunca guardar senha do roteador**; o usuário digita a cada uso, ou fica só na memória.
- Atualizações só por **HTTPS + verificação de assinatura** (evita alguém trocar o
  instalador por um vírus).
- Rodar como administrador **só a parte que altera**; o diagnóstico roda sem admin.
- Teste de carga usa servidor público (Cloudflare): avisar o usuário que consome
  dados (~100–500 MB) — importante para quem usa internet móvel/limitada.

### Termos de serviço de terceiros
- O teste de velocidade usa `speed.cloudflare.com`. Para uso comercial em volume, o
  ideal é ter servidor próprio de teste ou contratar um serviço com licença comercial.
- Não usar nomes/logos de operadoras e jogos de forma que pareça parceria.
- Mexer em roteador da operadora (comodato) pode violar o contrato do cliente —
  o app deve avisar antes.

> Isto é orientação geral, não parecer jurídico. Antes de vender, vale uma revisão
> rápida com advogado para os Termos de Uso e a Política de Privacidade.
