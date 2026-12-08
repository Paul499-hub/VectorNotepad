## Cpu empty (RAM) and disk
## Disk
venote-cpu-backend    2.02GB 
qdrant/qdrant         287MB
### RAM (idle) (reranking disabled)
venote-cpu-backend-1  350.7MiB / 7.525GiB 
venote-cpu-qdrant-1   45.84MiB / 7.525GiB

### RAM (idle) (reranking enabled)
venote-cpu-backend-1  710.9MiB / 7.525GiB
venote-cpu-qdrant-1   144.3MiB / 7.525GiB 

## Set terminal scripts allowed
```
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```
Run script cpu with reload
```
    .\run_cpu_test.ps1 test_reranker_quality
```
## Search latency findings (2026-11-27)

- At 100 notes and 125 total chunks, median vector-only search took 61.0 ms on CPU and 73.0 ms on the GPU machine.
- With reranking on, the same workload took 34.66 s on CPU and 2.64 s on GPU (13.1× faster).
- From 50 to 100 notes, total chunks rose from 62 to 125. Reranked latency rose 2.46× on CPU and 1.44× on GPU.
- Reranking drove most of the latency growth in both runs. The growth rate differed between the two setups.

Logs: [CPU](tests/log/search_latency_20261127T171636048909Z.csv) · [GPU](tests/log/gpu/search_latency_20261127T174254618094Z.csv)


TODO: solve later: StorageService line 94 : hardcoded reranker chunk window size and overlap. 



## Tests (2026/12/06)
### GPU - `EMBEDDING MODEL`
#### sentence-transformers/all-MiniLM-L6-v2
    Will test
    ```
    EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
    QDRANT_VECTOR_LENGTH=384
    ```
    Ran: 
    ```docker compose -f docker-compose.test.yml exec backend python3 -m tests.test_search_latency -v```
    This test compares vector search latency + rerank enabled latency difference.
    ```
    Embedding model: sentence-transformers/all-MiniLM-L6-v2
    Reranker model: BAAI/bge-reranker-v2-m3
    Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
    1 |            1 |         172 |                   14.1 |                  37.0
    5 |            6 |        1757 |                   18.9 |                 131.6
    10 |           12 |        3577 |                   19.7 |                 289.8
    20 |           25 |        7936 |                   27.6 |                 465.8
    50 |           62 |       19467 |                   50.6 |                1726.6
    100 |          125 |       39717 |                   74.2 |                2340.1
    Saved results to /app/tests/log/search_latency_20261206T040921643680Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T040921643680Z/metadata.json
    ```

    Vector search speed is pretty solid at 100 notes. 
    I wonder if there's a targeted vector search only test.
    Will see what `test_similarity_search_quality` gives. 
    Running `docker compose -f docker-compose.test.yml exec backend python3 -m tests.test_similarity_search_quality -v`
    ```
    test_similarity_search_quality (__main__.SimilaritySearchQualityTest) ...
    Embedding model: sentence-transformers/all-MiniLM-L6-v2

    original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917
    hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771
    messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812
    vocabulary_mismatch | Hit@1: 0.600 | Hit@3: 1.000 | MRR: 0.783
    bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.878
    
    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T042841579677Z
    ```
    Ok this test shows quality, not latency.
    Avg MRR: 4.161 / 5 = 0.8322

    So from both tests we have for `sentence-transformers/all-MiniLM-L6-v2`:
    `74.2ms` at 100 notes, 125 chunks, 39717 input_chars
    Avg MRR: 0.8322

    ok now I know I need to reload the whole thing to register new changes in env. (swap model)
    but I remember having created a script for this already.

    Can execute ```.\run_cpu_test.ps1``` from root folder. Asks for test name. Swap .env and just run it.
    Okay, this file was outdated, used to target cpu compose only. Now after update 
    ```
    # CPU (default)
    .\run_test.ps1 test_smoketest
    # GPU
    .\run_test.ps1 test_smoketest -Mode gpu
    ```
    All i need now is to swap .env and run gpu version

#### BAAI/bge-small-en
    .env (GPU) updated to
    ```
    EMBEDDING_MODEL=BAAI/bge-small-en
    QDRANT_VECTOR_LENGTH=384
    ```
    Will run the ```.\run_test.ps1 test_search_latency -Mode gpu``` and launch same latency test with reloaded `.env`
    ```
    1 |            1 |         172 |                   19.6 |                  35.8
    5 |            6 |        1757 |                   24.6 |                 163.5
    10 |           12 |        3577 |                   24.0 |                 347.2
    20 |           25 |        7936 |                   34.7 |                 590.3
    50 |           62 |       19467 |                   49.8 |                1039.9
    100 |          125 |       39717 |                   76.3 |                2362.9
    Saved results to /app/tests/log/search_latency_20261206T050200567547Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T050200567547Z/metadata.json
    ```
    Okay seems like latency increased from previous embedder model `74.2ms` -> `76.3` = 4.8ms difference
    Now will run the accuracy test for this model ```.\run_test.ps1 test_similarity_search_quality -Mode gpu```

    ```
    ----------------------------------------------------------------------
    Embedding model: BAAI/bge-small-en
    
    original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917
    hard | Hit@1: 0.625 | Hit@3: 0.875 | MRR: 0.740
    messy_notes | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.875
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 0.900 | MRR: 0.825
    bad_queries | Hit@1: 0.615 | Hit@3: 0.846 | MRR: 0.740

    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T050901344909Z
    Ran 1 test in 9.991s
    ```
    Avg MRR: 4.097 / 5 = 0.8194

    Lets look at old run, where loss happens > 
    ```
    Embedding model: sentence-transformers/all-MiniLM-L6-v2

    original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 (same)
    hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771                 ( BAAI loses by 4.18 %) 
    messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812          ( BAAI wins by 7.75 % )
    vocabulary_mismatch | Hit@1: 0.600 | Hit@3: 1.000 | MRR: 0.783  ( BAAI wins by 5.36 % )
    bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.878          ( BAAI loses by 18.6 % )
    ```
    BAAI seems to lose mostly on `bad_queries` and an `original` tests, while improving on messy notes/vocab_mismatch.
    
    Ok swapping env.

#### BAAI/bge-base-en-v1.5
    ```
    EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
    QDRANT_VECTOR_LENGTH=768
    ```
    Okay Qdrant dimension changed, but the test runner script didn't clear Qdrant. Added `-ResetData` option.
    ```
    .\run_test.ps1 test_search_latency -Mode gpu -ResetData
    .\run_test.ps1 test_similarity_search_quality -Mode gpu -ResetData
    ```
    Results:
    ```
    test_search_latency_by_note_count (__main__.SearchLatencyTest) ...
    Embedding model: BAAI/bge-base-en-v1.5
    Reranker model: BAAI/bge-reranker-v2-m3

    Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
    First reranked request (excluded): 4507.5 ms
    1 |            1 |         172 |                   34.2 |                  79.4
    5 |            6 |        1757 |                   22.5 |                 167.2
    10 |           12 |        3577 |                   23.4 |                 376.3
    20 |           25 |        7936 |                   29.2 |                 589.2
    50 |           62 |       19467 |                   45.3 |                1056.0
    100 |          125 |       39717 |                   74.8 |                3024.3
    Saved results to /app/tests/log/search_latency_20261206T054546857213Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T054546857213Z/metadata.json

    ----------------------------------------------------------------------
    test_similarity_search_quality (__main__.SimilaritySearchQualityTest) ... ok

    Embedding model: BAAI/bge-base-en-v1.5

    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000
    hard | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854
    messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833
    bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930

    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T054643692224Z

    ----------------------------------------------------------------------
    ```
    Best so far

#### BAAI/bge-large-en-v1.5
    ```
    EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
    QDRANT_VECTOR_LENGTH=1024
    ```
    Results:
    ```
    test_search_latency_by_note_count (__main__.SearchLatencyTest) ...
    Embedding model: BAAI/bge-large-en-v1.5
    Reranker model: BAAI/bge-reranker-v2-m3

    Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
    First reranked request (excluded): 4668.2 ms
    1 |            1 |         172 |                   42.9 |                  67.0
    5 |            6 |        1757 |                   33.8 |                 148.9
    10 |           12 |        3577 |                   36.4 |                 301.4
    20 |           25 |        7936 |                   40.9 |                 495.5
    50 |           62 |       19467 |                   55.2 |                1088.1
    100 |          125 |       39717 |                   83.3 |                2158.3
    Saved results to /app/tests/log/search_latency_20261206T055803696956Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T055803696956Z/metadata.json
    ok

    Waiting for the gpu test backend...
    test_similarity_search_quality (__main__.SimilaritySearchQualityTest) ...
    Embedding model: BAAI/bge-large-en-v1.5

    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000
    hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771
    messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833
    bad_queries | Hit@1: 0.769 | Hit@3: 0.923 | MRR: 0.865

    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T055945482530Z
    ok
    ```



#### intfloat/e5-large-v2
    ```
    EMBEDDING_MODEL=intfloat/e5-large-v2                # params: 335M
    QDRANT_VECTOR_LENGTH=1024
    ```
    Results:
    ```
    test_search_latency_by_note_count (__main__.SearchLatencyTest) ...
    Embedding model: intfloat/e5-large-v2
    Reranker model: BAAI/bge-reranker-v2-m3

    Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
    First reranked request (excluded): 3576.1 ms
    1 |            1 |         172 |                   41.3 |                  57.8
    5 |            6 |        1757 |                   29.9 |                 123.9
    10 |           12 |        3577 |                   48.7 |                 361.4
    20 |           25 |        7936 |                   44.9 |                 691.1
    50 |           62 |       19467 |                   60.7 |                1192.0
    100 |          125 |       39717 |                   82.1 |                2351.7
    Saved results to /app/tests/log/search_latency_20261206T060343649968Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T060343649968Z/metadata.json
    
    ----------------------------------------------------------------------

    Embedding model: intfloat/e5-large-v2
    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000
    hard | Hit@1: 0.500 | Hit@3: 0.875 | MRR: 0.698
    messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.850
    bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.927

    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T060415949865Z
    ```

#### Alibaba-NLP/gte-Qwen2-1.5B-instruct 
    ```
    EMBEDDING_MODEL=Alibaba-NLP/gte-Qwen2-1.5B-instruct   # params: 1.5B
    QDRANT_VECTOR_LENGTH=1536
    ```
    Results:
    ```
    test_search_latency_by_note_count (__main__.SearchLatencyTest) ...
    Embedding model: Alibaba-NLP/gte-Qwen2-1.5B-instruct
    Reranker model: BAAI/bge-reranker-v2-m3

    Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
    First reranked request (excluded): 3880.4 ms
    1 |            1 |         172 |                   57.5 |                  78.8
    5 |            6 |        1757 |                  124.3 |                 208.7
    10 |           12 |        3577 |                   67.7 |                 311.5
    20 |           25 |        7936 |                   96.3 |                 460.6
    50 |           62 |       19467 |                   74.8 |                1208.1
    100 |          125 |       39717 |                  104.8 |                2121.9
    Saved results to /app/tests/log/search_latency_20261206T062614685313Z/results.csv
    Saved model names to /app/tests/log/search_latency_20261206T062614685313Z/metadata.json
    
    ----------------------------------------------------------------------

    test_similarity_search_quality (__main__.SimilaritySearchQualityTest) ...
    Embedding model: Alibaba-NLP/gte-Qwen2-1.5B-instruct

    original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958
    hard | Hit@1: 0.750 | Hit@3: 0.875 | MRR: 0.844
    messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000
    vocabulary_mismatch | Hit@1: 0.800 | Hit@3: 1.000 | MRR: 0.900
    bad_queries | Hit@1: 0.923 | Hit@3: 1.000 | MRR: 0.962

    bad_queries | No expected note | Returned results: 5/5
    Saved results to /app/tests/log/similarity_search_quality_20261206T062702622341Z
    ```


## Dense summary:

## Tests embedder latency/accuracy
```
.\run_test.ps1 test_search_latency -Mode gpu -ResetData
.\run_test.ps1 test_similarity_search_quality -Mode gpu -ResetData
```

###  `sentence-transformers/all-MiniLM-L6-v2`:
`74.2ms` at 100 notes, 125 chunks, 39717 input_chars
Avg MRR: `0.8322`

###  `BAAI/bge-small-en`:
`76.3` at 100 notes, 125 chunks, 39717 input_chars (+4.8ms)
Avg MRR: `0.8194`  (-0.0128) MMR became worse a little (1.28%) - loses mostly on `bad_queries`

### `BAAI/bge-base-en-v1.5`
`74.8` at 100 notes, 125 chunks, 39717 input_chars
Avg MRR `0.8858` (BEST MRR so far)

### `BAAI/bge-large-en-v1.5`
`83.3ms` at 100
Avg MRR `0.8938` (new BEST MRR)

### `intfloat/e5-large-v2`
`82.1 ms` at 100
Avg MRR `0.8826` 

### `Alibaba-NLP/gte-Qwen2-1.5B-instruct`
`104.8 ms` at 100
Avg MRR `0.9328` (new BEST MRR) 

Okay - i want to test on actual testing dataset instead of OUR queries. Will see how this holds up.
I will use SciFact which contains
5,183 scientific abstracts and 300 test queries. The task is finding documents relevant to a scientific claim.

### SciFact implementation
https://github.com/beir-cellar/beir
```
New-Item -ItemType Directory -Force -Path ".\tests\datasets"

Invoke-WebRequest `
    -Uri "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip" `
    -OutFile ".\tests\datasets\scifact.zip"

Expand-Archive `
    -LiteralPath ".\tests\datasets\scifact.zip" `
    -DestinationPath ".\tests\datasets"
```
ok i checked query -> relevant mapping. Queries are NOT answered by mapped corpus_id text OR title at all. 
So this is bad for validating my semantic search.
New idea, MS MARCO Passage Ranking v1

### MS MARCO PAssage Ranking v1
Create folder 
```
New-Item -ItemType Directory -Force -Path ".\tests\datasets\msmarco"
```
Download dataset (approx 2.9 GB)
```
curl.exe -L --fail --retry 3 -C - `
    -o ".\tests\datasets\msmarco\collectionandqueries.tar.gz" `
    "https://msmarco-gkbqakfehxgtezgg.b01.azurefd.net/msmarcoranking/collectionandqueries.tar.gz"
```
Extract
```
tar -xzf ".\tests\datasets\msmarco\collectionandqueries.tar.gz" `
    -C ".\tests\datasets\msmarco"
```

ok so `qrels.dev.small.tsv` is query relationship file with format
q_id    | null    | c_id        | relevance
300674	| 0	      | 7067032	    | 1

`queries.dev.small.tsv` lets us get query text by id
q_id        | q_text
1048585	    | what is paula deen's brother

`collection.tsv` lets us get collection's text by id
c_id    | c_text 
8	    | In June 1942, the United States Army Corps of Engineersbegan the Manhattan Project- The secret name for the 2 atomic bombs.

**Important** Line number - 1 == c_id of the text. Might be useful
