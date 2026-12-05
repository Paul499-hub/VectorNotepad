# Modules
from app.services.sqlite import SQLiteService
from app.services.storage import StorageService

class ReciprocalRankingService():
    def __init__(self, sqlite_svc: SQLiteService, storage_svc: StorageService) -> None:
        self.sqlite_svc = sqlite_svc
        self.storage_svc = storage_svc

    def RRF_merge_results(self, bm25_resp: list[dict], vec_resp: list[dict]):
        """
        merge bm25 and vector search ranks using 
        Reciprocal Rank Fusion. 1 / (60 + "sorted_score_position")
        """
        # Iterate longer list, if counterpart is missing add 0 for its RRF result
        
        # resp from 
        # return storage_svc.vector_search_note_chunks_batched(payload)
        # [{
        #         "id": n.id,
        #         "score": memory[n.id],      # Vector search memory score
        #         "reranked_score": r_score,  # Reranked score # <----- Missing if reranking false
        #         "text": n.text,
        #         "html_md": parse_into_markdown(n.text),
        #         #"sorted_score_position": idx # <--- added later (must be unconditiona for RRF)
        #     }]
        
        # resp from
        # sqlite_svc.search_notes_bm25(query=payload.text, limit=payload.limit)
        # 
        # [
        #         {
        #             "id": row["id"],
        #             "text": row["text"],
        #             "score": row["score"],
        #             "html_md": parse_into_markdown(row["text"]),
        #             "sorted_score_position": idx 
        #         } 
        #         for idx, row in enumerate(rows, start=1)
        # ]

        # Get lookup dict for bm25
        bm25_lookup: dict = {}
        for el in bm25_resp:
            bm25_lookup[el["id"]] = el # sqlite_id
        # Get lookup dict for vec_search
        vec_lookup: dict = {}
        for el in vec_resp:
            vec_lookup[el["id"]] = el # sqlite_id
        # RRF
        max_len: int = max(len(bm25_resp), len(vec_resp))
        out: [int, dict] = {} 
        for idx in range(max_len): # likely overflowing (index) i
            # Reciprocal rank for bm25
            self.fuse_rank(bm25_lookup, idx, bm25_resp, out, name="bm25")            
            # Reciprocal rank for vec search
            self.fuse_rank(vec_lookup, idx, vec_resp, out, name="vec")
        # List and sort output
        out_list = []
        for key, val in out.items():
            out_list.append(val)
        return sorted(out_list, key = lambda el: el["rrf"], reverse=True) 


    def _get_reciprocal_rank(self, rank):
        return 1 / (60 + rank)

    def _get_r_rank(self, idx: int, data: list[dict], sqlite_id: int | None = None):
        # Reciprocal rank extraction
        if sqlite_id is None: # if sqlite_id is not given, read it from data index
            sqlite_id: int | None = data[idx]["id"] if idx < len(data) else None
        if sqlite_id is not None:
            rank = idx + 1
            r_rank = self._get_reciprocal_rank(rank)
        else:
            r_rank = 0
        return r_rank, sqlite_id


    def fuse_rank(
                self, 
                lookup: dict, 
                idx: int, 
                data: list[dict], 
                out: dict,
                name: str = "bm25" # vec
            ):
        # Reciprocal rank for 
        _r_rank, _sqlite_id = self._get_r_rank(idx, data)
        if _sqlite_id is None: # index overflowing
            return None
        if out.get(_sqlite_id, None) is None:
           out[_sqlite_id] = {
                **lookup[_sqlite_id],
                f"{name}_reciprocal_rank": _r_rank
            } 
        else:
            out[_sqlite_id] = {
                **out[_sqlite_id],
                f"{name}_reciprocal_rank": _r_rank
            }
        # check if rff exists, if not set to current r_rank, if yes add to existing
        if out[_sqlite_id].get("rrf", None) is None:
            out[_sqlite_id]["rrf"] = _r_rank
        else:
            out[_sqlite_id]["rrf"] = out[_sqlite_id]["rrf"] + _r_rank
        