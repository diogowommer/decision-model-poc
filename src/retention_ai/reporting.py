"""Render the synthetic experiment as reviewable Markdown and CSV artifacts."""

import csv
from pathlib import Path

from retention_ai.config import RISKS, write_json


def write_reports(directory: Path, report: dict) -> None:
    write_json(directory / "evaluation.json", report)
    rows = report["cases"]
    with (directory / "evaluation.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "case_id",
                "expected_risk",
                "suggested_risk",
                "baseline_risk",
                "status",
                "review_required",
                "reason",
                "latency_ms",
            ],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)
    metrics = report["metrics"]["laya"]
    baseline = report["metrics"]["baseline"]
    model = report["metadata"]["model"]
    lines = [
        f"# Avaliação — VIP Traffic Light — {model.get('profile', 'general')} — "
        f"{report['metadata']['rule_version']}",
        "",
        f"Executado em UTC: {report['executed_at']}",
        "",
        "Somente dados sintéticos. Rubrica provisória; avaliação exploratória, sem teste cego.",
        "Os exemplos e a baseline foram criados para este experimento. Não demonstram qualidade",
        "em produção nem probabilidade de churn futuro. Nenhum resultado libera verde automático.",
        "",
        "## Configuração",
        "",
        f"- Modelo: `{model['repo_id']}`; engine `{model['engine']}`.",
        f"- Revisão: `{model['revision']}`.",
        f"- Laya: `{model['laya_version']}`; device real: `{model['actual_device']}`; "
        f"threads: {model['threads']}.",
        f"- Python: {report['metadata']['python']}; máquina: {report['metadata']['platform']}.",
        f"- Rubrica: `{report['metadata']['rule_version']}`; "
        f"SHA-256 `{report['metadata']['rule_hash']}`.",
        f"- Perguntas: `{report['metadata']['question_set_version']}`; "
        f"SHA-256 `{report['metadata']['question_hash']}`.",
        "- Quatro cores confirmadas na planning; definições por cor são propostas de engenharia.",
        "- A baseline keyword-v1 foi mantida como comparador fixo, sem ajuste aos novos exemplos.",
        f"- Dataset SHA-256: `{report['metadata']['dataset_hash']}`.",
        f"- Limite conservador do estado: {model['state_token_budget']} tokens; "
        f"max_len={model['max_len']}, head_max_len={model['head_max_len']}.",
        "",
        "## Resultados",
        "",
        "| Métrica | Laya | Baseline determinística |",
        "|---|---:|---:|",
        f"| Casos com cor esperada | {metrics['n_labeled']} | {baseline['n_labeled']} |",
        f"| Acurácia | {metrics['accuracy']:.1%} | {baseline['accuracy']:.1%} |",
        f"| Macro F1 (quatro cores) | {metrics['macro_f1']:.3f} | {baseline['macro_f1']:.3f} |",
        f"| Red classificado como Green | {metrics['red_to_green']} | {baseline['red_to_green']} |",
        f"| Não-verde classificado como Green | {metrics['non_green_to_green']} | "
        f"{baseline['non_green_to_green']} |",
        f"| Sem cor em caso rotulado | {metrics['unknown_on_labeled']} | "
        f"{baseline['unknown_on_labeled']} |",
        "",
        f"Entre os {metrics['n_predicted_green']} resultados Green, "
        f"{metrics['non_green_to_green']} eram não-verdes segundo os rótulos provisórios.",
        f"Recall de não-verdes do classificador: {metrics['non_green_classification_recall']:.1%} "
        f"(N={metrics['n_risky']}). Esse número é distinto do roteamento para revisão.",
        "",
        "Casos sem evidência são avaliados separadamente, sem criar uma quinta cor de negócio.",
        "",
        f"- Sem evidência: {report['metrics']['unknown_cases']}; corretamente sem cor: "
        f"{report['metrics']['unknown_correct']}.",
        f"- Falhas: {report['metrics']['failures']}; revisão humana: "
        f"{report['metrics']['review_rate']:.0%}; verdes automáticos: 0.",
        "- O recall do roteamento é 100% por construção (todos vão à revisão); "
        "isso não demonstra economia ou qualidade do classificador.",
        f"- Red preventivo sem pedido explícito: "
        f"{report['metrics']['preventive_red']['correct']}/"
        f"{report['metrics']['preventive_red']['n']} classificados como Red; "
        f"{report['metrics']['preventive_red']['missed_green']} classificados como Green.",
        "",
        "### Precision, recall e F1 por cor (Laya)",
        "",
        "| Cor | Precision | Recall | F1 | N |",
        "|---|---:|---:|---:|---:|",
    ]
    for key in RISKS:
        item = metrics["per_color"][key]
        lines.append(
            f"| {key} | {item['precision']:.3f} | {item['recall']:.3f} | "
            f"{item['f1']:.3f} | {item['support']} |"
        )
    labels = metrics["confusion_labels"]
    lines += [
        "",
        "### Matriz de confusão (esperado nas linhas, obtido nas colunas)",
        "",
        "| Esperado | " + " | ".join(labels) + " |",
        "|---|" + "---:|" * len(labels),
    ]
    for label, counts in zip(labels, metrics["confusion_matrix"], strict=False):
        lines.append(f"| {label} | " + " | ".join(map(str, counts)) + " |")
    perf = report["performance"]
    prob = report["metrics"]["probabilities"]
    lines += [
        "",
        "## Tempo e probabilidades",
        "",
        f"- Carregamento do modelo, incluindo verificação de hashes: {model['load_ms']:.1f} ms.",
        f"- Primeiro forward/warm-up: {perf['warmup_ms']:.1f} ms.",
        f"- Avaliações após warm-up (N={perf['n_inferences']}): p50 "
        f"{perf['p50_ms']:.1f} ms; p95 {perf['p95_ms']:.1f} ms.",
        f"- Brier multiclasses: {prob['brier_multiclass']}; ECE em 10 bins: "
        f"{prob['ece_10_bins']} (N={prob['n']}; apenas descritivos).",
        "- Custo monetário e carga concorrente não foram medidos nesta etapa.",
        "",
        "## Casos",
        "",
        "| ID | Esperado | Laya | Baseline | Resultado | ms |",
        "|---|---|---|---|---|---:|",
    ]
    for row in rows:
        match = row["expected_risk"] == row["suggested_risk"] and row["status"] != "failed"
        lines.append(
            f"| {row['case_id']} | {row['expected_risk'] or 'sem cor'} | "
            f"{row['suggested_risk'] or 'sem cor'} | {row['baseline_risk'] or 'sem cor'} | "
            f"{'ok' if match else 'REVISAR'} | {row['latency_ms']:.1f} |"
        )
    lines += ["", "## Erros observados", ""]
    errors = [
        row
        for row in rows
        if row["status"] == "failed" or row["expected_risk"] != row["suggested_risk"]
    ]
    if not errors:
        lines.append("Nenhum neste lote pequeno; isso não implica risco zero fora dele.")
    for row in errors:
        lines += [
            f"### {row['case_id']} — esperado {row['expected_risk']}, "
            f"obtido {row['suggested_risk']}",
            "",
            f"Tags: {', '.join(row['tags'])}. Motivo operacional: `{row['reason']}`.",
            "",
            "```text",
            row["state"],
            "```",
            "",
        ]
    lines += ["", "## Avisos do carregamento", ""]
    for warning in model.get("load_warnings", []):
        lines.append(f"- {warning}")
    lines += [
        "- O aviso de temperatura afeta o bucket Choice com 11 ou mais opções; esta execução",
        "  usa quatro opções. As probabilidades continuam sem validação no domínio VIP.",
        "- A tolerância da soma é N × 0,00005 + 1e-9: o provider arredonda cada",
        "  probabilidade para quatro casas decimais. Distribuições inválidas são rejeitadas.",
    ]
    lines += [
        "",
        "## Decisão e próximos passos",
        "",
        "A inferência local pode ser demonstrada se os schemas passam e não há falhas técnicas.",
        "Esta execução não autoriza descarte automático de verdes, integração com dados reais",
        "ou produção. Validar rubrica com o negócio e avaliar casos independentes.",
        "Comparar outro checkpoint/estratégia em um experimento versionado; calibrar somente em",
        "validação e reservar um teste cego antes de qualquer aceite de automação.",
        "",
    ]
    (directory / "evaluation.md").write_text("\n".join(lines))
