# Run all tests (cpu)
```
docker compose -f docker-compose.cpu.test.yml up -d --build
```
Once fully loads
```
    docker compose -f docker-compose.cpu.test.yml exec backend python -m unittest discover -s tests -p "test_*.py" -v
```

# Run all tests (gpu)
```
docker compose -f docker-compose.test.yml up -d --build
```
Once it fully loads
```
docker compose -f docker-compose.test.yml exec backend python -m unittest discover -s tests -p "test_*.py" -v
```


## Run tests with reloaded `.env`
# CPU (default)
.\run_test.ps1 test_smoketest

# GPU
.\run_test.ps1 test_smoketest -Mode gpu

### If embedder QDRANT_VECTOR_LENGTH=768 changed- run the script with -ResetData (Clears Qdrant)
.\run_test.ps1 test_search_latency -Mode gpu -ResetData

## MS MARCO matrix

Start the test Qdrant service separately, then run one sweep.

```powershell
docker compose -f docker-compose.cpu.test.yml up -d qdrant
docker compose -f docker-compose.cpu.test.yml run --rm --no-deps -T backend python3 -m tests.run_msmarco_matrix search-method
```

Use `docker-compose.test.yml` for GPU. The matrix caches parsed dataset samples and
SQLite indexes in `tests/.cache/msmarco`. Each index has its own collection in the
test Qdrant volume. A new dataset sample or indexing configuration gets a new
cache entry. Search and reranking sweeps reuse prepared notes and vectors.

The cache uses source paths, sizes, and modification times to detect dataset
changes without rereading the full collection. Use `DATASET_CACHE_VERSION` or
`INDEX_CACHE_VERSION` in `msmarco_cache.py` to invalidate old entries when
changing parsing or indexing logic.
