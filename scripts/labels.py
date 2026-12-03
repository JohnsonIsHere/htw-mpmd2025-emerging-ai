"""Role D: human labelling, from answers.jsonl to labels_human.csv. Standard library only.

1) Make the sheet (one row per answer, everything side by side, variant hidden):
    uv run python scripts/labels.py sheet --runs runs/c_v1_gold_shared --out runs/c_v1_gold_shared

   Several runs mixed in one blind sheet (rows shuffled, a random sample of 30):
    uv run python scripts/labels.py sheet --runs runs/c_dev21_gold_flashlite31_* \
        --questions eval/dev/chang_hsuan_yang_dev.csv --sample 30 --out eval/judge/t1_human_vs_human

2) Open <out>/label_tool.html in a browser: one answer per screen, buttons for the label.
   Progress is kept in the browser. When done, click "Download CSV" and move the file
   into <out> as label_sheet.csv (or pass its path with --sheet).
   (Excel also works: fill label, cited_page_supports_claim, note in label_sheet.csv.)

3) Read it back, check it against the guide and write labels_human.csv:
    uv run python scripts/labels.py collect --out runs/c_v1_gold_shared --by "Tales Thury Vieira Hauache"

The sheet shows an item number instead of the variant, so the person labelling does not know
which version wrote the answer. label_key.csv maps item -> run, qid, variant; do not open it while labelling.
"""
import argparse
import csv
import glob
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ["correct", "partial", "wrong", "refused_ok", "refused_wrong"]
NEEDS_NOTE = {"partial", "wrong", "refused_wrong"}
CITED_CHARS = 6000  # a whole page, so the labeller can find the paragraph
SHEET_COLS = ["item", "type", "lang", "question", "gold_answer", "gold_section", "answer",
              "abstained", "cited_text", "invalid_citations", "label", "cited_page_supports_claim", "note"]


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def read_questions(path):
    """questions.jsonl (frozen 50, practice) or a team CSV draft (id, question, language, type, gold_answer, ...)."""
    path = Path(path)
    if path.suffix == ".jsonl":
        return {q["qid"]: q for q in read_jsonl(path)}
    out = {}
    for r in csv.DictReader(path.open(encoding="utf-8-sig")):
        if (r.get("question") or "").strip():
            out[r["id"]] = {"qid": r["id"], "question": r["question"], "lang": r.get("language", ""),
                            "type": r.get("type", ""), "gold_answer": r.get("gold_answer", ""),
                            "gold_section": f"{r.get('document', '')} {r.get('paragraph', '')}".strip()}
    return out


def read_chunks(paths):
    """One or more chunk files, merged by chunk_id (e.g. section chunks for RAG runs plus the
    page fixture for the long-context run: their ids never overlap). A single path still works."""
    if isinstance(paths, (str, Path)):
        paths = [paths]
    if not paths:
        paths = [p for p in (ROOT / "data/processed/chunks.jsonl", ROOT / "data/fixtures/page_chunks.jsonl")
                 if p.exists()][:1]
    if not paths:
        print("note: no chunk file found, cited_text will only show chunk ids "
              "(run scripts/make_page_chunks.py or pass --chunks)")
        return {}
    return {c["chunk_id"]: c for path in paths for c in read_jsonl(path)}


def cited_text(ids, chunks):
    parts = []
    for cid in ids or []:
        c = chunks.get(cid)
        if c:
            # Only document and PDF page, no chunk id and no section: page-level ids (23_25_p022,
            # long-context run) and section ids (23_25_p022_01, RAG runs) would reveal the variant,
            # and so would a section heading, which only the section chunks have.
            parts.append(f"{c['doc']} p{c['page']}\n{c['text'][:CITED_CHARS]}")
        else:
            parts.append("(cited passage not in the chunk files)")
    return "\n\n".join(parts) or "(no citation)"


def blind_answer(text, chunks):
    """The answer with every [chunk_id] written as [doc pN]. answer_for_student is not used: it shows
    section headings, which only the section chunks (RAG runs) have, so it would reveal the variant."""
    def one(token):
        c = chunks.get(token.strip())
        return f"{c['doc']} p{c['page']}" if c else token.strip()
    return re.sub(r"\[([^\[\]]{1,200})\]",
                  lambda m: "[" + "; ".join(one(t) for t in re.split(r"[,;]\s*", m.group(1))) + "]", text)


def make_sheet(args):
    questions = read_questions(args.questions)
    chunks = read_chunks(args.chunks)
    run_dirs = sorted({Path(p) for pattern in args.runs for p in glob.glob(str(pattern))})
    if not run_dirs:
        sys.exit("no run folder matched --runs")

    rows = []
    for run in run_dirs:
        for a in read_jsonl(run / "answers.jsonl"):
            if a["qid"] not in questions:
                sys.exit(f"{run.name}: {a['qid']} is not in {Path(args.questions).name} "
                         f"(was the run made with the same question file?)")
            rows.append((run, a))

    rng = random.Random(args.seed)
    if args.sample:
        rows = stratified_sample(rows, questions, args.sample, rng)
    if len(run_dirs) > 1 or args.sample:
        rng.shuffle(rows)  # mix variants so neighbouring rows don't give the version away
    else:
        rows.sort(key=lambda r: r[1]["qid"])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sheet, key = out / "label_sheet.csv", out / "label_key.csv"
    if sheet.exists() and not args.force:
        sys.exit(f"{sheet} already exists (maybe with your labels). Use --force to overwrite.")

    with sheet.open("w", newline="", encoding="utf-8-sig") as fs, key.open("w", newline="", encoding="utf-8") as fk:
        ws, wk = csv.writer(fs), csv.writer(fk)
        ws.writerow(SHEET_COLS)
        wk.writerow(["item", "run", "qid", "variant"])
        for i, (run, a) in enumerate(rows, 1):
            q = questions[a["qid"]]
            item = f"i{i:03d}"
            ws.writerow([item, q.get("type", ""), q.get("lang", ""), q["question"], q["gold_answer"],
                         q.get("gold_section", ""), blind_answer(a.get("answer", ""), chunks),
                         "yes" if a.get("abstained") else "", cited_text(a.get("cited_chunk_ids"), chunks),
                         ", ".join(a.get("invalid_citations") or []), "", "", ""])
            wk.writerow([item, run.name, a["qid"], a.get("variant", "")])
    write_tool(out, sheet)
    print(f"wrote {sheet} ({len(rows)} answers), label_tool.html, and {key.name} (do not open while labelling)")


def write_tool(out, sheet):
    """A one-file HTML page to label the sheet in a browser. Standard library only."""
    items = list(csv.DictReader(sheet.open(encoding="utf-8-sig")))
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    html = TOOL_HTML.replace("__DATA__", data).replace("__COLS__", json.dumps(SHEET_COLS)) \
                    .replace("__KEY__", f"labels:{out.resolve().name}:{len(items)}")
    (out / "label_tool.html").write_text(html, encoding="utf-8")


def stratified_sample(rows, questions, n, rng):
    """Keep the share of simple / tricky / no-answer items the same as in the full set."""
    by_type = {}
    for r in rows:
        by_type.setdefault(questions[r[1]["qid"]].get("type", ""), []).append(r)
    picked = []
    for t, group in sorted(by_type.items()):
        k = round(n * len(group) / len(rows))
        picked += rng.sample(group, min(k, len(group)))
    return picked[:n]


def collect(args):
    out = Path(args.out)
    sheet_path = Path(args.sheet) if args.sheet else out / "label_sheet.csv"
    sheet = list(csv.DictReader(sheet_path.open(encoding="utf-8-sig")))
    key = {r["item"]: r for r in csv.DictReader((out / "label_key.csv").open(encoding="utf-8"))}

    problems, rows = [], []
    for r in sheet:
        item = r["item"]
        label = (r["label"] or "").strip()
        sup = (r["cited_page_supports_claim"] or "").strip().lower()
        note = (r["note"] or "").strip()
        refused = label in ("refused_ok", "refused_wrong")
        if label not in LABELS:
            problems.append(f"{item}: label '{label}' is empty or not one of {LABELS}")
        if sup not in ("yes", "no", ""):
            problems.append(f"{item}: cited_page_supports_claim must be yes, no or empty")
        if label in LABELS and not refused and not sup:
            problems.append(f"{item}: an answer needs cited_page_supports_claim yes or no")
        if refused and sup:
            problems.append(f"{item}: a refusal leaves cited_page_supports_claim empty")
        if (label in NEEDS_NOTE or sup == "no") and not note:
            problems.append(f"{item}: '{label}' / supports '{sup}' needs a note")
        if r["type"] == "no-answer" and label in ("correct", "partial", "refused_wrong"):
            problems.append(f"{item}: a no-answer question is refused_ok or wrong")
        if r["type"] != "no-answer" and label == "refused_ok":
            problems.append(f"{item}: refused_ok is only for no-answer questions (use refused_wrong)")
        k = key[item]
        rows.append({"qid": k["qid"], "variant": k["variant"], "run": k["run"], "label": label,
                     "cited_page_supports_claim": sup, "note": note, "labelled_by": args.by})

    if problems:
        print(f"{len(problems)} problem(s), nothing written:")
        for p in problems:
            print("  ", p)
        sys.exit(1)
    path = out / args.file
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["run"], r["qid"])))
    counts = {k: sum(r["label"] == k for r in rows) for k in LABELS}
    print(f"wrote {path}: {len(rows)} labels {counts}")


TOOL_HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Role D labelling</title>
<style>
body{font-family:system-ui,sans-serif;max-width:980px;margin:20px auto;padding:0 16px;color:#222;line-height:1.5}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.box{border:1px solid #ddd;border-radius:10px;padding:12px 16px;margin:10px 0}
.lab{font-size:12px;color:#666;text-transform:uppercase;letter-spacing:.04em}
.q{font-size:18px}.gold{background:#eef7f1}.ans{background:#eef2fb}
.cited{white-space:pre-wrap;font-size:13px;max-height:320px;overflow:auto;background:#fafafa}
button{padding:7px 12px;border-radius:8px;border:1px solid #bbb;background:#fff;cursor:pointer}
button.on{background:#1d4ed8;color:#fff;border-color:#1d4ed8}
.opts button{margin:3px}.warn{color:#b91c1c;font-size:14px}.ok{color:#15803d}
textarea{width:100%;min-height:48px;font:inherit}
.dots span{display:inline-block;width:12px;height:12px;border-radius:50%;background:#ddd;margin:1px;cursor:pointer}
.dots span.done{background:#16a34a}.dots span.cur{outline:2px solid #1d4ed8}
mark{background:#fde68a}
</style></head><body>
<div class="bar"><button id="prev">&larr; Prev</button><b id="pos"></b><button id="next">Next &rarr;</button>
<span id="tag"></span><span style="flex:1"></span><button id="dl">Download CSV</button></div>
<div class="dots" id="dots"></div>
<div class="box"><div class="lab">Question</div><div class="q" id="question"></div></div>
<div class="box gold"><div class="lab">Gold answer <span id="gsec"></span></div><div id="gold"></div></div>
<div class="box ans"><div class="lab">System answer <span id="abst"></span></div><div id="answer"></div></div>
<div class="box"><div class="lab">Cited text <span id="inv" class="warn"></span>
 &nbsp; find: <input id="find" placeholder="word in the cited text" size="22"></div><div class="cited" id="cited"></div></div>
<div class="box">
 <div class="lab">1 · Label</div><div class="opts" id="o_label"></div>
 <div class="lab" style="margin-top:8px">2 · Does the cited page support every claim?</div><div class="opts" id="o_sup"></div>
 <div class="lab" style="margin-top:8px">3 · Note (why; required for partial, wrong, refused_wrong and "no")</div>
 <textarea id="note"></textarea><div id="msg"></div>
</div>
<script>
const ITEMS=__DATA__, COLS=__COLS__, KEY="__KEY__";
const LABELS=["correct","partial","wrong","refused_ok","refused_wrong"], SUP=["yes","no","(empty: refusal)"];
let st={}; try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
ITEMS.forEach(it=>{if(!st[it.item])st[it.item]={label:it.label||"",sup:it.cited_page_supports_claim||"",note:it.note||""}});
let i=0; const $=id=>document.getElementById(id);
function save(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
function esc(s){return (s||"").replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]))}
function problems(it,v){const p=[];const ref=v.label.startsWith("refused");
 if(!v.label)p.push("choose a label");
 if(v.label&&!ref&&!v.sup)p.push("answer question 2 (yes or no)");
 if(ref&&v.sup)p.push("a refusal leaves question 2 empty");
 if((["partial","wrong","refused_wrong"].includes(v.label)||v.sup==="no")&&!v.note.trim())p.push("write a short note");
 if(it.type==="no-answer"&&["correct","partial","refused_wrong"].includes(v.label))p.push("a no-answer question is refused_ok or wrong");
 if(it.type!=="no-answer"&&v.label==="refused_ok")p.push("refused_ok is only for no-answer questions");
 return p}
function opts(el,list,cur,f){el.innerHTML="";list.forEach(x=>{const b=document.createElement("button");
 const val=x.startsWith("(")?"":x;b.textContent=x;if(val===cur&&(val||cur===""&&x.startsWith("(")&&st[ITEMS[i].item].label.startsWith("refused")))b.className="on";
 b.onclick=()=>{f(val);render()};el.appendChild(b)})}
function render(){const it=ITEMS[i],v=st[it.item];
 $("pos").textContent=`${i+1} / ${ITEMS.length}`;$("tag").textContent=`${it.item} · ${it.type} · ${it.lang}`;
 $("question").textContent=it.question;$("gold").textContent=it.gold_answer;$("gsec").textContent=it.gold_section?"· "+it.gold_section:"";
 $("answer").textContent=it.answer;$("abst").textContent=it.abstained?"· marked as refusal":"";
 $("inv").textContent=it.invalid_citations?"· cites chunks it was not shown: "+it.invalid_citations:"";
 const f=$("find").value.trim();let c=esc(it.cited_text);
 if(f){const r=new RegExp(f.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"),"gi");c=c.replace(r,m=>"<mark>"+m+"</mark>")}
 $("cited").innerHTML=c;
 opts($("o_label"),LABELS,v.label,x=>{v.label=x;if(x.startsWith("refused"))v.sup="";save()});
 opts($("o_sup"),SUP,v.sup,x=>{v.sup=x;save()});
 $("note").value=v.note;const p=problems(it,v);
 $("msg").innerHTML=p.length?'<span class="warn">'+p.join(" · ")+"</span>":'<span class="ok">complete</span>';
 const d=$("dots");d.innerHTML="";ITEMS.forEach((x,k)=>{const s=document.createElement("span");
  if(!problems(x,st[x.item]).length)s.className="done";if(k===i)s.className+=" cur";s.title=x.item;s.onclick=()=>{i=k;render()};d.appendChild(s)})}
$("note").oninput=e=>{st[ITEMS[i].item].note=e.target.value;save();const p=problems(ITEMS[i],st[ITEMS[i].item]);
 $("msg").innerHTML=p.length?'<span class="warn">'+p.join(" · ")+"</span>":'<span class="ok">complete</span>'};
$("find").oninput=render;
$("prev").onclick=()=>{i=(i-1+ITEMS.length)%ITEMS.length;render()};$("next").onclick=()=>{i=(i+1)%ITEMS.length;render()};
document.addEventListener("keydown",e=>{if(e.target.tagName==="TEXTAREA"||e.target.tagName==="INPUT")return;
 if(e.key==="ArrowRight")$("next").click();if(e.key==="ArrowLeft")$("prev").click()});
$("dl").onclick=()=>{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
 const lines=[COLS.join(",")].concat(ITEMS.map(it=>{const v=st[it.item];const r={...it,label:v.label,cited_page_supports_claim:v.sup,note:v.note};
  return COLS.map(c=>q(r[c])).join(",")}));
 const left=ITEMS.filter(it=>problems(it,st[it.item]).length).length;
 if(left&&!confirm(left+" answers are not complete yet. Download anyway?"))return;
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff"+lines.join("\r\n")],{type:"text/csv"}));
 a.download="label_sheet.csv";a.click()};
render();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet", help="answers.jsonl -> label_sheet.csv + label_key.csv")
    s.add_argument("--runs", nargs="+", required=True, help="run folder(s); wildcards allowed")
    s.add_argument("--out", required=True, help="folder for the sheet and later the labels")
    s.add_argument("--questions", default=ROOT / "eval/questions.jsonl")
    s.add_argument("--chunks", type=Path, nargs="*", help="one or more chunk files (merged)")
    s.add_argument("--sample", type=int, help="label only a random sample of N answers")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--force", action="store_true")
    c = sub.add_parser("collect", help="label_sheet.csv -> labels_human.csv")
    c.add_argument("--out", required=True)
    c.add_argument("--by", required=True, help="full name of the person who labelled")
    c.add_argument("--file", default="labels_human.csv")
    c.add_argument("--sheet", help="the filled sheet, if not <out>/label_sheet.csv (e.g. the downloaded CSV)")
    args = ap.parse_args()
    make_sheet(args) if args.cmd == "sheet" else collect(args)


if __name__ == "__main__":
    main()
