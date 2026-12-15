#!/usr/bin/env python3
"""Avaliacao automatica do P3 (Document Intake).

Para cada recibo do ground_truth.json:
  1. apaga a linha antiga do banco (para poder reprocessar)
  2. envia o arquivo ao webhook com o nome eval_<arquivo> (assim nao vai ao Slack)
  3. espera a linha aparecer no Postgres
  4. compara campo a campo com o gabarito
No fim grava results.json e results.md e imprime o placar.

Uso (na raiz do repo):
  read -s "WEBHOOK_TOKEN?Token: " && export WEBHOOK_TOKEN
  python3 eval/p3/run_eval_p3.py
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EVAL_DIR = REPO / "eval" / "p3"
COMPOSE_DIR = REPO / "n8n"
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "http://localhost:5678/webhook/doc-intake")
TIMEOUT_S = 90
FIELDS = ["issuer", "date", "total", "items", "status", "reasons"]


def psql(sql):
    """Roda uma query no Postgres do Docker e devolve o texto da saida."""
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres",
         "psql", "-U", "p3", "-d", "p3", "-t", "-A", "-c", sql],
        cwd=COMPOSE_DIR, capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"psql falhou: {result.stderr.strip()}")
    return result.stdout.strip()


def send_file(path, upload_name, token):
    """Envia o arquivo ao webhook. O token vai por stdin, nunca na linha de comando."""
    result = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
         "-X", "POST", WEBHOOK_URL, "-H", "@-",
         "-F", f"recibo=@{path};filename={upload_name}"],
        input=f"X-Webhook-Token: {token}\n", capture_output=True, text=True,
    )
    return result.stdout.strip()


def wait_for_row(upload_name):
    """Espera a linha do documento aparecer no banco (ou desiste no TIMEOUT_S)."""
    sql = (
        "SELECT row_to_json(t) FROM ("
        "SELECT issuer, doc_date::text AS date, total::float AS total, "
        "items, status, reasons, cost_usd::float AS cost_usd "
        f"FROM documents WHERE file_name = '{upload_name}') t;"
    )
    deadline = time.time() + TIMEOUT_S
    while time.time() < deadline:
        out = psql(sql)
        if out:
            return json.loads(out.splitlines()[0])
        time.sleep(3)
    return None


def amounts(items):
    return sorted(round(float(i.get("amount") or 0), 2) for i in (items or []))


def compare(expected, got):
    """Devolve {campo: True/False} comparando o resultado com o gabarito."""
    exp_total, got_total = expected["total"], got["total"]
    if exp_total is None or got_total is None:
        total_ok = exp_total is None and got_total is None
    else:
        total_ok = abs(exp_total - got_total) < 0.01
    return {
        "issuer": got["issuer"] == expected["issuer"],
        "date": got["date"] == expected["date"],
        "total": total_ok,
        "items": amounts(got["items"]) == amounts(expected["items"]),
        "status": got["status"] == expected["status"],
        "reasons": set(got["reasons"] or []) == set(expected["reasons"]),
    }


def main():
    token = os.environ.get("WEBHOOK_TOKEN")
    if not token:
        sys.exit("Defina WEBHOOK_TOKEN antes (read -s ... && export WEBHOOK_TOKEN).")

    cases = json.loads((EVAL_DIR / "ground_truth.json").read_text(encoding="utf-8"))
    results = []
    for case in cases:
        name = case["file"]
        upload_name = f"eval_{name}"
        if not re.fullmatch(r"eval_[A-Za-z0-9_.-]+", upload_name):
            sys.exit(f"Nome de arquivo invalido: {name}")

        psql(f"DELETE FROM documents WHERE file_name = '{upload_name}';")
        http = send_file(EVAL_DIR / name, upload_name, token)
        if http != "200":
            results.append({"file": name, "kind": case["kind"], "error": f"HTTP {http}"})
            print(f"{name}: ERRO HTTP {http}")
            continue

        got = wait_for_row(upload_name)
        if got is None:
            results.append({"file": name, "kind": case["kind"], "error": "timeout sem linha no banco"})
            print(f"{name}: ERRO timeout")
            continue

        checks = compare(case["expected"], got)
        results.append({"file": name, "kind": case["kind"], "checks": checks,
                        "expected": case["expected"], "got": got})
        print(f"{name} ({case['kind']}): {'OK' if all(checks.values()) else 'FALHOU ' + str([k for k, v in checks.items() if not v])}")

    scored = [r for r in results if "checks" in r]
    n = len(results)
    per_field = {f: sum(r["checks"][f] for r in scored) for f in FIELDS}
    perfect = sum(all(r["checks"].values()) for r in scored)
    costs = [r["got"]["cost_usd"] for r in scored if r["got"].get("cost_usd") is not None]
    total_cost = sum(costs)
    avg_cost = total_cost / len(costs) if costs else 0

    summary = {
        "documents": n,
        "perfect": perfect,
        "errors": n - len(scored),
        "per_field_correct": per_field,
        "total_cost_usd": round(total_cost, 6),
        "avg_cost_usd": round(avg_cost, 6),
    }
    (EVAL_DIR / "results.json").write_text(
        json.dumps({"summary": summary, "cases": results}, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["# P3 evaluation results", "",
             f"Documents: {n} | Fully correct: {perfect}/{n} | Errors: {n - len(scored)}", "",
             "| Field | Correct |", "|---|---|"]
    lines += [f"| {f} | {per_field[f]}/{n} |" for f in FIELDS]
    lines += ["", f"Cost: total US${total_cost:.6f} | average US${avg_cost:.6f} per document", "",
              "## Failures", ""]
    failed = [r for r in results if "checks" not in r or not all(r["checks"].values())]
    if not failed:
        lines.append("None.")
    for r in failed:
        if "error" in r:
            lines.append(f"- {r['file']} ({r['kind']}): {r['error']}")
        else:
            bad = [k for k, v in r["checks"].items() if not v]
            lines.append(f"- {r['file']} ({r['kind']}): wrong {', '.join(bad)}")
    (EVAL_DIR / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nPlacar: {perfect}/{n} documentos 100% certos | campos: {per_field}")
    print(f"Custo medio: US${avg_cost:.6f} por documento")


if __name__ == "__main__":
    main()
