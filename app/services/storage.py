from app.services.reranking import RerankingService
from app.services.qdrant import QdrantService
from app.services.sqlite import SQLiteService
from app.services.ai import AIService
from app.db.models import NoteORM
from app.db.db import SessionLocal
from sqlalchemy import select
# Modules
from app.schemas.router import IN_SimilaritySearchRequest
from app.core.helpers import parse_into_markdown
from app.schemas.file import FileCreate

class StorageService:
    """## Abstract service, using `qdrant` + `sqlite` storage functionalities"""
    def __init__(
                    self, 
                    reranking_svc: RerankingService,
                    qdrant_svc: QdrantService, 
                    sqlite_svc: SQLiteService, 
                    ai_svc: AIService
                ):
        self.reranking_svc = reranking_svc
        self.qdrant_svc = qdrant_svc
        self.sqlite_svc = sqlite_svc
        self.ai_svc = ai_svc
       
    def del_note(self, note_id: int):
        """### Deletes note from both databases
        Deletes all Qdrant points where payload.sqlite_note_id == note_id
        Delets main sqlite note at this `note_id`
        """
        self.qdrant_svc.delete_vector(note_id=note_id)
        return self.sqlite_svc.delete_note(note_id=note_id)
    
    def recreate_from_sqlite(self):
        """Re build all Qdrant points from SQLite source"""
        self.qdrant_svc.validate_collection_dim()
        session = SessionLocal()
        try:
            self.qdrant_svc.clear_points()
            stmt = select(NoteORM.id, NoteORM.text)
            note_info = session.execute(stmt).yield_per(100)
            for note_id, text in note_info:
                self.qdrant_svc.store_vector_chunks(text=text, note_id=note_id)
            return {"message":"ok"}
        finally:
            session.close()

    def update_note_chunks(self, note_id: int, text: str):
        """### Updates sqlite / qdrant note
        First updates sqlite `note.text` to given `text`
        Deletes all Qdrant points where payload.sqlite_note_id == note_id
        Recreates chunked Qdrant points using new given `text`
        """
        self.qdrant_svc.validate_collection_dim()
        update_dict:dict = self.sqlite_svc.update_note(note_id, text)
        self.qdrant_svc.delete_vector(note_id)
        self.qdrant_svc.store_vector_chunks(text, note_id)
        return {
            "message": "ok",
            **update_dict
        }

    def store_files(self, payload: list[FileCreate]):
        return self.sqlite_svc.create_files(payload=payload)

    # --- CHUNK PART 
    def save_note_chunks(self, text:str, use_vector_variants: bool = False):
        """
        ### Stores a note in sqlite + qdrant (chunked)
        Note is first stored in sqlite to get it's sqlite id.\n
        Optionally store vector variants (non-batched) based on `use_vector_variants`
        Then we store embedded note vectors (optionally chunked if tokenized text len is too large)\n
        in qdrant - with:\n
            "sqlite_note_id": note_id,
            "chunk_idx": emb.chunk_index
        stored additionaly for each vector
        ---
        This function returns:\n
        ```
         return {
                    "id": sqlite_saved_note.id,
                    "text": text,
                    "html_md": parse_into_markdown(text),
                    "last_chunk_idx": last_chunk_idx
                }
        ```
        """
        if use_vector_variants:
            raise ValueError("Fix needed regarding char_start / end indexes")
        self.qdrant_svc.validate_collection_dim()
        sqlite_saved_note: NoteORM = self.sqlite_svc.create_note(text=text, status="pending")
        note_id: int = sqlite_saved_note.id
        if use_vector_variants:
            variant:str = self.ai_svc.generate_variant(note_text=text)["ai_resp"]
            self.qdrant_svc.store_vector_chunks(text=variant, note_id=note_id)
        last_chunk_idx = self.qdrant_svc.store_vector_chunks(text=text, note_id=note_id)["last_chunk_idx"]
        self.sqlite_svc.mark_note_ready(note_id)
        return {
            "id": sqlite_saved_note.id,
            "text": text,
            "html_md": parse_into_markdown(text),
            "last_chunk_idx": last_chunk_idx
        }

    def semantic_search(self, payload: IN_SimilaritySearchRequest):
        """
        ## Retrieves `payload.point_limit` ammount of vectors from Qdrant
        - Optionally adds a reranking step
        - Deduplicates across "sqlite_id" taking max scores
        """
        query = payload.text # payload.rerank | payload.point_limit
        vector_points: list[dict] = self.qdrant_svc.similarity_search(payload)
        note_orms:list[NoteORM] = self.sqlite_svc.find_notes_by_ids( {int(vp["sqlite_id"]) for vp in vector_points})
        # sqlite_id, char_start, char_end - use this to map to text from note_orms
        note_by_sqlite_id = { n.id: n for n in note_orms }
        # rerank these points 
        if payload.rerank:
            # get vp texts by this lookup dict
            vector_point_texts: list[str] = [ 
                note_by_sqlite_id[vp["sqlite_id"]].text[vp["char_start"]:vp["char_end"]] for vp in vector_points
            ]
            reranked_scores = self.reranking_svc.rerank(query, vector_point_texts)
        # Build output - deduplicate across sqlite id, keeping max scores
        memory = {}
        for idx, vp in enumerate(vector_points):
            sqlite_id = vp["sqlite_id"]  
            note: NoteORM = note_by_sqlite_id[sqlite_id]    
            data = {
                "id": sqlite_id,
                "score": max( memory.get(sqlite_id, {"score":float("-inf")})["score"], vp["score"] ),
                "text": note.text,
            }
            if payload.rerank:
                r_score = float(reranked_scores[idx])
                data = {**data, 
                    "reranked_score": max( memory.get(sqlite_id, {"reranked_score":float("-inf")})["reranked_score"], r_score)  
                }
            memory[sqlite_id] = data
        # Parse into markdown only after deduplication
        out = [ 
            {**el, "html_md" : parse_into_markdown( el["text"] )}
            for el in memory.values()
        ]
        # Sort by reranked score if payload.rerank
        if payload.rerank:
            out.sort(key=lambda el: el["reranked_score"], reverse=True)
        return out
    
    def _chunk(self, text: str, window_size: int, overlap: int):
        if not 0 <= overlap < window_size:
            raise ValueError("Overlap must be smaller than the window size")
        last = False
        while True:
            start = 0
            end = window_size
            if end >= len(text):
                end = len(text)
                last = True
            yield text[start : end]
            if last: break
            text = text[end - overlap:] # Remove past non-overlap

    def remove_pending_notes(self) -> None:
        with SessionLocal() as session:
            pending_note_ids = session.scalars(
                select(NoteORM.id).where(NoteORM.status == "pending")
            ).all()
        for note_id in pending_note_ids:
            self.del_note(note_id)

    # ------ LEGACY / DEPRECATED
          
    def _old_save_note(self, text:str):
        self.qdrant_svc.validate_collection_dim()
        sqlite_saved_note:NoteORM = self.sqlite_svc.create_note(text=text)
        note_id:int = sqlite_saved_note.id
        self.qdrant_svc.store_vector(text=text,note_id=note_id)
        return {
            "id": sqlite_saved_note.id,
            "text": text,
            "html_md": parse_into_markdown(text)
        } 

    def _old_update_note(self, note_id: int, text: str):
        self.qdrant_svc.validate_collection_dim()
        update_dict:dict = self.sqlite_svc.update_note(note_id, text)
        self.qdrant_svc.delete_vector(note_id)
        self.qdrant_svc.store_vector(text, note_id)
        return {
            "message": "ok",
            **update_dict
        }

    def _old_vector_search_note(self, payload: IN_SimilaritySearchRequest):
        # Returned vector search points
        vector_points: list[dict] = self.qdrant_svc.similarity_search(payload) 
        # Many vector retrieved points can share same sqlite_id - deduplicate
        # Find highest score for each matching sqlite_id 
        memory: dict[int, float] = {} # Key = sqlite_id: int , value = score: float 
        for vp in vector_points:
            sid, score = int(vp["sqlite_id"]), vp["score"]
            if sid in memory:
                memory[sid] = max(memory[sid], score)
            else:
                memory[sid] = score
        sqlite_ids = memory.keys()
        # Find actual note text from SQLite 
        note_orms: list[NoteORM] = self.sqlite_svc.find_notes_by_ids(ids = sqlite_ids)
        if payload.rerank:
            if not note_orms:
                return []
            chunks: list[str] = [] # Chunk text
            chunk_note_ids: list[int] = []
            for note in note_orms:
                for chunk in self._chunk(note.text, window_size=512, overlap=64):
                    chunks.append(chunk)
                    chunk_note_ids.append(note.id)
            scores = self.reranking_svc.rerank(payload.text, chunks)
            # Map how scores map to each chunk and note
            best_scores: dict[int, float] = {}
            for note_id, score in zip(chunk_note_ids, scores, strict=True):
                score = float(score)
                # Deduplicate id's, merges by best current score for this note_id of a chunk
                best_scores[note_id] = max(best_scores.get(note_id, score), score)
            ranked_notes = sorted( # <-- Sorts the returned list
                note_orms,
                key=lambda note: best_scores[note.id],
                reverse=True,
            )
            return [
                {
                    
                    "id": note.id,
                    "score": memory[note.id],
                    "reranked_score": best_scores[note.id],
                    "text": note.text,
                    "html_md": parse_into_markdown(note.text),
                }
                for note in ranked_notes
            ]
        else: # non re-ranking branch
            return [
                {
                    "id": n.id,
                    "score": memory[n.id],
                    "text": n.text,
                    "html_md" : parse_into_markdown(n.text),
                    #"preview": f'{" ".join(n.text.split())[:50]}...' #<-- remove newlines / tabs
                }
                for n in sorted(note_orms, key=lambda note: memory[note.id], reverse=True) # <-- sort by vector scores
            ]

    def _old_vector_search_note_chunks(
                                self, 
                                payload: IN_SimilaritySearchRequest
                            ):
        """
        ### Searches for vector in qdrant. 
        First uses regular vector simmilarity search to get `point_limit` simmilar vectors  
        Multiple vectors can belong to single sqlite note (chunked), so we deduplicate
        using `sqlite_id` stored along each vector taking max() of simmilarity score => `score` in returned output
        
        **Optional** reranking:
        When enabled - chunks note for reranker (reranker may truncate if note.text is too long aswell)
        and passes all chunks to reranker at once for batch processing
        Adds `reranked_score` key to output
        """
        # Returned vector search points
        vector_points: list[dict] = self.qdrant_svc.similarity_search(payload) 
        # Many vector retrieved points can share same sqlite_id (chunks) - deduplicate
        # Find highest score for each matching sqlite_id 
        memory: dict[int, float] = {} # Key = sqlite_id: int , value = score: float 
        for vp in vector_points:
            sid, score = int(vp["sqlite_id"]), vp["score"]
            if sid in memory:
                memory[sid] = max(memory[sid], score)
            else:
                memory[sid] = score
        sqlite_ids = memory.keys()
        # Find actual note text from SQLite 
        note_orms: list[NoteORM] = self.sqlite_svc.find_notes_by_ids(ids = sqlite_ids)
        if payload.rerank:
            # Chunk note orm text here for reranker so text does not truncate in reranker anymore
            out = []
            query = payload.text
            for n in note_orms:
                chunked = list(self._chunk(n.text, window_size=payload.reranker_window_size, overlap=payload.reranker_overlap))
                # Get reranking scores for a single note reranker chunked
                reranked = self.reranking_svc.rerank(query, chunked) # [float...]
                # Must flatten to single score (max)
                r_score = float(max(reranked))
                # Build response output shape
                out.append({
                    "id": n.id,
                    "score": memory[n.id],      # Vector search memory score
                    "reranked_score": r_score,  # Reranked score
                    "text": n.text,
                    "html_md": parse_into_markdown(n.text)
                })
            return [n for n in sorted(out, key=lambda el: el["reranked_score"], reverse=True)]
        else: # non re-ranking branch
            return [
                {
                    "id": n.id,
                    "score": memory[n.id],
                    "text": n.text,
                    "html_md" : parse_into_markdown(n.text),
                    #"preview": f'{" ".join(n.text.split())[:50]}...' #<-- remove newlines / tabs
                }
                for n in sorted(note_orms, key=lambda note: memory[note.id], reverse=True)
            ]

    def _old_vector_search_note_chunks_batched(self, payload: IN_SimilaritySearchRequest):
        # Returned vector search points
        vector_points: list[dict] = self.qdrant_svc.similarity_search(payload) 
        # Many vector retrieved points can share same sqlite_id (chunks) - deduplicate
        # Find highest score for each matching sqlite_id 
        memory: dict[int, float] = {} # Key = sqlite_id: int , value = score: float 
        for vp in vector_points:
            sid, score = int(vp["sqlite_id"]), vp["score"]
            if sid in memory:
                memory[sid] = max(memory[sid], score)
            else:
                memory[sid] = score
        sqlite_ids = memory.keys()
        # Find actual note text from SQLite 
        note_orms: list[NoteORM] = self.sqlite_svc.find_notes_by_ids(ids = sqlite_ids)
        # Chunk note orm text here for reranker so text does not truncate in reranker anymore
        if payload.rerank:
            # Build lookup (for reranker batching)
            out = []
            temp = 0
            lookup = {} # parent note idx => {"start", "end"}
            chunked_all = []
            query = payload.text
            # Build lookup dict 
            for idx, n in enumerate(note_orms):
                # Chunk
                chunked = list(self._chunk(n.text, window_size=payload.reranker_window_size, overlap=payload.reranker_overlap))
                chunked_all.extend(chunked)
                lookup[idx] = {"start":temp, "end":temp+len(chunked)}
                temp += len(chunked)
            # Rerank using lookup slices - pass all note chunks
            reranked = self.reranking_svc.rerank(query, chunked_all) # [float...]
            # Use lookup dict to flatten r_scores using max
            for idx, n in enumerate(note_orms):
                mapped: dict = lookup[idx]
                r_score = float(max( reranked[ mapped["start"] : mapped["end"] ])) 
                # Build response output shape
                out.append({
                    "id": n.id,
                    "score": memory[n.id],      # Vector search memory score
                    "reranked_score": r_score,  # Reranked score
                    "text": n.text,
                    "html_md": parse_into_markdown(n.text),
                })
            _sorted = sorted(out, key=lambda el: el["reranked_score"], reverse=True)
            return _sorted
            # return [n for n in sorted(out, key=lambda el: el["reranked_score"], reverse=True)] # OLD
        else: # non re-ranking branch
            return [
                {
                    "id": n.id,
                    "score": memory[n.id],
                    "text": n.text,
                    "html_md" : parse_into_markdown(n.text),
                    #"preview": f'{" ".join(n.text.split())[:50]}...' #<-- remove newlines / tabs
                }
                for n in sorted(note_orms, key=lambda note: memory[note.id], reverse=True)
            ]

    def _old2_vector_search_note_chunks_batched(self, payload: IN_SimilaritySearchRequest):
        query = payload.text
        # Returned vector search points
        vector_points: list[dict] = self.qdrant_svc.similarity_search(payload)
        # Many vector points can share the same SQLite note ID.
        sqlite_ids = {int(vp["sqlite_id"]) for vp in vector_points}
        note_orms: list[NoteORM] = self.sqlite_svc.find_notes_by_ids(ids=sqlite_ids)
        # ------ RERANK BRANCH -------
        if payload.rerank:
            # Use each point's offsets to recover its passage from the original note.
            text_by_id = {note.id: note.text for note in note_orms}
            rerank_points = []
            vp_texts = []
            for vp in vector_points:
                note_text = text_by_id.get(int(vp["sqlite_id"]))
                if note_text is None:
                    continue
                rerank_points.append(vp)
                vp_texts.append(note_text[vp["char_start"]:vp["char_end"]])
            # Rerank
            reranked_scores = self.reranking_svc.rerank(query, vp_texts)
            vector_points = rerank_points
        # Find the highest scores for each matching SQLite note ID.
        memory: dict[int, dict[str, float | None]] = {}
        for idx, vp in enumerate(vector_points):
            sid, score = int(vp["sqlite_id"]), vp["score"]
            if payload.rerank:
                r_score = float(reranked_scores[idx])
            if sid in memory:
                memory[sid] = {
                    "max_vec_score": max(memory[sid]["max_vec_score"], score),
                    "max_r_score": max(memory[sid]["max_r_score"], r_score) if payload.rerank else None,
                    }
            else:
                memory[sid] = {
                    "max_vec_score": score,
                    "max_r_score": r_score if payload.rerank else None
                }
        # Build output 
        sort_key = "max_r_score" if payload.rerank else "max_vec_score"
        out = []
        for n in sorted(note_orms, key=lambda note: memory[note.id][sort_key], reverse=True):
            data = {
                "id": n.id,
                "score": memory[n.id]["max_vec_score"],
                "text": n.text,
                "html_md" : parse_into_markdown(n.text),                
            }
            if payload.rerank:
                data = {**data, "reranked_score": memory[n.id]["max_r_score"]}
            out.append(data)
        return out
