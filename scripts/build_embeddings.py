import argparse, json, urllib.request
from pathlib import Path
import numpy as np

def embed_texts(texts: list[str], model: str = "bge-m3", batch_size: int = 32) -> np.ndarray:
    all_vecs = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        req = urllib.request.Request(
            "http://localhost:11434/api/embed",
            data=json.dumps({"model": model, "input": batch}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            all_vecs.extend(json.loads(resp.read().decode("utf-8"))["embeddings"])
        print(f"Embedded {min(i + batch_size, len(texts))}/{len(texts)}")
    arr = np.array(all_vecs, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    return arr / np.clip(norms, 1e-12, None)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chunks", required=True)
    p.add_argument("--model", default="bge-m3")
    p.add_argument("--tag", required=True)
    args = p.parse_args()

    chunks = [json.loads(l) for l in Path(args.chunks).read_text(encoding="utf-8").splitlines() if l.strip()]
    ids = [c["chunk_id"] for c in chunks]
    vecs = embed_texts([c["text"] for c in chunks], model=args.model)

    out = Path("data/processed")
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / f"embeddings_{args.tag}.npy", vecs)
    (out / f"embeddings_{args.tag}.ids.json").write_text(json.dumps(ids, indent=2), encoding="utf-8")
    print(f"Saved {vecs.shape} -> data/processed/embeddings_{args.tag}.npy")

if __name__ == "__main__":
    main()