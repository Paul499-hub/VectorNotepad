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

## BEIR on CPU or GPU

Build the CPU test image once after changing test dependencies. It uses
`.env.cpu.example` defaults, overridden by `.env.cpu` when present.

```powershell
docker compose -f docker-compose.cpu.test.yml build backend
.\run_test.ps1 test_beir -Mode cpu -Dataset NanoNQ -PointLimit 20
```

For all three downloaded datasets and all registered models, run

```powershell
foreach ($dataset in 'NanoMSMARCO', 'NanoNQ', 'NanoFiQA2018') {
    .\run_test.ps1 test_beir -Mode cpu -Dataset $dataset -AllEmbedders -PointLimit 20
}
```

Use `-Mode gpu` for the GPU test image. Add `-Rerank` to include reranked results.
BEIR uses the configured embedder by default. With `-AllEmbedders` or `-Embedder`,
it reads xAFS profiles for that mode. If no CPU manifests exist, CPU BEIR can
read model names, dimensions and collection names from GPU manifests. The CPU
test stack still downloads its own model weights and builds separate indexes.

Reports are saved in `tests/log/beir_<dataset>_<mode>_<timestamp>.{json,html}`.
Rerunning reuses compatible indexes. Use `-ResetData` only to rebuild the
selected dataset and model indexes for that mode.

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

## xAFS index cache

```powershell
.\run_test.ps1 test_xafs -XafsNotebook dp_003
.\run_test.ps1 test_xafs -XafsNotebook dp_003 -Embedder 'BAAI/bge-base-en-v1.5'
.\run_test.ps1 test_xafs -XafsNotebook dp_003 -AllEmbedders
.\run_test.ps1 test_xafs -XafsPooled
.\run_test.ps1 test_xafs -XafsStatus
```

The first command uses the embedder in `.env.cpu` or `.env` for `-Mode gpu`.
To cache a new model, set its `EMBEDDING_MODEL` and `QDRANT_VECTOR_LENGTH` there
and run the first command. Existing indexes remain available when you switch.
`-Embedder` selects a cached model by name. `-AllEmbedders` runs every embedding
configuration cached for that mode in sequence, building missing indexes for
the selected notebook. Omit `-XafsNotebook` to run all downloaded notebooks.

`-XafsPooled` runs the same queries against one library containing all downloaded
notebooks. The pool has its own persistent index per embedder. The first run
builds the pooled index, and later runs append newly downloaded documents. Use
`-ResetData` with `-XafsPooled` to rebuild the selected pooled index. The test
reports queries, distinct answer documents, SQLite notes, and Qdrant chunks.
Each source document is one SQLite note and can produce multiple Qdrant chunks.

Each benchmark command saves one `tests/log/xafs_<mode>_<timestamp>.json` file.
It includes index counts, model settings, per-query scores, and summary metrics.
`-AllEmbedders` adds each completed embedder run to the same file.

`-XafsStatus` shows indexed notes, available documents, and vector chunks per
embedder and notebook, including the pooled index. It reads cache checkpoints
and checks for the SQLite files and Qdrant volumes without starting the test
stack. It compares document paths, so the benchmark still validates document
contents when it reuses an index. Add `-Mode gpu` to inspect the GPU cache.

Each notebook and embedding configuration has its own SQLite database and
Qdrant volume. Add a `dp_*` folder or new files under a notebook's `data/` and
rerun the desired command. Existing files are reused and new files are indexed.
Use `-ResetData` when editing or removing existing files or changing the chunk
settings. It rebuilds every notebook and embedder selected by that command
and keeps the downloaded models.
