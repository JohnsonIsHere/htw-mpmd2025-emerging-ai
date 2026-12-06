"""Role D: AI judge on the final-50 answers, to compare with the 450 blind human labels.

    uv run python scripts/judge.py --limit 3          # test on 3 answers first
    uv run python scripts/judge.py                    # all 450, with the gold answer
    uv run python scripts/judge.py --no-reference     # all 450, without the gold answer
    uv run python scripts/judge.py --ollama qwen2.5:7b --limit 3   # local model via Ollama, no key

Then compare with the humans (agreement.py is unchanged; the run name is put in the variant column
so that V2 gold and V2 dense are not mixed up):

    uv run python scripts/agreement.py --a eval/judge/final50_ai_ref/human_labels.csv \
        --b eval/judge/final50_ai_ref/judge_labels.csv --name-a Humans --name-b "Mistral judge" \
        --out eval/judge/final50_ai_ref

Design (lecture 05 slide 23): the judge is from a different model family than the system under test
(Mistral, not Gemini), it gets the same rules as the human graders (eval/LABELLING_GUIDE.md, read at run
time), temperature 0, and the version that wrote the answer stays hidden, as for the humans.
Reads the five blind sheets in eval/final50_grading/<grader>/ and their label_key.csv.
API key: MISTRAL_API_KEY in .env (git-ignored) or in the environment. Standard library only.
Resumable: answers already in judge_labels.csv are skipped.
"""
import argparse
import csv
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRADING = ROOT / "eval/final50_grading"
GRADERS = ["chang", "tales", "angela", "sujay", "lakshya"]
LABELS = ["correct", "partial", "wrong", "refused_ok", "refused_wrong"]
URL = "https://api.mistral.ai/v1/chat/completions"


def api_key():
    if os.environ.get("MISTRAL_API_KEY"):
        return os.environ["MISTRAL_API_KEY"].strip()
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("MISTRAL_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    import getpass
    k = getpass.getpass("Paste your Mistral API key (it stays hidden), then press Enter: ").strip()
    if not k:
        raise SystemExit("No key given")
    env.write_text(f"MISTRAL_API_KEY={k}\n", encoding="ascii")
    print("Key saved in .env (git-ignored).")
    return k


def items():
    """Every blind row with its run, qid and variant (from label_key.csv)."""
    out = []
    for g in GRADERS:
        key = {r["item"]: r for r in csv.DictReader((GRADING / g / "label_key.csv").open(encoding="utf-8-sig"))}
        for r in csv.DictReader((GRADING / g / "label_sheet.csv").open(encoding="utf-8-sig")):
            k = key[r["item"]]
            out.append({**r, "run": k["run"], "qid": k["qid"], "variant": k["variant"]})
    return out


def prompt(r, reference):
    parts = [f"QUESTION ({r['type']}, {r['lang']}):\n{r['question']}"]
    if reference:
        parts.append(f"GOLD ANSWER (reference, {r.get('gold_section') or 'no section'}):\n{r['gold_answer']}")
    parts.append(f"SYSTEM ANSWER (abstained={r.get('abstained', '')}):\n{r['answer']}")
    if r.get("invalid_citations"):
        parts.append(f"INVALID CITATIONS: {r['invalid_citations']}")
    parts.append(f"CITED TEXT (the pages the answer cites):\n{r.get('cited_text') or '(no citation)'}")
    parts.append('Reply with JSON only: {"label": "correct|partial|wrong|refused_ok|refused_wrong", '
                 '"cited_page_supports_claim": "yes|no|" , "note": "one short sentence why"}. '
                 'cited_page_supports_claim is "" only for refusals; an answer without any citation is "no".')
    return "\n\n".join(parts)


class TierError(Exception):
    pass


MODELS = ["mistral-medium-latest", "mistral-small-latest"]


def pick_model(key, wanted):
    """First model of the list that the account's plan allows."""
    for m in ([wanted] if wanted else MODELS):
        try:
            call(key, m, "Reply with JSON.", '{"ok": true}')
            print(f"judge model: {m}")
            return m
        except TierError:
            print(f"{m} is not in your plan, trying the next one")
    raise SystemExit("None of the models is available on this plan")


def call_ollama(model, system, user):
    """Local model via Ollama (no key, no cost): http://localhost:11434."""
    body = json.dumps({"model": model, "stream": False, "format": "json",
                       "options": {"temperature": 0, "num_ctx": 8192},
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request("http://localhost:11434/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as resp:
            return json.loads(resp.read())["message"]["content"]
    except urllib.error.URLError as e:
        raise SystemExit(f"Ollama not reachable ({e}). Is the Ollama app running and the model pulled?")


def call(key, model, system, user):
    body = json.dumps({"model": model, "temperature": 0, "response_format": {"type": "json_object"},
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}).encode()
    for attempt in range(6):
        req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {key}",
                                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read())["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            msg = e.read()[:300]
            if e.code == 403 and b"tier" in msg:
                raise TierError(msg)
            raise SystemExit(f"API error {e.code}: {msg!r}")
        except (urllib.error.URLError, TimeoutError):
            time.sleep(5 * (attempt + 1))
    raise SystemExit("API did not answer after 6 tries; run again later, finished answers are kept")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="", help="default: first of mistral-medium-latest, mistral-small-latest your plan allows")
    ap.add_argument("--ollama", default="", help="use a local Ollama model instead of Mistral, e.g. qwen2.5:7b")
    ap.add_argument("--no-reference", action="store_true", help="hide the gold answer from the judge")
    ap.add_argument("--limit", type=int, default=0, help="only the first N answers (for a test)")
    ap.add_argument("--pause", type=float, default=1.2, help="seconds between calls (free tier: 1 per second)")
    a = ap.parse_args()

    reference = not a.no_reference
    tag = ("qwen_" if a.ollama else "") + ("ref" if reference else "noref")
    out = ROOT / "eval/judge" / f"final50_ai_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    guide = (ROOT / "eval/LABELLING_GUIDE.md").read_text(encoding="utf-8")
    system = ("You grade answers of a retrieval assistant on HTW Berlin exam rules. Follow this labelling guide "
              "exactly, as the human graders did. You do not know which system version wrote the answer.\n\n" + guide)
    if not reference:
        system += ("\n\nIn this run you get NO gold answer. Judge from the question and the cited text alone; "
                   "if the cited text does not let you decide, say so in the note and choose the closest label.")

    rows = items()
    if a.limit:
        rows = rows[: a.limit]
    path = out / "judge_labels.csv"
    cols = ["item", "run", "qid", "variant", "label", "cited_page_supports_claim", "note", "labelled_by"]
    done = {r["item"] for r in csv.DictReader(path.open(encoding="utf-8"))} if path.exists() else set()
    if a.ollama:
        key, model = None, a.ollama
    else:
        key = api_key()
        model = pick_model(key, a.model)
    t0 = time.time()
    with path.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if not done:
            w.writeheader()
        for i, r in enumerate(rows, 1):
            if r["item"] in done:
                continue
            raw = (call_ollama(model, system, prompt(r, reference)) if a.ollama
                   else call(key, model, system, prompt(r, reference)))
            try:
                j = json.loads(raw)
            except json.JSONDecodeError:
                j = {"label": "", "note": raw[:300]}
            label = str(j.get("label", "")).strip()
            sup = str(j.get("cited_page_supports_claim", "")).strip().lower()
            w.writerow({"item": r["item"], "run": r["run"], "qid": r["qid"], "variant": r["run"],
                        "label": label if label in LABELS else "",
                        "cited_page_supports_claim": sup if sup in ("yes", "no") else "",
                        "note": (j.get("note") or "").strip() if label in LABELS else f"INVALID: {raw[:200]}",
                        "labelled_by": model})
            f.flush()
            print(f"{i}/{len(rows)} {r['item']} {label}  ({(time.time() - t0) / 60:.1f} min so far)")
            if not a.ollama:
                time.sleep(a.pause)

    # human labels in the same shape (variant = run), for agreement.py
    with (out / "human_labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["qid", "variant", "label", "cited_page_supports_claim", "note", "labelled_by"])
        w.writeheader()
        for h in csv.DictReader((GRADING / "labels_human_all450.csv").open(encoding="utf-8-sig")):
            w.writerow({"qid": h["qid"], "variant": h["run"], "label": h["label"],
                        "cited_page_supports_claim": h["cited_page_supports_claim"], "note": h["note"],
                        "labelled_by": h["labelled_by"]})
    print(f"done: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
