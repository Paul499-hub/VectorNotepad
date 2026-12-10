from datetime import datetime, timezone
from time import perf_counter
from pathlib import Path
import unittest
import json
import os
# Modules
import tests.reusable as reusable
from tests.msmarco_cache import COLLECTION_PATH, QRELS_PATH, QUERIES_PATH, read_cache, write_cache

# -------- LAUNCH 
# (CPU)
# docker compose -f docker-compose.cpu.test.yml up -d
# docker compose -f docker-compose.cpu.test.yml exec backend python -m tests.test_msmarco_sweep -v

# (GPU)
# docker compose -f docker-compose.test.yml up -d
# docker compose -f docker-compose.test.yml exec backend python3 -m tests.test_msmarco_sweep -v

# ====== DOWN 
# (CPU)
# docker compose -f docker-compose.cpu.test.yml down

# (GPU)
# docker compose -f docker-compose.test.yml down

# ____ Usefull
# .\run_test.ps1 test_smoketest -ResetData 

# Paths
queries_path = QUERIES_PATH
qrels_path = QRELS_PATH
collection_path = COLLECTION_PATH

# Lookup dicts
rqrel: dict[str, set[str]] = {} # "c_id" => {"q_id", "q_id",...}
qrel: dict[str, set[str]] = {} # "q_id" => {"c_id", "c_id", ...}
queries: dict[str, str] = {} # "q_id" => "q_text"
coll: dict[str, str] = {} # "c_id" => "c_text"
slcl: dict[int, str] = {} # "sqlite_id" => "c_id"

# Setting vars
qdrant_vector_length = int(os.environ["QDRANT_VECTOR_LENGTH"])
rerank = os.getenv("RERANK", "false").lower() == "true"
point_limit = int(os.getenv("POINT_LIMIT", "128"))
qrlcl = int(os.getenv("QUERY_AMOUNT")) # collected into memory query mapping limit 
search_method = os.getenv("SEARCH_METHOD") # ["vec", "bm25", "hybrid"]
# Reranker
reranker_window_size = os.getenv("RERANKER_CHUNK_LIMIT")
reranker_overlap = os.getenv("RERANKER_OVERLAP")
# Embedder
embedding_chunk_limit = os.getenv("EMBEDDING_CHUNK_LIMIT")
embedding_overlap = os.getenv("EMBEDDING_OVERLAP")
# Models
EMBEDDING_MODEL = os.environ["EMBEDDING_MODEL"]
RERANKER_MODEL = os.environ["RERANKER_MODEL"]
AI_MODEL = os.environ["AI_MODEL"]

def parse_collection():
    "func lvl: 1"
    print("[parse_collection]: started...")
    with collection_path.open(encoding="utf-8") as file:
        for line_num, line in enumerate(file):
            c_id, c_text = line.split("\t", 1)
            if (line_num + 1) % 1000 == 0:
                print(f"\r{line_num+1}", end="", flush=True)
            if c_id not in rqrel:
                continue
            if c_id not in coll:
                coll[c_id] = c_text
            if len(coll) == len(rqrel):
                break
    print("")
    print(f"[parse_collection]: over... {len(coll.keys())} collection id => text rows stored")
        
def parse_queries():
    """func lvl: 1"""
    print("[parse_queries]: started...")
    with queries_path.open(encoding="utf-8") as file:
        for line_num, line in enumerate(file):
            if (line_num + 1) % 1000 == 0:
                print(f"\r line_num: {line_num+1}", end="", flush=True)
            q_id, q_text = line.rstrip("\n").split("\t", 1)
            if q_id not in qrel:
                continue
            if q_id not in queries:
                queries[q_id] = q_text
            if len(queries) == len(qrel):
                break
    print("")
    print(f"[parse_queries]: over... queries mapper size: {len(queries.keys())}")
            
def parse_qrels():
    """func lvl: 1"""
    print(f"[parse_qrels]: started...")
    with qrels_path.open(encoding="utf-8") as file:
        for line_num, line in enumerate(file):
            query_id, _, collection_id, relevance = line.split()
            if int(relevance) > 0:
                if (line_num + 1) % 1000 == 0:
                    print(f"\r line_num: {line_num+1}", end="", flush=True)
                if line_num >= qrlcl: break
                # Forward qrel, key = q_id
                if query_id not in qrel:
                    qrel[query_id] = set()
                qrel[query_id].add(collection_id)
                # Reverse qrel, key = c_id
                if collection_id not in rqrel:
                    rqrel[collection_id] = set()
                rqrel[collection_id].add(query_id)
    print("")
    print(f"[parse_qrels]: over... qrel size: {len(qrel.keys())} | rqrel size: {len(rqrel.keys())}")

def store_test_notes(cls, *, cleanup=True):
    """func lvl: 1"""
    # Target venote test db's and store test notes
    i = 0
    print("Building sqlite => coll_id mapping dict")
    for c_id, c_text in coll.items(): # el = key: c_id val: c_text
        if c_id not in rqrel:
            continue
        note = reusable.request("POST", "/storage/save_note_chunks", {"text": c_text})
        sqlite_id = note["id"]
        # fill the sqlite_id => coll_id dict
        if sqlite_id not in slcl:
            slcl[sqlite_id] = c_id  
        if cleanup:
            cls.addCleanup(reusable.request, "DELETE", f"/storage/del/{note['id']}")
        if (i+1) % 1000 == 0:
            print(f"\ri = {i+1}, len(slcl):{len(slcl.keys())}", end="", flush=True)
        if i > 500:
            break
        i += 1
    print("---")
    print(f"Building sqlite => coll_id mapping dict over... len(slcl):{len(slcl.keys())}")

def in_mempory_mapping_check():
    """func lvl: 1"""
    # Check how many queries can i actually map
    for q_id, c_id_set in qrel.items(): # "q_id" => {"c_id", "c_id", ...}
        if q_id in queries:
            #print("\nq_id: O")
            pass
        else:
            #print("\n\nq_id: X")
            assert False
        for c_id in c_id_set: # val is set of "c_id"
            if c_id in coll: 
                #print("c_id: O")
                pass
            else:
                #print("c_id: X")
                assert False

def check_collection_size():
    """func lvl: 1"""
    resp_json = reusable.request("GET", "/qdrant/get_collections")
    # resp_json:{'collections': [{
    # 'name': 'notes', 'vector_size': 384, 'distance': 'Cosine', 'points_count': 11}
    # ]}
    collection_name = os.getenv("QDRANT_COLLECTION_NAME", "notes")
    points_count = next(
        collection["points_count"] for collection in resp_json["collections"]
        if collection["name"] == collection_name
    )
    print(f">>> points_count:{points_count}")

def check_sqlite_size():
    """func lvl: 1"""
    resp_json = reusable.request("GET", "/sqlite/count_notes")
    print(f">>> sqlite size check: {resp_json}")
    sqlite_note_count = resp_json
    assert len(coll.keys()) == sqlite_note_count
    
def store_csv(
            results:list[dict], 
        ):    
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    csv_path = reusable.write_results_csv(
        "results.csv", results, run_folder=f"msmarco_{timestamp}"
    )
    with csv_path.with_name("metadata.json").open("x", encoding="utf-8") as file:
        json.dump({
            "embedding_model": EMBEDDING_MODEL,
            "reranker_model": RERANKER_MODEL,
            "ai_model": AI_MODEL,
            "qdrant_vector_length": qdrant_vector_length,
            "rerank": rerank,
            "point_limit": point_limit,
            "query_count": len(qrel),
        }, file, indent=2)
        file.write("\n")
    print(f"Saved results to {csv_path.parent}")

def search(point_lim: int = 128, rerank: bool = False):
    hit_at_one = []
    hit_at_three = []
    total_queries = len(qrel.keys())
    for q_id, c_id_set in qrel.items():
        # map query text using queries mapper
        q_text = queries[q_id]
        # Search using retrieved query text
        s_t = perf_counter()
        if search_method == "vec": # ["vec", "bm25", "hybrid"]
            resp_json = reusable.request("POST", "/storage/similarity_search_chunks_batched", {
                "text": q_text,
                "point_limit": point_lim,
                "rerank": rerank,
                "reranker_window_size": reranker_window_size,
                "reranker_overlap": reranker_overlap,
            })
        elif search_method == "bm25":
            resp_json = reusable.request("POST", "/sqlite/search_fts_bm25", {
                "text": q_text,
                "limit": 50,
            })
        elif search_method == "hybrid":
            vec_resp = reusable.request("POST", "/storage/similarity_search_chunks_batched", {
                "text": q_text,
                "point_limit": point_lim,
                "rerank": rerank,
                "reranker_window_size": reranker_window_size,
                "reranker_overlap": reranker_overlap,
            })
            bm25_resp = reusable.request("POST", "/sqlite/search_fts_bm25", {
                "text": q_text,
                "limit": 50,
            })
            resp_json = reusable.request("POST", "/rrf/fuse", {
                "vec_resp": vec_resp,
                "bm25_resp": bm25_resp,
            })
        else:
            raise ValueError(f"Unknown search method: {search_method!r}")
        elapsed_ms = (perf_counter() - s_t) * 1000
        #[search] resp_json: [{
        #   'id': 1, 'score': 0.79529107, 'text': 'Plymouth Colony was a signatory...', 'html_md': '<p>http...'},
        # }]
        # Find expected coll text
        for rank, hit in enumerate(resp_json, start=1):
            c_id = slcl[hit["id"]] # Find collection_id from sqlite_id
            if c_id in c_id_set:
                assert hit["text"] == coll[c_id]
                hit_metadata = {
                    "hit_at_rank":rank,
                    "q_id":q_id,
                    "q_text":q_text,
                    "c_id": c_id,
                    "c_text":coll[c_id],
                    "sqlite_id": hit["id"], 
                    "elapsed_ms": elapsed_ms
                }
                if rank == 1:
                    hit_at_one.append(hit_metadata)
                if 0 < rank <= 3:
                    hit_at_three.append(hit_metadata)  
        #print(f"hit@1: {hit_at_one}")
        print(f"timer: {elapsed_ms}ms")
    print(f"\nhit@1 {len(hit_at_one)}/{total_queries} | {len(hit_at_one)/total_queries}")
    print(f"---")
    #print(f"hit@3: {hit_at_three}")
    hit_at_three_count = len({row["q_id"] for row in hit_at_three}) # Deduplicate q_id
    print(f"hit@3 {hit_at_three_count}/{total_queries} | {hit_at_three_count/total_queries}")
    return hit_at_three # contains hit@1 too

def set_embedder_ch_config():
    # Vector emb chunk limit
    global embedding_chunk_limit
    embedding_chunk_limit = reusable.request(
        "POST", 
        f"/embed/update_vec_chunk_limit/{embedding_chunk_limit}"
    )
    # Vector emb chunk overlap
    global embedding_overlap
    embedding_overlap = reusable.request(
        "POST", 
        f"/embed/update_vec_chunk_overlap/{embedding_overlap}"
    )


def extract_msmarco_dataset():
    """func lvl: 2"""
    cache_file = os.getenv("MSMARCO_DATASET_CACHE")
    cache_path = Path(cache_file) if cache_file else None
    cached = read_cache(cache_path) if cache_path else None
    if cached:
        qrel.update({qid: set(ids) for qid, ids in cached["qrels"].items()})
        queries.update(cached["queries"])
        coll.update(cached["passages"])
        rqrel.update({cid: set() for cid in coll})
        for qid, ids in qrel.items():
            for cid in ids:
                rqrel[cid].add(qid)
        print(f"Reusing parsed MS MARCO dataset {cache_path.stem}", flush=True)
        return
    parse_qrels()
    # print(f"memory qrels:{qrel}")
    parse_queries()
    # print(f'memory queries: {queries}')
    parse_collection()
    #print(f"memory coll: {coll}")
    if cache_path:
        in_mempory_mapping_check()
        write_cache(cache_path, {
            "qrels": {qid: sorted(ids) for qid, ids in qrel.items()},
            "queries": queries,
            "passages": coll,
        })


def store_index_cache(path: Path):
    from qdrant_client import QdrantClient

    client = QdrantClient(host=os.environ["QDRANT_HOST"], port=int(os.environ["QDRANT_PORT"]))
    try:
        point_count = client.count(os.environ["QDRANT_COLLECTION_NAME"], exact=True).count
    finally:
        client.close()
    assert point_count >= len(slcl) > 0
    write_cache(path, {"sqlite_to_passage": slcl, "point_count": point_count})


class MsmarcoTest(unittest.TestCase):
    def test_msmarco(self):
        # Extract dataset queries, notes, mappings
        extract_msmarco_dataset()
        # Set vector-embedder chunk limit/overlap 
        set_embedder_ch_config()
        cache_file = os.getenv("MSMARCO_INDEX_CACHE")
        cache_path = Path(cache_file) if cache_file else None
        cached = read_cache(cache_path) if cache_path else None
        # Store notes in venote
        if cached:
            slcl.update({int(note_id): cid for note_id, cid in cached["sqlite_to_passage"].items()})
            assert set(slcl.values()) == coll.keys()
        else:
            store_test_notes(self, cleanup=cache_path is None)
        # Validate
        in_mempory_mapping_check()
        check_sqlite_size()
        if cache_path is None:
            check_collection_size()
        elif not cached:
            store_index_cache(cache_path)
        # Search for queries
        results = search(point_limit, rerank) # hit@3 rows: list[dict]
        # Store result into csv
        store_csv(results)
        # MRR + timer related evaluation score

        # Hybrid search using RRF
        

if __name__ == "__main__":
    unittest.main()
