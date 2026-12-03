"""Compare frozen predictions only where IDs, normalized inputs and gold labels match."""

import argparse
import json
from pathlib import Path

from retention_ai.config import LOCAL_REPORTS, ROOT
from retention_ai.evaluation import classification_metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, default=ROOT / "reports/initial/evaluation.json")
    parser.add_argument("--after", type=Path, default=LOCAL_REPORTS / "evaluation.json")
    parser.add_argument("--output", type=Path, default=LOCAL_REPORTS / "comparison.md")
    args = parser.parse_args()
    before = json.loads(args.before.read_text())
    after = json.loads(args.after.read_text())
    old_rows = {case["case_id"]: case for case in before["cases"]}
    pairs = [
        (old_rows[case["case_id"]], case)
        for case in after["cases"]
        if case["case_id"] in old_rows
        and case["expected_risk"] is not None
        and old_rows[case["case_id"]]["expected_risk"] == case["expected_risk"]
        and old_rows[case["case_id"]]["state"] == case["state"]
    ]
    if not pairs:
        raise SystemExit("No comparable labeled cases")
    old = classification_metrics([a for a, _ in pairs], "suggested_risk")
    new = classification_metrics([b for _, b in pairs], "suggested_risk")
    old_version, new_version = [item["metadata"]["rule_version"] for item in (before, after)]
    old_name, new_name = [item["metadata"]["model"]["repo_id"] for item in (before, after)]
    different_models = old_name != new_name
    if different_models:
        for key in (
            "rule_hash",
            "question_hash",
            "dataset_hash",
            "normalization",
            "routing_policy",
        ):
            if before["metadata"][key] != after["metadata"][key]:
                raise SystemExit(f"Model comparison requires identical {key}")
    old_label = f"{old_name} ({old_version})"
    new_label = f"{new_name} ({new_version})"
    lines = [
        f"# Comparação {old_label} → {new_label}",
        "",
        "Comparação restrita aos casos com mesmo ID, texto normalizado e rótulo esperado.",
        (
            "Comparação entre checkpoints com a mesma rubrica, perguntas, dataset e política."
            if different_models
            else "A rubrica e as instruções mudaram entre as versões."
        ),
        "Os casos são exploratórios, reutilizados; não são um teste independente ou cego.",
        "",
        f"Casos rotulados comparáveis: {len(pairs)}.",
        "",
        f"| Métrica nos mesmos casos | {old_label} | {new_label} |",
        "|---|---:|---:|",
        f"| Acurácia | {old['accuracy']:.1%} | {new['accuracy']:.1%} |",
        f"| Macro F1 | {old['macro_f1']:.3f} | {new['macro_f1']:.3f} |",
        f"| Não-verde → Green | {old['non_green_to_green']} | {new['non_green_to_green']} |",
        f"| Red → Green | {old['red_to_green']} | {new['red_to_green']} |",
        "",
        "## Classificações alteradas",
        "",
        "| Caso | Esperado | Antes | Depois |",
        "|---|---|---|---|",
    ]
    changed = [(a, b) for a, b in pairs if a["suggested_risk"] != b["suggested_risk"]]
    for a, b in changed:
        lines.append(
            f"| {a['case_id']} | {a['expected_risk']} | "
            f"{a['suggested_risk']} | {b['suggested_risk']} |"
        )
    lines += [
        "",
        "## Novos casos",
        "",
        "Os novos exemplos incluem a regressão Yellow reportada pelo usuário e dois casos",
        "Red preventivos sem pedido explícito de cancelamento. Eles fazem parte da exploração",
        "da nova rubrica; não foram mantidos cegos durante seu desenho.",
        "",
        "A correção alinha o contrato e os critérios; não implica melhoria da qualidade do modelo.",
        "Todos os resultados continuam exigindo revisão humana.",
        "",
    ]
    if different_models:
        lines += [
            "## Configuração e tempo",
            "",
            "Os checkpoints usam seus limites nativos de contexto/head. Os textos e as perguntas",
            "são os mesmos; essa comparação inclui a configuração nativa de cada checkpoint.",
            "Latências medidas em execuções separadas; não é um teste de carga concorrente.",
            "",
            "| Configuração | Geral | Typed Decisions |",
            "|---|---:|---:|",
        ]
        for key in ("max_len", "head_max_len", "state_token_budget"):
            lines.append(
                f"| {key} | {before['metadata']['model'][key]} | "
                f"{after['metadata']['model'][key]} |"
            )
        for key in ("p50_ms", "p95_ms"):
            lines.append(
                f"| {key} | {before['performance'][key]:.1f} | {after['performance'][key]:.1f} |"
            )
        lines.append("")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines))
    print(f"{len(pairs)} comparable cases: accuracy {old['accuracy']:.1%} -> {new['accuracy']:.1%}")
    print(f"Comparison: {args.output}")


if __name__ == "__main__":
    main()
