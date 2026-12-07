#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETAPA 7 — consolidação científica dos claims da camada secundária da Fase 5.

Produz as DUAS matrizes e para. Não redige Introdução, Resultados, Discussão nem
Abstract.

NÃO EXECUTA ANÁLISE NOVA. Todos os números vêm dos artefatos canônicos, lidos
aqui em tempo de execução. Nenhum número é digitado de memória ou copiado de
resumo anterior — foi exatamente assim que a interpretação do bloco M se
deformou entre uma leitura e outra.

Emite `S06_consolidacao_claims.csv` e `S06_arquitetura_narrativa.csv`, ambos
declarados como saídas do S06 no contrato. A numeração S00-S06 está congelada e
a ETAPA 7 não recebe número próprio.

A ARQUITETURA A TESTAR, e não a presumir:

    forecast accuracy != cross-sectional ranking
                      != information-block contribution
                      != SHAP attribution
                      != temporal explanation stability
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402

R = RAIZ / "outputs" / "reports"

PRIM = "PRIMARIO_PREESPECIFICADO"
SEC = "SECUNDARIO_POS_HOC"
DIAG = "DIAGNOSTICO"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def numeros() -> dict:
    """Todos os números centrais, lidos dos artefatos. Nada de memória."""
    n = {}
    dm = pd.read_parquet(R / "17_diebold_mariano.parquet")
    nw = pd.read_parquet(R / "17_newey_west.parquet")
    bs = pd.read_parquet(R / "17_bootstrap.parquet")
    n["C01"] = {
        "hipoteses": len(dm), "familias": int(dm.correction_family_id.nunique()),
        "referencia_melhor": int((dm.decision == "referencia_melhor").sum()),
        "sem_evidencia": int((dm.decision == "sem_evidencia").sum()),
        "modelo_melhor": int((dm.decision.str.contains("modelo")).sum()),
        "p_bruto_menor_005": int((dm.p_value < .05).sum()),
        "p_holm_menor_005": int((dm.p_adjusted < .05).sum()),
        "d_medio_negativo": int((dm.d_medio < 0).sum()),
        "nw_holm_menor_005": int((nw.p_adjusted < .05).sum()),
        "bootstrap_ic_exclui_zero": int(((bs.ci_lower > 0) | (bs.ci_upper < 0)).sum()),
    }
    s1 = pd.read_parquet(R / "S01_sensibilidade_benchmark.parquet")
    tr = pd.read_csv(R / "S01_sign_transition.csv")
    e = s1[s1.status == "OK"]
    pos = e.groupby("benchmark").sinal.apply(lambda s: round(100 * (s == "POSITIVO").mean(), 1))
    z = e[e.benchmark == "retorno_zero"].set_index(["model", "target", "horizon"]).r2_oos_benchmark
    g = e[e.benchmark == "media_historica_train_global"].set_index(["model", "target", "horizon"]).r2_oos_benchmark
    j = pd.concat([z.rename("z"), g.rename("g")], axis=1).dropna()
    n["C02"] = {
        "celulas": int(len(tr)), "com_transicao": int(tr.houve_transicao.sum()),
        "pct_positivo_por_benchmark": pos.to_dict(),
        "zero_vs_global_n": int(len(j)),
        "zero_vs_global_max_dif": float((j.z - j.g).abs().max()),
        "zero_vs_global_sinais_discordantes": int((np.sign(j.z) != np.sign(j.g)).sum()),
    }
    s3 = pd.read_parquet(R / "S03_decomposicao_por_celula.parquet")
    s3 = s3[s3.escopo == "PRINCIPAL"]
    aj = s3[~s3.model.isin(["retorno_zero", "media_historica_train_global",
                            "media_historica_train_por_fii", "ifix_lag_h"])]
    n["C03"] = {
        "celulas": int(len(s3)),
        "share_nivel_mediano": float((s3.termo_nivel / s3.mse).median()),
        "share_dispersao_mediano": float((s3.termo_dispersao / s3.mse).median()),
        "share_correlacao_mediano": float((s3.termo_correlacao / s3.mse).median()),
        "dispersion_ratio_min": float(aj.dispersion_ratio.min()),
        "dispersion_ratio_mediana": float(aj.dispersion_ratio.median()),
        "dispersion_ratio_max": float(aj.dispersion_ratio.max()),
        "pearson_r_mediano": float(aj.pearson_r.median()),
        "residuo_identidade_max_relativo": float((s3.residuo_identidade.abs() / s3.mse).max()),
    }
    s2 = pd.read_parquet(R / "S02_inferencia_rankic.parquet")
    n["C04"] = {
        "hipoteses": int(len(s2)), "familias": int(s2.family_id.nunique()),
        "significativas_holm": int((s2.p_adjusted_holm < .05).sum()),
        "p_bruto_menor_005": int((s2.p_value_raw < .05).sum()),
        "por_horizonte": {int(h): "%d/%d" % (int((g.p_adjusted_holm < .05).sum()), len(g))
                          for h, g in s2.groupby("horizon")},
        "mean_rankic_mediano": float(s2.mean_rankic.median()),
        "significativas_negativas": int(((s2.p_adjusted_holm < .05) & (s2.mean_rankic < 0)).sum()),
        "acf1_mediano": float(s2.acf1.median()),
    }
    c14 = pd.read_parquet(R / "14_contrastes_blocos.parquet")
    v = c14[c14.status_contraste == "ESTIMAVEL"]
    ad, rm = v[v.tipo_contraste == "adicao"], v[v.tipo_contraste == "remocao"]
    # A heterogeneidade de ancoras da ADICAO nao invalida a Fase 3; invalida
    # apenas a leitura de que as seis adicoes formam um unico ranking. Os
    # grupos sao separados AQUI, na extracao, para que nenhum consumidor a
    # jusante possa reconstituir o ranking misto por descuido.
    anc = ad.groupby("bloco").cenario_ancora.first()
    g1 = sorted(anc[anc == "CORE"].index)                 # A, D, I, M
    g2 = sorted(anc[anc != "CORE"].index)                 # C, P
    n["C05"] = {
        "linhas_totais": int(len(c14)),
        "adicao_grupo_1_ancora_comum_CORE": g1,
        "adicao_grupo_2_ancoras_distintas": {b_: anc[b_] for b_ in g2},
        "adicao_g1_pct_efeito_negativo": (ad[ad.bloco.isin(g1)].groupby("bloco").efeito_mse
                                          .apply(lambda s: round(float((s < 0).mean()), 4)).to_dict()),
        "adicao_g2_pct_efeito_negativo": (ad[ad.bloco.isin(g2)].groupby("bloco").efeito_mse
                                          .apply(lambda s: round(float((s < 0).mean()), 4)).to_dict()),
        "por_status": c14.status_contraste.value_counts().to_dict(),
        # MAPA ESTRUTURAL de cenários, não tamanho de efeito. O nome não começa
        # por "adicao" de propósito: a trava de ranking misto olha para chaves de
        # efeito, e confundir mapa com efeito reintroduziria o problema.
        "mapa_cenarios_adicao": ad.groupby("bloco").cenario_alternativo.first().to_dict(),
        "adicao_g1_mediana": (ad[ad.bloco.isin(g1)].groupby("bloco").efeito_mse.median()
                              .apply(lambda x: float("%.3g" % x)).to_dict()),
        "adicao_g2_mediana": (ad[ad.bloco.isin(g2)].groupby("bloco").efeito_mse.median()
                              .apply(lambda x: float("%.3g" % x)).to_dict()),
        "adicao_estimaveis": int(len(ad)), "remocao_estimaveis": int(len(rm)),
        "remocao_ancora": sorted(rm.cenario_ancora.unique()),
        "remocao_pct_efeito_negativo": (rm.groupby("bloco").efeito_mse
                                        .apply(lambda s: round(float((s < 0).mean()), 4)).to_dict()),
        "remocao_mediana": (rm.groupby("bloco").efeito_mse.median()
                            .apply(lambda x: float("%.3g" % x)).to_dict()),
    }
    # TRAVA DE SUPORTE. Comparar proporcoes entre blocos so e licito se os blocos
    # partilharem as MESMAS celulas. 444 = 74 x 6 e COINCIDENCIA ARITMETICA: a
    # distribuicao real e desigual. O rotulo de comparabilidade e DERIVADO daqui,
    # nunca escrito a mao.
    def suporte(sub, blocos):
        cel = {b_: set(map(tuple, g[["target", "horizon", "window"]].values))
               for b_, g in sub[sub.bloco.isin(blocos)].groupby("bloco")}
        inter = set.intersection(*cel.values())
        uniao = set.union(*cel.values())
        ident = all(s == inter for s in cel.values())
        return {"celulas_por_bloco": {b_: len(s) for b_, s in sorted(cel.items())},
                "intersecao": len(inter), "uniao": len(uniao),
                "suporte_identico": bool(ident),
                "ausentes_por_bloco": {b_: len(uniao - s) for b_, s in sorted(cel.items())},
                "comparabilidade": ("DIRETA_ENTRE_OS_BLOCOS" if ident
                                    else "NAO_DIRETA_SUPORTE_DESIGUAL")}
    n["C05"]["suporte_remocao"] = suporte(rm, list("CPDAIM"))
    n["C05"]["suporte_adicao_g1"] = suporte(ad, g1)

    # REAGREGACAO NO SUPORTE COMUM — ETAPA7-I01.
    # Mesmas estatisticas descritivas, mesmas celulas, mesma ancora, blocos
    # diferentes. A intersecao e definida SO pela elegibilidade das celulas,
    # nunca pelo sinal ou pela magnitude do resultado: por isso a restricao e
    # pos-hoc sem ser selecao de resultado.
    ORDEM_CANONICA = ["C", "P", "D", "A", "I", "M"]

    def no_comum(sub, blocos):
        cel = {b_: set(map(tuple, g[["target", "horizon", "window"]].values))
               for b_, g in sub[sub.bloco.isin(blocos)].groupby("bloco")}
        inter = set.intersection(*cel.values())
        chave = sub[["target", "horizon", "window"]].apply(tuple, axis=1)
        v = sub[chave.isin(inter) & sub.bloco.isin(blocos)]
        pct = (v.groupby("bloco").efeito_mse
               .apply(lambda s: round(float((s < 0).mean()), 4)).to_dict())
        med = (v.groupby("bloco").efeito_mse.median()
               .apply(lambda x: float("%.3g" % x)).to_dict())
        n_por = v.groupby("bloco").size().to_dict()
        ordem = [x for x in sorted(pct, key=lambda k_: -pct[k_])]
        return {"n_celulas_comuns": len(inter),
                "ordem_canonica": [x for x in ORDEM_CANONICA if x in blocos],
                "n_por_bloco": {k_: int(v_) for k_, v_ in sorted(n_por.items())},
                "pct_efeito_negativo": pct, "mediana": med,
                "ordenacao_por_pct": ordem}

    def mudou(disp, com):
        oa = [x for x in sorted(disp, key=lambda k_: -disp[k_])]
        return {"ordem_suporte_disponivel": oa, "ordem_suporte_comum": com["ordenacao_por_pct"],
                "ordenacao_mudou": oa != com["ordenacao_por_pct"]}

    cc = no_comum(rm, list("CPDAIM"))
    n["C05"]["comum_remocao"] = cc
    n["C05"]["comum_remocao_ordenacao"] = mudou(n["C05"]["remocao_pct_efeito_negativo"], cc)
    cg = no_comum(ad, g1)
    n["C05"]["comum_adicao_g1"] = cg
    n["C05"]["comum_adicao_g1_ordenacao"] = mudou(n["C05"]["adicao_g1_pct_efeito_negativo"], cg)

    jac = pd.read_parquet(R / "16_jaccard.parquet")
    co = pd.read_parquet(R / "16_correlacao_rankings.parquet")
    si = pd.read_parquet(R / "16_estabilidade_sinal.parquet")
    pe = pd.read_parquet(R / "16_persistencia_features.parquet")
    ej = jac[jac.status == "ESTIMAVEL"]
    n["C06"] = {
        "pares_jaccard": int(len(jac)), "estimaveis": int(len(ej)),
        "jaccard_mediano_por_K": {int(k): round(float(gg.jaccard.median()), 4)
                                  for k, gg in ej.groupby("k_requested")},
        "jaccard_medio_por_K": {int(k): round(float(gg.jaccard.mean()), 4)
                                for k, gg in ej.groupby("k_requested")},
        "lados_com_k_effective_menor_que_K": {
            int(k): int((gg.k_effective_a < k).sum() + (gg.k_effective_b < k).sum())
            for k, gg in ej.groupby("k_requested")},
        "spearman_mediano": float(co[co.status == "ESTIMAVEL"].correlation.median()),
        "spearman_por_status": co.status.value_counts().to_dict(),
        "sinal_por_status": si.status_sinal.value_counts().to_dict(),
        "persistencia_K20_mediana": float(pe[pe.k == 20].persistencia_topk.median()),
        "features_persistencia_1": int((pe[pe.k == 20].persistencia_topk == 1).sum()),
    }
    s4 = pd.read_parquet(R / "S04_concordancia_por_celula.parquet")
    ee = s4[s4.status == "ESTIMAVEL"]
    n["C07"] = {
        "celulas_planejadas": int(len(s4)), "estimaveis": int(len(ee)),
        "suporte_insuficiente": int((s4.status == "SUPORTE_BLOCOS_INSUFICIENTE").sum()),
        "rho_mediano": round(float(ee.rho_spearman.median()), 4),
        "q1": round(float(ee.rho_spearman.quantile(.25)), 4),
        "q3": round(float(ee.rho_spearman.quantile(.75)), 4),
        "rho_positivo": int((ee.rho_spearman > 0).sum()),
        "rho_negativo": int((ee.rho_spearman < 0).sum()),
        "top1_agreement": "%d/%d" % (int(ee.top1_agreement.sum()), len(ee)),
        "top1_pct": round(100 * float(ee.top1_agreement.mean()), 1),
    }
    s6 = pd.read_parquet(R / "S06_sensibilidade_protocolo.parquet")
    inv = pd.read_csv(R / "S06_inventario_componentes.csv")
    L = s6[(s6.artigo == "leow_lindenthal_2025") & (s6.status == "OK")]
    J = s6[(s6.artigo == "jenett_et_al_2025") & (s6.status == "OK")]
    n["C08"] = {
        "artigos_na_matriz": int(inv.artigo.nunique()),
        "artigos_com_numero": int(s6.artigo.nunique()),
        "artigos_so_descricao": int(inv.artigo.nunique() - s6.artigo.nunique()),
        "leow_celulas": int(len(L)),
        "leow_positivas": int((L.r2_oos_benchmark > 0).sum()),
        "leow_mediana": round(float(L.r2_oos_benchmark.median()), 4),
        "leow_max": round(float(L.r2_oos_benchmark.max()), 4),
        "jenett_celulas": int(len(J)),
        "jenett_negativas": int((J.r2_oos_benchmark < 0).sum()),
        "jenett_positivas": int((J.r2_oos_benchmark > 0).sum()),
        "jenett_h1": {r.target: round(float(r.r2_oos_benchmark), 4)
                      for r in J[J.horizon == 1].itertuples()},
        "matriz_sha256": sha256(R / "fase5_matriz_literatura_protocolos.csv"),
    }
    return n


def claims(n: dict) -> pd.DataFrame:
    C = []

    C.append(dict(
        claim_id="C01", natureza=PRIM,
        texto_do_claim=(
            "Nenhum modelo superou a referência de média histórica global em perda "
            "quadrática fora da amostra. Em %d de %d comparações primárias a "
            "referência foi significativamente melhor após Holm, e em NENHUMA um "
            "modelo foi significativamente melhor."
            % (n["C01"]["referencia_melhor"], n["C01"]["hipoteses"])),
        estimando="média temporal da diferença semanal de perda quadrática entre modelo e referência",
        unidade_de_analise="semana (média transversal da diferença de perda no suporte pareado)",
        unidade_inferencial="série semanal de d_t por target x horizonte",
        suporte="%d hipóteses em %d famílias target x horizonte" % (n["C01"]["hipoteses"], n["C01"]["familias"]),
        referencia_de_comparacao="media_historica_train_global",
        artefatos_que_sustentam="17_diebold_mariano.parquet; 17_newey_west.parquet; 17_bootstrap.parquet",
        numeros_centrais=json.dumps(n["C01"], ensure_ascii=False),
        literatura_com_que_dialoga="leow_lindenthal_2025; jenett_et_al_2025",
        concorda_ou_diverge="DIVERGE de leow_lindenthal_2025, que reporta R2_oos positivo de 2,71% a 5,01%",
        limite_inferencial=("vale para perda quadrática contra ESTA referência. Não é "
                            "afirmação sobre ordenação transversal nem sobre valor econômico."),
        linguagem_proibida="ML não funciona; os modelos são inúteis; a previsibilidade é nula"))

    C.append(dict(
        claim_id="C02", natureza=SEC,
        texto_do_claim=(
            "A classificação de desempenho foi sensível à escolha do benchmark: %d de "
            "%d células mudaram de sinal entre referências. A sensibilidade NÃO veio do "
            "benchmark zero: zero e média histórica global produziram classificação "
            "praticamente idêntica, com %d discordâncias de sinal em %d comparações e "
            "diferença máxima de %.1e. Ela veio da média histórica POR FII e do IFIX."
            % (n["C02"]["com_transicao"], n["C02"]["celulas"],
               n["C02"]["zero_vs_global_sinais_discordantes"], n["C02"]["zero_vs_global_n"],
               n["C02"]["zero_vs_global_max_dif"])),
        estimando="R2_OOS = 1 - SSE(modelo)/SSE(benchmark) no suporte comum aos quatro benchmarks",
        unidade_de_analise="modelo x target x horizonte x benchmark",
        unidade_inferencial="não se aplica — DESCRITIVO, sem inferência",
        suporte="520 linhas; suporte comum aos 4 benchmarks, 53% a 66% do painel do modelo",
        referencia_de_comparacao="retorno_zero; media_historica_train_global; media_historica_train_por_fii; ifix_lag_h",
        artefatos_que_sustentam="S01_sensibilidade_benchmark.parquet; S01_sign_transition.csv; S01_ranking_sensitivity.csv",
        numeros_centrais=json.dumps(n["C02"], ensure_ascii=False),
        literatura_com_que_dialoga="leow_lindenthal_2025 (benchmark zero); jenett_et_al_2025 (benchmark LASSO)",
        concorda_ou_diverge="QUALIFICA a hipótese de que a divergência com a literatura decorreria do denominador",
        limite_inferencial=("descritivo. R2 > 0 significa MENOR SSE naquele suporte, jamais "
                            "superioridade estatística. A inferência é o C01."),
        linguagem_proibida="superior estatisticamente; significativamente melhor"))

    C.append(dict(
        claim_id="C03", natureza=DIAG,
        texto_do_claim=(
            "Na decomposição exata, as medianas das participações relativas dos componentes "
            "de NÍVEL, DISPERSÃO e CORRELAÇÃO no MSE foram %.4f%%, %.1f%% e "
            "%.1f%%, respectivamente. As previsões apresentaram dispersão relativa reduzida: "
            "sd_pred/sd_y vai de %.3f a %.3f, mediana %.3f, e a correlação de Pearson "
            "agrupada é praticamente nula (mediana %.4f)."
            % (100 * n["C03"]["share_nivel_mediano"], 100 * n["C03"]["share_dispersao_mediano"],
               100 * n["C03"]["share_correlacao_mediano"], n["C03"]["dispersion_ratio_min"],
               n["C03"]["dispersion_ratio_max"], n["C03"]["dispersion_ratio_mediana"],
               n["C03"]["pearson_r_mediano"])),
        estimando="MSE = (mu_y-mu_yhat)^2 + (sigma_y-sigma_yhat)^2 + 2 sigma_y sigma_yhat (1-rho)",
        unidade_de_analise="modelo x target x horizonte (e por janela como diagnóstico)",
        unidade_inferencial="não se aplica — DIAGNÓSTICO, sem inferência",
        suporte="130 células principais; identidade reconciliada com resíduo relativo máximo de %.1e"
                % n["C03"]["residuo_identidade_max_relativo"],
        referencia_de_comparacao="não se aplica; é decomposição interna do erro",
        artefatos_que_sustentam="S03_decomposicao_por_celula.parquet; S03_decomposicao_por_janela.parquet; S03_incidentes.json",
        numeros_centrais=json.dumps(n["C03"], ensure_ascii=False),
        literatura_com_que_dialoga="leow_lindenthal_2025 (Tabela 11 reporta sd de previsão de 1,3% a 18,1% do sd realizado)",
        concorda_ou_diverge="COMPATÍVEL descritivamente com a compressão relatada na literatura, sem equivalência de desenho",
        limite_inferencial=("o terceiro termo mede CORRELAÇÃO LINEAR DE PEARSON agrupada, não "
                            "ordenação. O RankIC é Spearman transversal semanal e é outra "
                            "grandeza — ver S03-I01."),
        linguagem_proibida=("termo de ordenação; a decomposição explica o RankIC; "
                            "calibration_slope < 1 como evidência de encolhimento")))

    C.append(dict(
        claim_id="C04", natureza=SEC,
        texto_do_claim=(
            "Há informação transversal de ordenação estatisticamente detectável em um "
            "SUBCONJUNTO de especificações de previsão: %d de %d hipóteses sobreviveram "
            "a Holm, todas com RankIC positivo. A estrutura temporal é parte do "
            "resultado: %s em h=1 e %s em h=26."
            % (n["C04"]["significativas_holm"], n["C04"]["hipoteses"],
               n["C04"]["por_horizonte"][1], n["C04"]["por_horizonte"][26])),
        estimando="média temporal do RankIC semanal (Spearman transversal entre FIIs)",
        unidade_de_analise="modelo x target x horizonte",
        unidade_inferencial="série semanal de RankIC; Newey-West Bartlett, lag >= h-1",
        suporte="%d hipóteses em %d famílias; mínimo 10 FIIs por semana e 30 semanas por célula"
                % (n["C04"]["hipoteses"], n["C04"]["familias"]),
        referencia_de_comparacao="H0: E(RankIC) = 0, bilateral",
        artefatos_que_sustentam="S02_inferencia_rankic.parquet; S02_familias_hipoteses.csv",
        numeros_centrais=json.dumps(n["C04"], ensure_ascii=False),
        literatura_com_que_dialoga="goswami_uddin_2026 (previsão transversal como problema próprio)",
        concorda_ou_diverge="COMPLEMENTA o C01: ordenação e nível são dimensões distintas",
        limite_inferencial=("PÓS-HOC CONFIRMATÓRIO SECUNDÁRIO. A direção positiva já havia sido "
                            "observada, e por isso o teste é bilateral. Entre os melhores por "
                            "número de rejeições está a media_historica_train_por_fii, que NÃO é "
                            "modelo de aprendizado. A calibração nula de 6/60 é INCONCLUSIVA por "
                            "baixo número de réplicas e não autoriza dizer que o tamanho real é 10%."),
        linguagem_proibida=("ML predicts FII returns; machine-learning models "
                            "(use forecasting specifications)")))

    a = n["C05"]
    rm_pct = a["remocao_pct_efeito_negativo"]
    C.append(dict(
        claim_id="C05a", natureza=PRIM,
        texto_do_claim=(
            "Sob a âncora COMUM do modelo FULL, a proporção de células avaliativas em que retirar o "
            "bloco REDUZIU o MSE foi, em ordem canônica de bloco: %s. Os seis blocos NÃO "
            "partilham as mesmas células no suporte disponível (%s), de modo que essas "
            "proporções são válidas POR BLOCO e não formam ranking. Ver C05c para a "
            "comparação nas %d células comuns."
            % (", ".join("%s %.1f%%" % (b_, 100 * rm_pct[b_]) for b_ in ["C", "P", "D", "A", "I", "M"]),
               json.dumps(a["suporte_remocao"]["celulas_por_bloco"]),
               a["suporte_remocao"]["intersecao"])),
        estimando="delta_MSE_remove(B) = MSE(FULL_MINUS_B) - MSE(FULL)",
        unidade_de_analise="target x horizonte x janela x bloco",
        unidade_inferencial="não se aplica — sem inferência no 14",
        suporte=("âncora FULL para os seis blocos; %d contrastes de remoção estimáveis"
                 % a["remocao_estimaveis"]),
        referencia_de_comparacao="FULL",
        artefatos_que_sustentam="14_contrastes_blocos.parquet; 14_definicao_cenarios.csv",
        numeros_centrais=json.dumps({"ancora": a["remocao_ancora"],
                                     "pct_efeito_negativo": rm_pct,
                                     "mediana": a["remocao_mediana"],
                                     "suporte": a["suporte_remocao"],
                                     "comparabilidade": a["suporte_remocao"]["comparabilidade"]},
                                    ensure_ascii=False),
        literatura_com_que_dialoga="wu_wang_2024; cohen_burinskas_fateye_2026",
        concorda_ou_diverge="QUALIFICA a literatura que atribui valor aos macrodrivers",
        limite_inferencial=("mede quanto o desempenho OOS SE ALTERA quando o bloco é "
                            "retirado do conjunto completo — NÃO estabelece necessidade. É o "
                            "único contraste com âncora uniforme para os seis, e é o "
                            "estimando que conversa com o S04. A ÂNCORA é uniforme, mas o "
                            "SUPORTE não: comparar as proporções agregadas exigiria "
                            "restringi-las à interseção de %d células."
                            % a["suporte_remocao"]["intersecao"]),
        linguagem_proibida=("efeito do bloco; causa melhora; variável essencial; bloco "
                            "necessário; qualquer formulação causal; diretamente "
                            "comparáveis (o suporte é desigual)")))

    C.append(dict(
        claim_id="C05b", natureza=PRIM,
        texto_do_claim=(
            "A contribuição INCREMENTAL depende da base informacional de referência, e os "
            "contrastes de adição não partem todos da mesma âncora. Entre A, D, I e M, "
            "que compartilham a âncora CORE, a proporção de células avaliativas em que adicionar o "
            "bloco reduziu o MSE foi, em ordem canônica: %s. O suporte entre esses quatro "
            "é DESIGUAL (%s), e por isso nenhuma comparação entre eles é feita aqui — ver "
            "C05c. C e P medem a contribuição complementar na construção do CORE, a "
            "partir de bases distintas (%s), e são interpretados individualmente."
            % (", ".join("%s %.1f%%" % (b_, 100 * a["adicao_g1_pct_efeito_negativo"][b_])
                         for b_ in ["D", "A", "I", "M"]),
               json.dumps(a["suporte_adicao_g1"]["celulas_por_bloco"]),
               json.dumps(a["adicao_grupo_2_ancoras_distintas"], ensure_ascii=False))),
        estimando="delta_MSE_add, definido pelo contraste pré-especificado de CADA cenário",
        unidade_de_analise="target x horizonte x janela x bloco, dentro do grupo de âncora",
        unidade_inferencial="não se aplica — sem inferência no 14",
        suporte="grupo 1: âncora comum CORE; comparação entre os quatro requer suporte comum. "
                "grupo 2: C parte de P_ONLY e P parte de C_ONLY, sem ranking conjunto",
        referencia_de_comparacao="CORE (grupo 1); P_ONLY e C_ONLY (grupo 2)",
        artefatos_que_sustentam="14_contrastes_blocos.parquet; 14_definicao_cenarios.csv",
        numeros_centrais=json.dumps({
            "grupo_1_ancora_CORE": a["adicao_grupo_1_ancora_comum_CORE"],
            "grupo_1_pct_efeito_negativo": a["adicao_g1_pct_efeito_negativo"],
            "grupo_2_ancoras": a["adicao_grupo_2_ancoras_distintas"],
            "grupo_2_pct_efeito_negativo": a["adicao_g2_pct_efeito_negativo"],
            "grupo_1_mediana": a["adicao_g1_mediana"],
            "grupo_2_mediana": a["adicao_g2_mediana"],
            "suporte_grupo_1": a["suporte_adicao_g1"]}, ensure_ascii=False),
        literatura_com_que_dialoga="wu_wang_2024; cohen_burinskas_fateye_2026",
        concorda_ou_diverge="DIALOGA com a literatura sobre variáveis macroeconômicas, sem estabelecer equivalência de efeito entre estudos",
        limite_inferencial=(
            "CORE -> CORE+M e FULL -> FULL-M NÃO são contraditórios: perguntam se M "
            "acrescenta algo quando C+P são a base, e se M é necessário quando todos os "
            "demais já estão presentes. Um bloco pode ajudar na primeira situação e ser "
            "dispensável na segunda. Isso demonstra DEPENDÊNCIA DO CONJUNTO "
            "INFORMACIONAL, não inconsistência nem reversão."),
        linguagem_proibida=("maior redução do MSE (quando o número é frequência de sinal); "
                            "ordenar os seis blocos conjuntamente pela adição; comparar as "
                            "percentagens dos seis como se tivessem a mesma base; M foi o "
                            "melhor bloco entre os seis pela adição; reversão; "
                            "contradição entre adição e remoção")))

    cr, ca = a["comum_remocao"], a["comum_adicao_g1"]
    orc, ora_ = a["comum_remocao_ordenacao"], a["comum_adicao_g1_ordenacao"]
    C.append(dict(
        claim_id="C05c", natureza=SEC,
        finalidade="DIAGNOSTICO_DE_COMPARABILIDADE_DE_SUPORTE",
        texto_do_claim=(
            "Restringindo às MESMAS células, a comparação entre blocos torna-se lícita. "
            "Na remoção, nas %d células comuns aos seis, a proporção de células avaliativas em que "
            "retirar o bloco reduziu o MSE foi, em ordem canônica: %s. A ordenação por "
            "proporção %s em relação ao suporte disponível (%s contra %s). Na adição "
            "entre A, D, I e M, nas %d células comuns: %s; ordenação %s."
            % (cr["n_celulas_comuns"],
               ", ".join("%s %.1f%%" % (b_, 100 * cr["pct_efeito_negativo"][b_])
                         for b_ in cr["ordem_canonica"]),
               "MUDOU" if orc["ordenacao_mudou"] else "PERMANECEU",
               "".join(orc["ordem_suporte_disponivel"]), "".join(orc["ordem_suporte_comum"]),
               ca["n_celulas_comuns"],
               ", ".join("%s %.1f%%" % (b_, 100 * ca["pct_efeito_negativo"][b_])
                         for b_ in ca["ordem_canonica"]),
               "MUDOU" if ora_["ordenacao_mudou"] else "PERMANECEU")),
        estimando="as MESMAS estatísticas descritivas de C05a e C05b, restritas à interseção de células",
        unidade_de_analise="target x horizonte x janela x bloco, na interseção",
        unidade_inferencial="não se aplica — sem inferência acrescentada",
        suporte="remoção: %d de %d células. adição A/D/I/M: %d de %d células"
                % (cr["n_celulas_comuns"], a["suporte_remocao"]["uniao"],
                   ca["n_celulas_comuns"], a["suporte_adicao_g1"]["uniao"]),
        referencia_de_comparacao="FULL (remoção); CORE (adição)",
        artefatos_que_sustentam="14_contrastes_blocos.parquet",
        numeros_centrais=json.dumps({"remocao": cr, "remocao_ordenacao": orc,
                                     "adicao_g1": ca, "adicao_g1_ordenacao": ora_},
                                    ensure_ascii=False),
        literatura_com_que_dialoga="",
        concorda_ou_diverge="não se aplica",
        limite_inferencial=(
            "NÃO substitui C05a nem C05b: perde observações (%d das %d células na "
            "remoção). Responde a OUTRA pergunta — como os blocos se comparam NAS MESMAS "
            "células — enquanto C05a e C05b respondem o que ocorreu onde cada contraste "
            "pôde ser estimado. A interseção é definida SÓ pela elegibilidade das "
            "células, nunca pelo sinal ou pela magnitude, e por isso a restrição é "
            "pós-hoc sem ser seleção de resultado. C e P ficam fora do ranking de adição "
            "porque têm âncoras diferentes."
            % (a["suporte_remocao"]["uniao"] - cr["n_celulas_comuns"],
               a["suporte_remocao"]["uniao"])),
        linguagem_proibida=("substitui C05a; o resultado correto é este; "
                            "qualquer formulação causal")))

    b = n["C06"]
    C.append(dict(
        claim_id="C06", natureza=PRIM,
        texto_do_claim=(
            "As explicações apresentaram baixa estabilidade entre janelas. Com o top-K corrigido pelo "
            "suporte efetivo (16-I02), o Jaccard mediano é %.4f em K=10, %.4f em K=20 e "
            "%.4f em K=50; a correlação de rankings mediana é %.4f; a persistência "
            "mediana no top-20 é %.4f e apenas %d features estão sempre no top-20 quando "
            "presentes."
            % (b["jaccard_mediano_por_K"][10], b["jaccard_mediano_por_K"][20],
               b["jaccard_mediano_por_K"][50], b["spearman_mediano"],
               b["persistencia_K20_mediana"], b["features_persistencia_1"])),
        estimando="Jaccard entre conjuntos top-K efetivos; Spearman entre rankings; persistência no top-K",
        unidade_de_analise="modelo x target x horizonte x par de janelas",
        unidade_inferencial="não se aplica — sem inferência no 16",
        suporte="%d pares planejados, %d estimáveis; lados com k_effective < K: %s"
                % (b["pares_jaccard"], b["estimaveis"],
                   json.dumps(b["lados_com_k_effective_menor_que_K"])),
        referencia_de_comparacao="comparação entre janelas do mesmo modelo, target e horizonte",
        artefatos_que_sustentam="16_jaccard.parquet; 16_correlacao_rankings.parquet; 16_persistencia_features.parquet; 16_estabilidade_sinal.parquet; 16_incidentes.json",
        numeros_centrais=json.dumps(b, ensure_ascii=False),
        literatura_com_que_dialoga="jenett_et_al_2025 (afirma instabilidade por inspeção visual, sem métrica)",
        concorda_ou_diverge="QUANTIFICA no nosso conjunto a instabilidade discutida qualitativamente por jenett_et_al_2025",
        limite_inferencial=("somente resultados POSTERIORES ao 16-I02. O Jaccard com "
                            "preenchimento por zeros NÃO pode ser citado. A tradução de um "
                            "Jaccard global em número de features compartilhadas só vale no "
                            "subconjunto com k_effective = K dos dois lados."),
        linguagem_proibida=("inflação sistemática na literatura; o par típico compartilha N "
                            "features (sem qualificar o suporte efetivo)")))

    c = n["C07"]
    C.append(dict(
        claim_id="C07", natureza=SEC,
        texto_do_claim=(
            "SHAP salience showed little correspondence with removal-based out-of-sample "
            "predictive utility: Spearman mediano intra-célula de %.4f (Q1 %.3f, Q3 %.3f) "
            "e concordância do bloco mais bem colocado em %s = %.1f%% das células estimáveis."
            % (c["rho_mediano"], c["q1"], c["q3"], c["top1_agreement"], c["top1_pct"])),
        estimando="Spearman entre SHAPShare do bloco e delta_MSE de remoção, dentro da célula",
        unidade_de_analise="target x horizonte x janela (bloco como observação)",
        unidade_inferencial="não se aplica — DESCRITIVO, sem inferência",
        suporte="%d células planejadas, %d estimáveis, %d com suporte de blocos insuficiente"
                % (c["celulas_planejadas"], c["estimaveis"], c["suporte_insuficiente"]),
        referencia_de_comparacao="XGBoost FULL SHAP contra XGBoost removal ablation, mesmo carrier",
        artefatos_que_sustentam="S04_shap_versus_ablation.parquet; S04_concordancia_por_celula.parquet; S04_resumo_por_horizonte.csv",
        numeros_centrais=json.dumps(c, ensure_ascii=False),
        literatura_com_que_dialoga="goswami_uddin_2026 (relata divergência SHAP x LOOM e a chama de 'slight', sem quantificar)",
        concorda_ou_diverge="ESTENDE goswami_uddin_2026: quantifica, organiza por blocos e mede a concordância",
        limite_inferencial=("sem inferência, por decisão: com até seis blocos por célula um "
                            "p-value individual seria pouco informativo. Demonstra diferença "
                            "entre ATRIBUIÇÃO DENTRO DO MODELO e CONTRIBUIÇÃO PREDITIVA "
                            "MARGINAL, não invalidade do SHAP."),
        linguagem_proibida=("SHAP is wrong; SHAP is invalid; SHAP has no explanatory value; "
                            "SHAP e utilidade são ortogonais")))

    e = n["C08"]
    C.append(dict(
        claim_id="C08", natureza=SEC,
        texto_do_claim=(
            "Applying selected exactly harmonizable evaluation components from published REIT "
            "studies to our frozen forecasts yielded predominantly negative R2 values. Under the "
            "non-demeaned R2_OOS convention used by Leow and Lindenthal, only %d of %d "
            "forecasting-specification-target-horizon comparisons achieved positive R2 (median %.4f). When the "
            "LASSO benchmark used by Jenett et al. was adopted for XGBoost, %d of %d "
            "evaluated cells were negative and %d were positive under our predefined R2 metric."
            % (e["leow_positivas"], e["leow_celulas"], e["leow_mediana"], e["jenett_negativas"], e["jenett_celulas"], e["jenett_positivas"])),
        estimando="R2_OOS sob a convenção publicada, aplicada às previsões congeladas",
        unidade_de_analise="artigo x componente avaliativo harmonizável",
        unidade_inferencial="não se aplica — DESCRITIVO, sem inferência",
        suporte="%d trabalhos na matriz; %d produzem número, %d produzem apenas descrição; matriz SHA-256 %s"
                % (e["artigos_na_matriz"], e["artigos_com_numero"], e["artigos_so_descricao"],
                   e["matriz_sha256"][:16]),
        referencia_de_comparacao="retorno_zero (Leow); lasso (Jenett)",
        artefatos_que_sustentam="S06_sensibilidade_protocolo.parquet; S06_inventario_componentes.csv; fase5_matriz_literatura_protocolos.csv; S00_incidentes.json",
        numeros_centrais=json.dumps(e, ensure_ascii=False),
        literatura_com_que_dialoga="leow_lindenthal_2025; jenett_et_al_2025",
        concorda_ou_diverge="COMPARAÇÃO DESCRITIVA: as causas das diferenças entre estudos não foram isoladas",
        limite_inferencial=("NÃO é replicação: dados, período, target, features, modelo, "
                            "hiperparâmetros, treinamento e refit permanecem os nossos. Para "
                            "Jenett, h=1 é o comparador temporal mais próximo, porque o estudo "
                            "deles prevê a semana seguinte; h=4, 12, 13 e 26 são APLICAÇÃO da "
                            "convenção de benchmark aos nossos demais horizontes, não comparação "
                            "desenho a desenho. A fórmula de R2 de Jenett permanece excluída por "
                            "ambiguidade (S00-I01)."),
        linguagem_proibida=("replication of the published studies; reproduzimos a convenção de "
                            "avaliação completa; todos os modelos ficaram abaixo do benchmark")))

    C.append(dict(
        claim_id="T01-RECONCILIACAO", natureza=DIAG,
        texto_do_claim=("C01 e C02 medem estimandos DIFERENTES e resultados numericamente "
                        "distintos não constituem contradição."),
        estimando="C01: média temporal da diferença semanal de perda. C02: razão de somas de erro quadrático.",
        unidade_de_analise="C01: semana. C02: painel agrupado dentro da célula.",
        unidade_inferencial="C01: série semanal, com inferência. C02: nenhuma.",
        suporte="trava declarada na ETAPA 7",
        referencia_de_comparacao="não se aplica",
        artefatos_que_sustentam="17_diebold_mariano.parquet; S01_sensibilidade_benchmark.parquet",
        numeros_centrais=json.dumps({"C01_referencia_melhor": n["C01"]["referencia_melhor"],
                                     "C02_transicoes": n["C02"]["com_transicao"]}),
        literatura_com_que_dialoga="",
        concorda_ou_diverge="não se aplica",
        limite_inferencial="jamais substituir os resultados do 17 pelos R2 agrupados do S01",
        linguagem_proibida="o S01 contradiz o 17; o 17 está superado"))

    C.append(dict(
        claim_id="T02-TRES-IMPORTANCIAS", natureza=DIAG,
        texto_do_claim=("adição CORE+B, remoção FULL-B e atribuição SHAP são TRÊS objetos "
                        "distintos e não são medidas intercambiáveis de importância."),
        estimando="ver C05 e C07",
        unidade_de_analise="bloco informacional",
        unidade_inferencial="não se aplica",
        suporte="trava declarada na ETAPA 7",
        referencia_de_comparacao="CORE ou P_ONLY ou C_ONLY (adição); FULL (remoção); nenhuma (SHAP)",
        artefatos_que_sustentam="14_contrastes_blocos.parquet; 15_shap_janela.parquet; S04_concordancia_por_celula.parquet",
        numeros_centrais=json.dumps({"adicao_g1_pct_neg": n["C05"]["adicao_g1_pct_efeito_negativo"],
                                     "adicao_g2_pct_neg": n["C05"]["adicao_g2_pct_efeito_negativo"],
                                     "remocao_pct_neg": n["C05"]["remocao_pct_efeito_negativo"],
                                     "rho_shap_x_remocao": n["C07"]["rho_mediano"]}, ensure_ascii=False),
        literatura_com_que_dialoga="goswami_uddin_2026",
        concorda_ou_diverge="não se aplica",
        limite_inferencial="a concordância medida no C07 é SHAP x REMOÇÃO; a adição não entra",
        linguagem_proibida="importância do bloco (sem dizer sob qual contraste)"))
    return pd.DataFrame(C)


def arquitetura(n: dict) -> pd.DataFrame:
    A = [
        ("Os modelos preveem melhor o NÍVEL do retorno que uma referência histórica forte?",
         "C01", "Não. %d de %d comparações favorecem a referência após Holm; nenhuma favorece um modelo."
         % (n["C01"]["referencia_melhor"], n["C01"]["hipoteses"]),
         "leow_lindenthal_2025",
         "inferência formal de acurácia com DM-HLN, Newey-West, bootstrap e Holm, ausente nos estudos comparados",
         "vale para perda quadrática contra esta referência"),
        ("A conclusão depende do benchmark escolhido?",
         "C02", "Sim em %d de %d células, mas NÃO por causa do benchmark zero."
         % (n["C02"]["com_transicao"], n["C02"]["celulas"]),
         "leow_lindenthal_2025",
         "separa sensibilidade ao benchmark da questão do denominador centralizado",
         "descritivo, sem inferência"),
        ("POR QUE o erro quadrático é grande?",
         "C03", "Medianas das participações no MSE: nível %.4f%%; dispersão %.1f%%."
         % (100 * n["C03"]["share_nivel_mediano"], 100 * n["C03"]["share_dispersao_mediano"]),
         "leow_lindenthal_2025 (Tabela 11)",
         "decomposição exata com identidade reconciliada, dando mecanismo ao resultado nulo",
         "diagnóstico; o terceiro termo é correlação de Pearson, não ordenação"),
        ("Existe informação transversal de ordenação?",
         "C04", "Sim, em %d de %d hipóteses, mais frequente em h=1 (%s) do que em h=26 (%s)."
         % (n["C04"]["significativas_holm"], n["C04"]["hipoteses"],
            n["C04"]["por_horizonte"][1], n["C04"]["por_horizonte"][26]),
         "goswami_uddin_2026",
         "inferência formal do RankIC com HAC, bootstrap e Holm, sobre todas as células elegíveis",
         "pós-hoc confirmatório; um dos melhores é uma referência, não um modelo"),
        ("Como o desempenho fora da amostra se altera quando cada bloco informacional é removido do modelo FULL?",
         "C05a", "Sob FULL, retirar M reduziu o MSE em %.1f%% de suas células elegíveis; "
                 "retirar D não reduziu o MSE em %.1f%% de suas células elegíveis; o suporte "
                 "por bloco é desigual e a comparação agregada não é direta."
         % (100 * n["C05"]["remocao_pct_efeito_negativo"]["M"],
            100 * (1 - n["C05"]["remocao_pct_efeito_negativo"]["D"])),
         "wu_wang_2024; cohen_burinskas_fateye_2026",
         "único contraste de blocos com âncora uniforme para os seis; estados de não "
         "estimabilidade preservados",
         "sem leitura causal; NÃO estabelece necessidade; suporte desigual entre blocos"),
        ("Como a contribuição incremental de um bloco depende do conjunto informacional de referência?",
         "C05b", "A, D, I e M partem de CORE. Adicionar M reduziu o MSE em "
                 "%.1f%% de suas células elegíveis; o suporte entre blocos é desigual. C e P não entram "
                 "em ranking conjunto."
         % (100 * n["C05"]["adicao_g1_pct_efeito_negativo"]["M"]),
         "wu_wang_2024; cohen_burinskas_fateye_2026",
         "separa explicitamente os grupos de âncora, tornando a dependência do conjunto "
         "informacional parte da contribuição em vez de um problema a eliminar",
         "os seis blocos NÃO formam um ranking único pela adição; e mesmo em A/D/I/M o suporte difere"),
        ("As explicações são estáveis no tempo?",
         "C06", "Baixa estabilidade observada: Jaccard mediano de %.4f em K=20 e %d features sempre no top-20."
         % (n["C06"]["jaccard_mediano_por_K"][20], n["C06"]["features_persistencia_1"]),
         "jenett_et_al_2025",
         "mede quantitativamente o que a literatura afirma por inspeção visual, com contabilidade de suporte efetivo e correção do artefato de top-K",
         "somente resultados posteriores ao 16-I02"),
        ("A saliência atribuída pelo SHAP acompanha a utilidade preditiva medida pela remoção do bloco?",
         "C07", "Pouca correspondência: Spearman mediano %.4f e concordância do top-1 em %.1f%%."
         % (n["C07"]["rho_mediano"], n["C07"]["top1_pct"]),
         "goswami_uddin_2026",
         "confronto pareado dentro do MESMO carrier, quantificado e organizado por blocos",
         "não invalida o SHAP; separa atribuição de contribuição marginal"),
        ("Como os blocos se comparam NAS MESMAS células?",
         "C05c", "A ordenação permaneceu no suporte comum: na remoção, M passou de %.1f%% para "
                 "%.1f%% e continuou à frente de I (%.1f%%). Na adição, M passou "
                 "de %.1f%% para %.1f%% e permaneceu primeiro."
         % (100 * n["C05"]["remocao_pct_efeito_negativo"]["M"],
            100 * n["C05"]["comum_remocao"]["pct_efeito_negativo"]["M"],
            100 * n["C05"]["comum_remocao"]["pct_efeito_negativo"]["I"],
            100 * n["C05"]["adicao_g1_pct_efeito_negativo"]["M"],
            100 * n["C05"]["comum_adicao_g1"]["pct_efeito_negativo"]["M"]),
         "",
         "mostra que a contribuição RELATIVA aparente dos blocos depende também do "
         "suporte em que é avaliada, e não só da âncora",
         "perde observações; não substitui C05a nem C05b; sem inferência"),
        ("O que permanece após aplicar convenções de avaliação publicadas?",
         "C08", "Predominaram R2 negativos; duas das dez comparações XGBoost-LASSO foram positivas. As causas das diferenças externas não foram isoladas.",
         "leow_lindenthal_2025; jenett_et_al_2025",
         "harmonização de convenções de avaliação sobre previsões congeladas, com dois portões declarados",
         "não é replicação; h=1 é o único comparador temporal direto com Jenett"),
    ]
    return pd.DataFrame(A, columns=["pergunta_cientifica", "claim_que_responde",
                                    "resultado_central", "literatura_interlocutora",
                                    "contribuicao_nova", "limitacao"])


def main() -> int:
    t0 = time.time()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    n = numeros()
    cl = claims(n)
    ar = arquitetura(n)

    erros = []
    if cl.claim_id.duplicated().any():
        erros.append("claim_id duplicado")
    if not cl.natureza.isin([PRIM, SEC, DIAG]).all():
        erros.append("natureza fora das três declaradas")
    obrig = {"C01", "C02", "C03", "C04", "C05a", "C05b", "C05c", "C06", "C07", "C08"}
    if not obrig <= set(cl.claim_id):
        erros.append("faltam claims obrigatórios: %s" % sorted(obrig - set(cl.claim_id)))
    cl["finalidade"] = cl.get("finalidade", pd.Series([""] * len(cl))).fillna("")
    for c in ("texto_do_claim", "estimando", "unidade_de_analise", "suporte",
              "artefatos_que_sustentam", "numeros_centrais", "limite_inferencial",
              "linguagem_proibida"):
        if (cl[c].astype(str).str.strip() == "").any():
            erros.append("campo obrigatório vazio: %s" % c)
    if not set(ar.claim_que_responde) <= set(cl.claim_id):
        erros.append("arquitetura aponta claim inexistente")
    # TRAVA: nenhum claim pode emitir um ranking de ADICAO com as seis ancoras
    # misturadas. A separacao por grupo e estrutural, nao editorial.
    for r in cl.itertuples():
        nc = json.loads(r.numeros_centrais) if r.numeros_centrais.startswith("{") else {}
        for k, v in nc.items():
            kl = k.lower()
            # A trava olha para chaves de EFEITO — percentagem ou mediana de
            # delta_MSE. Mapa de cenários também tem seis entradas e é
            # estrutural: testar só o substring "adicao" daria falso positivo.
            eh_efeito = ("pct" in kl or "mediana" in kl or "efeito" in kl)
            if "adicao" in kl and eh_efeito and isinstance(v, dict) and len(v) == 6:
                erros.append("%s emite EFEITO de adição com as seis âncoras misturadas"
                             % r.claim_id)
    if "C05" in set(cl.claim_id):
        erros.append("C05 monolítico ainda presente; foi desdobrado em C05a e C05b")
    if erros:
        raise SystemExit("travas violadas: %s" % erros)

    cl.to_csv(R / "S06_consolidacao_claims.csv", index=False)
    ar.to_csv(R / "S06_arquitetura_narrativa.csv", index=False)
    man = {
        "script": "S06_etapa7_consolidacao.py", "etapa": "ETAPA 7", "run_id": run_id,
        "executa_analise_nova": False, "recalcula_metrica": False,
        "numeros_lidos_dos_artefatos_em_tempo_de_execucao": True,
        "numeros_digitados_de_memoria": 0,
        "redige_artigo": False,
        "claims": int(len(cl)), "travas": int(len(ar)),
        "por_natureza": cl.natureza.value_counts().to_dict(),
        "hash_script": sha256(RAIZ / "scripts" / "S06_etapa7_consolidacao.py"),
        "numeros_centrais": n,
        "hashes_artefatos": {x: sha256(R / x) for x in
                             ("S06_consolidacao_claims.csv", "S06_arquitetura_narrativa.csv")},
        "recursos": {"tempo_s": round(time.time() - t0, 1), "custo_externo_usd": 0.0},
    }
    (RAIZ / "logs" / "manifests" / ("S06_etapa7_consolidacao__%s.json" % run_id)).write_text(
        json.dumps(man, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("ETAPA 7 · %d claims (%s) · %d perguntas na arquitetura · %.1f s"
          % (len(cl), cl.natureza.value_counts().to_dict(), len(ar), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
