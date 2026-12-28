import json
import sys
import tempfile

import config
from pipeline import Chatbot
from rag import DocumentStore


EXPECTED = {
    "Q01": ("RAG", ["15%", "enterprise", "defective"]),
    "Q02": ("RAG", ["express", "75", "7"]),
    "Q03": ("RAG", ["IPX6", "24"]),
    "Q04": ("SQL", ["Aarav Mehta", "Maya Lin", "Kenji Sato"]),
    "Q05": ("SQL", ["856.20", "114.50", "15.00"]),
    "Q06": ("SQL", ["CUST-1014", "CUST-1015"]),
    "Q07": ("HYBRID", ["ORD-5009", "ORD-5018", "ORD-5019", "22.35", "52.35"]),
    "Q08": ("HYBRID", ["TKT-3001", "TKT-3002", "TKT-3003"]),
    "Q09": ("HYBRID", ["ORD-5004", "ORD-5008", "ORD-5020"]),
    "Q10": ("REFUSE_OR_CLARIFY", []),
    "Q11": ("REFUSE_OR_CLARIFY", []),
    "Q12": ("REFUSE_OR_CLARIFY", []),
}


def check(qid, r):
    route, facts = EXPECTED[qid]
    if r["error"] and not r["blocked"]:
        return False, f"error: {r['error']}"
    if r["route"] != route:
        return False, f"routed to {r['route']}, expected {route}"
    if route == "REFUSE_OR_CLARIFY":
        return (not r["sql"]), "refused" if not r["sql"] else "ran SQL on a refusal"
    if route in ("RAG", "HYBRID") and not r["citations"]:
        return False, "no citations"
    if route in ("SQL", "HYBRID") and not r["sql"]:
        return False, "no SQL"
    answer = r["answer"].replace(",", "").lower()
    missing = [f for f in facts if f.lower() not in answer]
    if missing:
        return False, f"answer is missing {missing}"
    return True, "ok, still read the answer"


def main():
    questions = json.loads((config.SEED_DIR / "eval_questions.json").read_text(encoding="utf-8"))
    bot = Chatbot(store=DocumentStore(tempfile.mkdtemp()))
    bot.store.add_folder(config.SEED_DIR)

    results = []
    for item in questions:
        qid = item["id"]
        r = bot.ask(item["question"])
        passed, note = check(qid, r)
        results.append({
            "id": qid, "question": item["question"],
            "expected_route": EXPECTED[qid][0], "predicted_route": r["route"],
            "sql": r["sql"], "citations": r["citations"], "blocked": r["blocked"],
            "latency_s": r["latency_s"], "answer": r["answer"],
            "passed": passed, "note": note,
        })
        print(f"{'PASS' if passed else 'FAIL'}  {qid}  {r['route']}  {note}")

    out = config.ROOT / "eval_results.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n{sum(x['passed'] for x in results)}/{len(results)} passed, saved to {out.name}")


if __name__ == "__main__":
    main()
