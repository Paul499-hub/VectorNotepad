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

### --- Usefull
```.\run_test.ps1 test_smoketest -ResetData``` 
clears test db's

Ok so test for msmarco dataset was created
```
{
  "search_method": "vector",
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "reranker_model": null,
  "rerank": false,
  "qrel_limit": 1024,
  "point_limit": 128,
  "query_count": 971,
  "passage_count": 1024,
  "hit_at_1": 0.9783728115345005,
  "hit_at_3": 0.995880535530381,
  "mrr": 0.987181163803203,
  "median_elapsed_ms": 44.958341000011615
}
```
This is the smallest model and it's already getting 99% hit rate, potentially 
implying that my intentionally difficult but smaller dataset is more difficult.

----- 

## Tests (2026/12/09)
### CPU - `EMBEDDING MODEL QUALITY`
How good is each individual embedding model
```.\run_test.ps1 test_vector_search_quality -ResetData```

#### sentence-transformers/all-MiniLM-L6-v2
    Result
    ```
    Embedding model: sentence-transformers/all-MiniLM-L6-v2

    original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 21.0 ms
    hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 25.2 ms
    messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 27.0 ms
    vocabulary_mismatch | Hit@1: 0.600 | Hit@3: 1.000 | MRR: 0.783 | Median latency: 21.4 ms
    bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.878 | Median latency: 35.1 ms
    bad_queries | No expected note | Returned results: 5/5
    personal_notes | Hit@1: 0.537 | Hit@3: 1.000 | MRR: 0.769 | Median latency: 63.9 ms

    Overall (105 answerable queries) | MRR: 0.804 | Median latency: 43.5 ms
    ```
     

    
#### BAAI/bge-small-en
    .env (CPU) updated to
    ```
    EMBEDDING_MODEL=BAAI/bge-small-en
    QDRANT_VECTOR_LENGTH=384
    ```
    Result >>
    ```
    test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest.test_vector_search_latency_quality) ...
    Embedding model: BAAI/bge-small-en

    original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 23.4 ms
    hard | Hit@1: 0.625 | Hit@3: 0.875 | MRR: 0.740 | Median latency: 34.7 ms
    messy_notes | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.875 | Median latency: 47.7 ms
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 0.900 | MRR: 0.825 | Median latency: 31.6 ms
    bad_queries | Hit@1: 0.615 | Hit@3: 0.846 | MRR: 0.740 | Median latency: 46.9 ms
    bad_queries | No expected note | Returned results: 5/5
    personal_notes | Hit@1: 0.630 | Hit@3: 0.981 | MRR: 0.810 | Median latency: 64.6 ms

    Overall (105 answerable queries) | MRR: 0.815 | Median latency: 55.0 ms
    Saved results to /app/tests/log/vector_search_quality_20261210T093742089646Z
    ```


#### BAAI/bge-base-en-v1.5
    .env
    ```
    EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
    QDRANT_VECTOR_LENGTH=768
    ```
    Result >>
    ```
    Embedding model: BAAI/bge-base-en-v1.5
 
    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 42.8 ms
    hard | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 74.8 ms
    messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 63.9 ms
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 47.7 ms
    bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 34.9 ms
    bad_queries | No expected note | Returned results: 5/5
    personal_notes | Hit@1: 0.667 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 69.7 ms
    
    Overall (105 answerable queries) | MRR: 0.864 | Median latency: 60.3 ms
    Saved results to /app/tests/log/vector_search_quality_20261210T094240291755Z
    ```

#### BAAI/bge-large-en-v1.5
    Clear collection - vector len change
    ```.\run_test.ps1 test_vector_search_latency_quality -ResetData```
    .env
    ```
    EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
    QDRANT_VECTOR_LENGTH=1024
    ```
    Result >>
    ```
    Embedding model: BAAI/bge-large-en-v1.5

    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 120.6 ms
    hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 157.8 ms
    messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 96.0 ms
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 125.2 ms
    bad_queries | Hit@1: 0.769 | Hit@3: 0.923 | MRR: 0.865 | Median latency: 106.0 ms
    bad_queries | No expected note | Returned results: 5/5
    personal_notes | Hit@1: 0.778 | Hit@3: 1.000 | MRR: 0.886 | Median latency: 125.8 ms

    Overall (105 answerable queries) | MRR: 0.891 | Median latency: 124.9 ms
    Saved results to /app/tests/log/vector_search_quality_20261210T094946140161Z
    ```


#### intfloat/e5-large-v2
    .env
    ```
    EMBEDDING_MODEL=intfloat/e5-large-v2                # params: 335M
    QDRANT_VECTOR_LENGTH=1024
    ```
    Results >>
    ```
    test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest.test_vector_search_latency_quality) ...
    Embedding model: intfloat/e5-large-v2

    original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 141.8 ms
    hard | Hit@1: 0.500 | Hit@3: 0.875 | MRR: 0.698 | Median latency: 150.0 ms
    messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 155.8 ms
    vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.850 | Median latency: 125.8 ms
    bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.927 | Median latency: 118.3 ms
    bad_queries | No expected note | Returned results: 5/5
    personal_notes | Hit@1: 0.593 | Hit@3: 1.000 | MRR: 0.796 | Median latency: 147.3 ms
    Overall (105 answerable queries) | MRR: 0.844 | Median latency: 141.2 ms

    Saved results to /app/tests/log/vector_search_quality_20261210T095334748542Z
    ```

#### Alibaba-NLP/gte-Qwen2-1.5B-instruct
    .env 
    ```
    EMBEDDING_MODEL=Alibaba-NLP/gte-Qwen2-1.5B-instruct   # params: 1.5B
    QDRANT_VECTOR_LENGTH=1536
    ```
    Timeout was reached last time so now we give it 20 min
    ```.\run_test.ps1 test_vector_search_latency_quality -StartupTimeoutMinutes 20```
    Results >>>
    ```
    timeout
    ```


-----

### Summary:
#### sentence-transformers/all-MiniLM-L6-v2
    MRR: 0.804 | Median latency: 43.5 ms

#### BAAI/bge-small-en
    MRR: 0.815 | Median latency: 55.0 ms

#### BAAI/bge-base-en-v1.5
    MRR: 0.864 | Median latency: 60.3 ms (best MMR-latency combined)

#### BAAI/bge-large-en-v1.5
    MRR: 0.891 | Median latency: 124.9 ms (TOP MRR)

#### intfloat/e5-large-v2
    MRR: 0.844 | Median latency: 141.2 ms

#### Alibaba-NLP/gte-Qwen2-1.5B-instruct 
    -- timeout ---

### Note
okay so latency/accuracy on default (vec/rer)chunking is done (CPU side)
i need 3 more tests, + maybe graphs / plots if possible
3 tests:
- vector chunking changes (chunk limit, overlap)
- same for reranker
- scalability test (possibly using the dataset) - just for response time masurement for many notes.

created a test:
```.\run_test.ps1 test_vector_chunking```

## Tests (2026/12/10)
### CPU - `EMBEDDING MODEL CHUNKING INFLUENCE`

#### sentence-transformers/all-MiniLM-L6-v2
.env
```
    EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 # t_input_limit: 254
    QDRANT_VECTOR_LENGTH=384
```
If not allowed to run ps1 scripts
```
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```
Run
```
    .\run_test.ps1 test_vector_chunking
```
Add `-ResetData` to the above command if db had unwanted leftovers from previous tests.

##### Results
```
Waiting up to 5 minutes for the cpu test backend...

Embedding model: sentence-transformers/all-MiniLM-L6-v2
Dataset: 24 notes (35–641 words), 55 queries
test_vector_chunking (__main__.VectorChunkingTest.test_vector_chunking) ... Limit 64 → 64 tokens | Overlap 0 | 116 chunks | Indexing 5321.1 ms | Median search 26.7 ms | MRR 0.882 (single section 0.904, cross-section 0.848)
Limit 64 → 64 tokens | Overlap 16 | 140 chunks | Indexing 4582.1 ms | Median search 25.8 ms | MRR 0.885 (single section 0.859, cross-section 0.924)
Limit 64 → 64 tokens | Overlap 32 | 196 chunks | Indexing 6308.2 ms | Median search 26.3 ms | MRR 0.882 (single section 0.854, cross-section 0.924)
Limit 64 → 64 tokens | Overlap 64 | Skipped: POST /embed/update_vec_chunk_overlap/64: {"detail":"Chunk overlap must be smaller than the token budget"}
Limit 128 → 128 tokens | Overlap 0 | 66 chunks | Indexing 3894.1 ms | Median search 26.2 ms | MRR 0.856 (single section 0.861, cross-section 0.848)
Limit 128 → 128 tokens | Overlap 16 | 71 chunks | Indexing 4657.1 ms | Median search 25.8 ms | MRR 0.879 (single section 0.889, cross-section 0.864)
Limit 128 → 128 tokens | Overlap 32 | 76 chunks | Indexing 3887.7 ms | Median search 25.8 ms | MRR 0.889 (single section 0.846, cross-section 0.955)
Limit 128 → 128 tokens | Overlap 64 | 96 chunks | Indexing 5461.2 ms | Median search 26.5 ms | MRR 0.885 (single section 0.899, cross-section 0.864)
Limit 256 → 254 tokens | Overlap 0 | 38 chunks | Indexing 3232.3 ms | Median search 26.6 ms | MRR 0.855 (single section 0.846, cross-section 0.867)
Limit 256 → 254 tokens | Overlap 16 | 38 chunks | Indexing 2858.8 ms | Median search 27.9 ms | MRR 0.865 (single section 0.836, cross-section 0.909)
Limit 256 → 254 tokens | Overlap 32 | 39 chunks | Indexing 2974.9 ms | Median search 25.4 ms | MRR 0.859 (single section 0.846, cross-section 0.879)
Limit 256 → 254 tokens | Overlap 64 | 40 chunks | Indexing 3602.4 ms | Median search 25.0 ms | MRR 0.863 (single section 0.870, cross-section 0.852)
Limit 512 → 254 tokens | Overlap 0 | 38 chunks | Indexing 2921.5 ms | Median search 24.9 ms | MRR 0.855 (single section 0.846, cross-section 0.867)
Limit 512 → 254 tokens | Overlap 16 | 38 chunks | Indexing 2924.1 ms | Median search 25.2 ms | MRR 0.865 (single section 0.836, cross-section 0.909)
Limit 512 → 254 tokens | Overlap 32 | 39 chunks | Indexing 3282.7 ms | Median search 25.3 ms | MRR 0.859 (single section 0.846, cross-section 0.879)
Limit 512 → 254 tokens | Overlap 64 | 40 chunks | Indexing 4046.6 ms | Median search 29.3 ms | MRR 0.863 (single section 0.870, cross-section 0.852)
ok
```
The "Limit" line with an arrow means (requeted_limit) -> (real_capped_limit)
Therefore last line is 254 not 512 actually used for a test, since embedder supports only this many tokens at once
Cross section MRR (where query targets information from different parts of notes) is slightly bigger
but i don't see a strong effect here.

#### BAAI/bge-small-en
.env
```
    EMBEDDING_MODEL=BAAI/bge-small-en # t_input_limit: 510
    QDRANT_VECTOR_LENGTH=384
```
Run
```
    .\run_test.ps1 test_vector_chunking -ResetData
```
##### Results
```
Waiting up to 5 minutes for the cpu test backend...
test_vector_chunking (__main__.VectorChunkingTest.test_vector_chunking) ...
Embedding model: BAAI/bge-small-en
Dataset: 24 notes (35–641 words), 55 queries
Limit 64 → 64 tokens | Overlap 0 | 116 chunks | Indexing 10828.3 ms | Median search 36.3 ms | MRR 0.873 (single section 0.843, cross-section 0.917)
Limit 64 → 64 tokens | Overlap 16 | 140 chunks | Indexing 10284.1 ms | Median search 34.6 ms | MRR 0.859 (single section 0.816, cross-section 0.924)
Limit 64 → 64 tokens | Overlap 32 | 196 chunks | Indexing 11780.2 ms | Median search 35.1 ms | MRR 0.905 (single section 0.871, cross-section 0.955)
Limit 64 → 64 tokens | Overlap 64 | Skipped: POST /embed/update_vec_chunk_overlap/64: {"detail":"Chunk overlap must be smaller than the token budget"}
Limit 128 → 128 tokens | Overlap 0 | 66 chunks | Indexing 5065.9 ms | Median search 29.6 ms | MRR 0.768 (single section 0.717, cross-section 0.845)
Limit 128 → 128 tokens | Overlap 16 | 71 chunks | Indexing 4891.8 ms | Median search 30.6 ms | MRR 0.788 (single section 0.707, cross-section 0.909)
Limit 128 → 128 tokens | Overlap 32 | 76 chunks | Indexing 5495.9 ms | Median search 30.4 ms | MRR 0.786 (single section 0.689, cross-section 0.932)
Limit 128 → 128 tokens | Overlap 64 | 96 chunks | Indexing 6337.4 ms | Median search 30.6 ms | MRR 0.851 (single section 0.801, cross-section 0.924)
Limit 256 → 256 tokens | Overlap 0 | 38 chunks | Indexing 4052.5 ms | Median search 29.9 ms | MRR 0.881 (single section 0.836, cross-section 0.947)
Limit 256 → 256 tokens | Overlap 16 | 38 chunks | Indexing 3649.2 ms | Median search 29.5 ms | MRR 0.857 (single section 0.807, cross-section 0.932)
Limit 256 → 256 tokens | Overlap 32 | 38 chunks | Indexing 3394.1 ms | Median search 32.3 ms | MRR 0.856 (single section 0.826, cross-section 0.902)
Limit 256 → 256 tokens | Overlap 64 | 39 chunks | Indexing 3790.3 ms | Median search 35.4 ms | MRR 0.865 (single section 0.810, cross-section 0.947)
Limit 512 → 510 tokens | Overlap 0 | 29 chunks | Indexing 3839.9 ms | Median search 34.1 ms | MRR 0.788 (single section 0.821, cross-section 0.738)
Limit 512 → 510 tokens | Overlap 16 | 29 chunks | Indexing 3792.6 ms | Median search 33.7 ms | MRR 0.775 (single section 0.804, cross-section 0.730)
Limit 512 → 510 tokens | Overlap 32 | 29 chunks | Indexing 4004.3 ms | Median search 34.0 ms | MRR 0.766 (single section 0.760, cross-section 0.775)
Limit 512 → 510 tokens | Overlap 64 | 29 chunks | Indexing 3899.5 ms | Median search 31.8 ms | MRR 0.771 (single section 0.774, cross-section 0.768)
Saved results to /app/tests/log/vector_chunking_20261210T014007999441Z
ok
```
This  model - while being simmilar in speed - has a bigger input limit of 510 tokens
Model seems to drop in retrieval quality near limit 510 tokens input.

#### BAAI/bge-base-en-v1.5
.env
```
    EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
    QDRANT_VECTOR_LENGTH=768
```
Run
```
    .\run_test.ps1 test_vector_chunking -ResetData
```
##### Results
```
Embedding model: BAAI/bge-base-en-v1.5
Dataset: 24 notes (35–641 words), 55 queries
Limit 64 → 64 tokens | Overlap 0 | 116 chunks | Indexing 11213.6 ms | Median search 42.1 ms | MRR 0.906 (single section 0.902, cross-section 0.913)
Limit 64 → 64 tokens | Overlap 16 | 140 chunks | Indexing 13065.9 ms | Median search 42.9 ms | MRR 0.897 (single section 0.859, cross-section 0.955)
Limit 64 → 64 tokens | Overlap 32 | 196 chunks | Indexing 16589.0 ms | Median search 44.3 ms | MRR 0.912 (single section 0.874, cross-section 0.970)
Limit 64 → 64 tokens | Overlap 64 | Skipped: POST /embed/update_vec_chunk_overlap/64: {"detail":"Chunk overlap must be smaller than the token budget"}
Limit 128 → 128 tokens | Overlap 0 | 66 chunks | Indexing 8920.7 ms | Median search 42.0 ms | MRR 0.894 (single section 0.883, cross-section 0.911)
Limit 128 → 128 tokens | Overlap 16 | 71 chunks | Indexing 8980.7 ms | Median search 54.4 ms | MRR 0.912 (single section 0.909, cross-section 0.917)
Limit 128 → 128 tokens | Overlap 32 | 76 chunks | Indexing 11635.3 ms | Median search 52.9 ms | MRR 0.920 (single section 0.881, cross-section 0.977)
Limit 128 → 128 tokens | Overlap 64 | 96 chunks | Indexing 15100.9 ms | Median search 52.3 ms | MRR 0.908 (single section 0.886, cross-section 0.939)
Limit 256 → 256 tokens | Overlap 0 | 38 chunks | Indexing 8999.8 ms | Median search 57.2 ms | MRR 0.890 (single section 0.855, cross-section 0.943)
Limit 256 → 256 tokens | Overlap 16 | 38 chunks | Indexing 7782.1 ms | Median search 53.9 ms | MRR 0.895 (single section 0.861, cross-section 0.947)
Limit 256 → 256 tokens | Overlap 32 | 38 chunks | Indexing 8583.2 ms | Median search 50.9 ms | MRR 0.875 (single section 0.860, cross-section 0.898)
Limit 256 → 256 tokens | Overlap 64 | 39 chunks | Indexing 14762.3 ms | Median search 53.2 ms | MRR 0.862 (single section 0.854, cross-section 0.875)
Limit 512 → 510 tokens | Overlap 0 | 29 chunks | Indexing 8792.1 ms | Median search 51.4 ms | MRR 0.784 (single section 0.790, cross-section 0.774)
Limit 512 → 510 tokens | Overlap 16 | 29 chunks | Indexing 7770.9 ms | Median search 51.8 ms | MRR 0.797 (single section 0.805, cross-section 0.786)
Limit 512 → 510 tokens | Overlap 32 | 29 chunks | Indexing 7698.1 ms | Median search 53.6 ms | MRR 0.783 (single section 0.781, cross-section 0.786)
Limit 512 → 510 tokens | Overlap 64 | 29 chunks | Indexing 7633.9 ms | Median search 50.8 ms | MRR 0.795 (single section 0.810, cross-section 0.773)
ok
```
Simmilar pattern to before again - smaller chunk limit = better performance it seems.
Model token limit is 510

#### BAAI/bge-large-en-v1.5
.env
```
    EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
    QDRANT_VECTOR_LENGTH=1024
```
Run
```
    .\run_test.ps1 test_vector_chunking -ResetData
```
##### Results
```
test_vector_chunking (__main__.VectorChunkingTest.test_vector_chunking) ...
Embedding model: BAAI/bge-large-en-v1.5
Dataset: 24 notes (35–641 words), 55 queries
Limit 64 → 64 tokens | Overlap 0 | 116 chunks | Indexing 28657.8 ms | Median search 97.2 ms | MRR 0.880 (single section 0.851, cross-section 0.924)
Limit 64 → 64 tokens | Overlap 16 | 140 chunks | Indexing 35604.7 ms | Median search 112.5 ms | MRR 0.892 (single section 0.880, cross-section 0.909)
Limit 64 → 64 tokens | Overlap 32 | 196 chunks | Indexing 55683.3 ms | Median search 115.3 ms | MRR 0.894 (single section 0.874, cross-section 0.924)
Limit 64 → 64 tokens | Overlap 64 | Skipped: POST /embed/update_vec_chunk_overlap/64: {"detail":"Chunk overlap must be smaller than the token budget"}
Limit 128 → 128 tokens | Overlap 0 | 66 chunks | Indexing 26832.2 ms | Median search 119.1 ms | MRR 0.918 (single section 0.924, cross-section 0.909)
Limit 128 → 128 tokens | Overlap 16 | 71 chunks | Indexing 33793.8 ms | Median search 116.6 ms | MRR 0.914 (single section 0.902, cross-section 0.932)
Limit 128 → 128 tokens | Overlap 32 | 76 chunks | Indexing 31723.6 ms | Median search 120.7 ms | MRR 0.909 (single section 0.879, cross-section 0.955)
Limit 128 → 128 tokens | Overlap 64 | 96 chunks | Indexing 43584.6 ms | Median search 119.8 ms | MRR 0.925 (single section 0.895, cross-section 0.970)
Limit 256 → 256 tokens | Overlap 0 | 38 chunks | Indexing 22942.0 ms | Median search 118.7 ms | MRR 0.883 (single section 0.865, cross-section 0.911)
Limit 256 → 256 tokens | Overlap 16 | 38 chunks | Indexing 22298.3 ms | Median search 118.6 ms | MRR 0.902 (single section 0.887, cross-section 0.924)
Limit 256 → 256 tokens | Overlap 32 | 38 chunks | Indexing 23621.1 ms | Median search 118.9 ms | MRR 0.858 (single section 0.867, cross-section 0.845)
Limit 256 → 256 tokens | Overlap 64 | 39 chunks | Indexing 24753.3 ms | Median search 123.2 ms | MRR 0.859 (single section 0.836, cross-section 0.894)
Limit 512 → 510 tokens | Overlap 0 | 29 chunks | Indexing 20881.7 ms | Median search 122.2 ms | MRR 0.773 (single section 0.779, cross-section 0.765)
Limit 512 → 510 tokens | Overlap 16 | 29 chunks | Indexing 28808.5 ms | Median search 126.2 ms | MRR 0.791 (single section 0.804, cross-section 0.772)
Limit 512 → 510 tokens | Overlap 32 | 29 chunks | Indexing 23296.4 ms | Median search 122.2 ms | MRR 0.784 (single section 0.788, cross-section 0.778)
Limit 512 → 510 tokens | Overlap 64 | 29 chunks | Indexing 22931.5 ms | Median search 126.6 ms | MRR 0.786 (single section 0.811, cross-section 0.748)
Saved results to /app/tests/log/vector_chunking_20261210T015926782729Z
ok
```
Previous results might have had a bias towards 64 chunk limit because of note generation script/test data.
Now it's more even'd out. MRR still drops after approaching 510 limit. 
Overlap helps in cross-section queries.


#### intfloat/e5-large-v2 
.env
```
    EMBEDDING_MODEL=intfloat/e5-large-v2                # params: 335M
    QDRANT_VECTOR_LENGTH=1024
```
Run
```
    .\run_test.ps1 test_vector_chunking -ResetData
```
##### Results
```
Embedding model: intfloat/e5-large-v2
test_vector_chunking (__main__.VectorChunkingTest.test_vector_chunking) ... Dataset: 24 notes (35–641 words), 55 queries
Limit 64 → 64 tokens | Overlap 0 | 119 chunks | Indexing 36597.6 ms | Median search 113.8 ms | MRR 0.894 (single section 0.889, cross-section 0.902)
Limit 64 → 64 tokens | Overlap 16 | 151 chunks | Indexing 44099.1 ms | Median search 110.8 ms | MRR 0.964 (single section 0.939, cross-section 1.000)
Limit 64 → 64 tokens | Overlap 32 | 212 chunks | Indexing 54698.8 ms | Median search 109.6 ms | MRR 0.912 (single section 0.874, cross-section 0.970)
Limit 64 → 64 tokens | Overlap 64 | Skipped: POST /embed/update_vec_chunk_overlap/64: {"detail":"Chunk overlap must be smaller than the token budget"}
Limit 128 → 128 tokens | Overlap 0 | 67 chunks | Indexing 25352.7 ms | Median search 115.2 ms | MRR 0.888 (single section 0.919, cross-section 0.841)
Limit 128 → 128 tokens | Overlap 16 | 72 chunks | Indexing 30862.5 ms | Median search 114.3 ms | MRR 0.915 (single section 0.904, cross-section 0.932)
Limit 128 → 128 tokens | Overlap 32 | 77 chunks | Indexing 34127.0 ms | Median search 114.9 ms | MRR 0.920 (single section 0.912, cross-section 0.932)
Limit 128 → 128 tokens | Overlap 64 | 99 chunks | Indexing 43571.2 ms | Median search 117.2 ms | MRR 0.921 (single section 0.919, cross-section 0.924)
Limit 256 → 256 tokens | Overlap 0 | 38 chunks | Indexing 24633.0 ms | Median search 117.6 ms | MRR 0.922 (single section 0.885, cross-section 0.977)
Limit 256 → 256 tokens | Overlap 16 | 38 chunks | Indexing 24343.0 ms | Median search 117.9 ms | MRR 0.941 (single section 0.932, cross-section 0.955)
Limit 256 → 256 tokens | Overlap 32 | 39 chunks | Indexing 23371.4 ms | Median search 119.5 ms | MRR 0.926 (single section 0.907, cross-section 0.955)
Limit 256 → 256 tokens | Overlap 64 | 40 chunks | Indexing 24978.8 ms | Median search 119.4 ms | MRR 0.961 (single section 0.949, cross-section 0.977)
Limit 512 → 510 tokens | Overlap 0 | 29 chunks | Indexing 20687.7 ms | Median search 118.5 ms | MRR 0.933 (single section 0.919, cross-section 0.955)
Limit 512 → 510 tokens | Overlap 16 | 29 chunks | Indexing 21248.1 ms | Median search 120.5 ms | MRR 0.933 (single section 0.919, cross-section 0.955)
Limit 512 → 510 tokens | Overlap 32 | 29 chunks | Indexing 22315.1 ms | Median search 149.1 ms | MRR 0.933 (single section 0.919, cross-section 0.955)
Limit 512 → 510 tokens | Overlap 64 | 29 chunks | Indexing 24589.5 ms | Median search 129.8 ms | MRR 0.932 (single section 0.917, cross-section 0.955)
Saved results to /app/tests/log/vector_chunking_20261210T021213736192Z
```
MRR does NOT drop for this model at 510 limit. 
Only smaller models seem to be affected by 510 boundary MRR negative effect.


### Note
ok changed default embedding overlap / chunking limit to 
ch_lim = 128  overlap = 32 
Best model so far is BAAI/bge-base-en-v1.5
and these params are it's best chunking test result.
Other models also seem to prefer this chunking zone aswell (previous config used model's max input size as limit - but this produced diminishing MRR)

Model	MRR at 128/32	Best MRR in its sweep
MiniLM	0.889	0.889
BGE Small	0.786	0.905 at 64/32
BGE Base	0.920	0.920
BGE Large	0.909	0.925 at 128/64
E5 Large	0.920	0.964 at 64/16

| Model | Best tested setting | Shared default `128/32` | Worst tested setting |
|---|---|---|---|
| MiniLM | `128/32` → **0.889** | **0.889** | `254/0` → **0.855** |
| BGE Small | `64/32` → **0.905** | **0.786** | `510/32` → **0.766** |
| BGE Base | `128/32` → **0.920** | **0.920** | `510/32` → **0.783** |
| BGE Large | `128/64` → **0.925** | **0.909** | `510/0` → **0.773** |
| E5 Large | `64/16` → **0.964** | **0.920** | `128/0` → **0.888** |

E5 Large was the only model whose worst tested setting was below its maximum chunk limit.

### CPU - `RERANKER QUALITY`
How good is reranker quality alone (query, all answers) fed into reranker and we 
see how often it ranks the correct note to top1, top3. 
I added final avg MRR, latency reporting.
Test checks agains 51 queries from different generated datasets.
| Dataset | Queries |
|---|---:|
| Original | 12 |
| Hard | 8 |
| Messy notes | 8 |
| Vocabulary mismatch | 10 |
| Bad queries | 13 |
| **Total** | **51** |

```
.\run_test.ps1 test_reranker_quality -ResetData
```
#### cross-encoder/ms-marco-MiniLM-L2-v2
```
OK

Reranker model: cross-encoder/ms-marco-MiniLM-L2-v2
original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median rerank latency: 46.8 ms
hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median rerank latency: 61.1 ms
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median rerank latency: 57.8 ms
vocabulary_mismatch | Hit@1: 0.400 | Hit@3: 0.800 | MRR: 0.593 | Median rerank latency: 28.6 ms
bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.885 | Median rerank latency: 53.2 ms
Overall (51 answerable queries) | MRR: 0.835 | Median rerank latency: 53.5 ms
Saved results to /app/tests/log/reranker_quality_20261210T043730507396Z
```
MRR: 0.835 | Median rerank latency: 53.5 ms

#### cross-encoder/ms-marco-MiniLM-L6-v2
```
test_reranker_quality (__main__.RerankerQualityTest.test_reranker_quality) ...
Reranker model: cross-encoder/ms-marco-MiniLM-L6-v2
original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median rerank latency: 68.5 ms
hard | Hit@1: 0.500 | Hit@3: 1.000 | MRR: 0.729 | Median rerank latency: 111.7 ms
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median rerank latency: 167.5 ms
vocabulary_mismatch | Hit@1: 0.500 | Hit@3: 0.900 | MRR: 0.725 | Median rerank latency: 72.9 ms
bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.904 | Median rerank latency: 151.0 ms
Overall (51 answerable queries) | MRR: 0.869 | Median rerank latency: 126.1 ms
Saved results to /app/tests/log/reranker_quality_20261210T044407203696Z
```
MRR: 0.869 | Median rerank latency: 126.1 ms

#### BAAI/bge-reranker-v2-m3
```
test_reranker_quality (__main__.RerankerQualityTest.test_reranker_quality) ...
Reranker model: BAAI/bge-reranker-v2-m3
original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median rerank latency: 1453.1 ms
hard | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median rerank latency: 2635.3 ms
messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median rerank latency: 3526.9 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median rerank latency: 1771.6 ms
bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.927 | Median rerank latency: 3728.6 ms
Overall (51 answerable queries) | MRR: 0.926 | Median rerank latency: 2626.2 ms
Saved results to /app/tests/log/reranker_quality_20261210T044220609129Z
ok
```
MRR: 0.926 | Median rerank latency: 2626.2 ms
Massive increase of latency

### CPU - `EMBEDDER-RERANKER INTEGRATION`
```.\run_test.ps1 test_reranker_quality -ResetData```
Does reranker + embedder models work together to produce
better results or not. Measuring two cases, seperately tested embedder outperforms reranker and reverse of this.
```
.\run_test.ps1 test_search_reranking_comparison -ResetData
```

#### sentence-transformers/all-MiniLM-L6-v2 + cross-encoder/ms-marco-MiniLM-L2-v2
Case 1 reranker (MRR: 0.835) outperforms embedder (MRR: 0.804) - does combined score increase ?
```
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
QDRANT_VECTOR_LENGTH=384
# TEST_INFO 
# >>> tok_input_limit  254  |  best_emb_ch_lim  128 | best_ch_overlap 32 | model_test_median 36.5 ms
# >>> MRR: 0.804

RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L2-v2
# TEST_INFO >>> MRR: 0.835 | Median rerank latency: 53.5 ms
```
##### Result
```
test_search_reranking_comparison (__main__.SearchRerankingComparisonTest.test_search_reranking_comparison) ...
Embedding model: sentence-transformers/all-MiniLM-L6-v2
Reranker model: cross-encoder/ms-marco-MiniLM-L2-v2

original | Rerank off | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 19.0 ms
original | Rerank on | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median latency: 69.7 ms
hard | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 18.9 ms
hard | Rerank on | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 129.5 ms
messy_notes | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 17.7 ms
messy_notes | Rerank on | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 111.7 ms
vocabulary_mismatch | Rerank off | Hit@1: 0.600 | Hit@3: 1.000 | MRR: 0.783 | Median latency: 16.9 ms
vocabulary_mismatch | Rerank on | Hit@1: 0.400 | Hit@3: 0.800 | MRR: 0.593 | Median latency: 78.1 ms
bad_queries | Rerank off | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.878 | Median latency: 18.9 ms
bad_queries | Rerank on | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.885 | Median latency: 98.5 ms

MRR delta by dataset | original +0.042 | hard 0.000 | messy_notes +0.125 | vocabulary_mismatch -0.190 | bad_queries +0.006
Overall MRR delta (51 answerable queries) | Rerank on − off: -0.006
Saved results to /app/tests/log/search_reranking_comparison_20261210T053253118115Z
ok
```
##### Conclusion
Total accuracy seems simmilar. Reranker seems to help with messy notes/queries
but made vocabulary_mismatch result worse.
(this could be bad if bm25 finds relevant vobabulary and we expect vector search to do meaning matching)


#### BAAI/bge-large-en-v1.5 + cross-encoder/ms-marco-MiniLM-L2-v2
Case 2 embedder (MRR: 0.891) outperforms reranker (MRR: 0.835) - does combined score decrease ? 
```
# EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
# QDRANT_VECTOR_LENGTH=1024
# TEST_INFO 
# >>> tok_input_limit  510  |  best_emb_ch_lim  128 | best_ch_overlap 64 | model_test_median 122.3 ms
# >>> MRR: 0.891 (TOP MRR)

RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L2-v2
# TEST_INFO >>> MRR: 0.835 | Median rerank latency: 53.5 ms
```
##### Result
```
test_search_reranking_comparison (__main__.SearchRerankingComparisonTest.test_search_reranking_comparison) ...
Embedding model: BAAI/bge-large-en-v1.5
Reranker model: cross-encoder/ms-marco-MiniLM-L2-v2

ok
original | Rerank off | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 145.3 ms
original | Rerank on | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median latency: 273.2 ms
hard | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 151.8 ms
hard | Rerank on | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 308.4 ms
messy_notes | Rerank off | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 106.9 ms
messy_notes | Rerank on | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 233.4 ms
vocabulary_mismatch | Rerank off | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 97.5 ms
vocabulary_mismatch | Rerank on | Hit@1: 0.400 | Hit@3: 0.800 | MRR: 0.593 | Median latency: 221.2 ms
bad_queries | Rerank off | Hit@1: 0.769 | Hit@3: 0.923 | MRR: 0.865 | Median latency: 103.6 ms
bad_queries | Rerank on | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.885 | Median latency: 194.5 ms

MRR delta by dataset | original -0.042 | hard 0.000 | messy_notes -0.062 | vocabulary_mismatch -0.240 | bad_queries +0.019
Overall MRR delta (51 answerable queries) | Rerank on − off: -0.062
Saved results to /app/tests/log/search_reranking_comparison_20261210T054202781144Z
```
##### Conclusion
yes - score decreases when reranker scored worse alone.
This is because reranker scores rows AFTER embedder, so if embedder placed correct note 
at the top, reranker can incorrectly throw it's order down - since it scores each query - note text seperately, 
without taking into account embedder's values (potentially could use RRF)

#### BAAI/bge-base-en-v1.5 + rerankers (extra case)
Which reranker helps my target cpu embedder (MRR: 0.864)
```
# EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
# QDRANT_VECTOR_LENGTH=768
# TEST_INFO 
# >>> tok_input_limit  510  |  best_emb_ch_lim  128 | best_ch_overlap 32 | model_test_median 52.8 ms
# >>> MRR: 0.864 (best MMR-latency combined)
```

##### Result 1/3 (cross-encoder/ms-marco-MiniLM-L2-v2) >>>
.env
```
    RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L2-v2
    TEST_INFO >>> MRR: 0.835 | Median rerank latency: 53.5 ms
```
terminal output >>>
```
Embedding model: BAAI/bge-base-en-v1.5
Reranker model: cross-encoder/ms-marco-MiniLM-L2-v2

original | Rerank off | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 42.1 ms
original | Rerank on | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median latency: 106.0 ms
hard | Rerank off | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 61.7 ms
hard | Rerank on | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 242.0 ms
messy_notes | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 45.8 ms
messy_notes | Rerank on | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 142.9 ms
vocabulary_mismatch | Rerank off | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 36.3 ms
vocabulary_mismatch | Rerank on | Hit@1: 0.400 | Hit@3: 0.800 | MRR: 0.593 | Median latency: 112.8 ms
bad_queries | Rerank off | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 35.9 ms
bad_queries | Rerank on | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.885 | Median latency: 127.7 ms

MRR delta by dataset | original -0.042 | hard -0.083 | messy_notes +0.125 | vocabulary_mismatch -0.240 | bad_queries -0.045
Overall MRR delta (51 answerable queries) | Rerank on − off: -0.062
Saved results to /app/tests/log/search_reranking_comparison_20261210T055114853925Z
```
**Conclusion**
Simmilar result to first test - mostly hurts vocab_mismatch, which is important task for vector retrieval side.
Going to try a higher scoring reranker now

##### Result 2/3 (cross-encoder/ms-marco-MiniLM-L6-v2)>>> 
.env
```
    RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L6-v2
        TEST_INFO >>> MRR: 0.869 | Median rerank latency: 126.1 ms
```
terminal output >>>
```
test_search_reranking_comparison (__main__.SearchRerankingComparisonTest.test_search_reranking_comparison) ...
Embedding model: BAAI/bge-base-en-v1.5
Reranker model: cross-encoder/ms-marco-MiniLM-L6-v2

original | Rerank off | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 41.2 ms
original | Rerank on | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 184.6 ms
hard | Rerank off | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 42.3 ms
hard | Rerank on | Hit@1: 0.500 | Hit@3: 1.000 | MRR: 0.729 | Median latency: 306.4 ms
messy_notes | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 37.6 ms
messy_notes | Rerank on | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 252.0 ms
vocabulary_mismatch | Rerank off | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 41.4 ms
vocabulary_mismatch | Rerank on | Hit@1: 0.500 | Hit@3: 0.900 | MRR: 0.725 | Median latency: 257.0 ms
bad_queries | Rerank off | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 34.0 ms
bad_queries | Rerank on | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.904 | Median latency: 254.6 ms

MRR delta by dataset | original 0.000 | hard -0.125 | messy_notes +0.125 | vocabulary_mismatch -0.108 | bad_queries -0.026
Overall MRR delta (51 answerable queries) | Rerank on − off: -0.028
Saved results to /app/tests/log/search_reranking_comparison_20261210T060152511057Z
OK
```
**Conclusion**
Still reduces overall performance by a little


##### Result 3/3 (RERANKER_MODEL=BAAI/bge-reranker-v2-m3)>>>
.env
```
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
TEST_INFO >>> MRR: 0.926 | Median rerank latency: 2626.2 ms
```
**Note**
this reranker should outperform my BGE-base model, but i expect massive latency increase.
terminal output >>>
```
Embedding model: BAAI/bge-base-en-v1.5
Reranker model: BAAI/bge-reranker-v2-m3

original | Rerank off | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 49.5 ms
original | Rerank on | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 2790.6 ms
hard | Rerank off | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 53.6 ms
hard | Rerank on | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 6480.4 ms
messy_notes | Rerank off | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 61.8 ms
messy_notes | Rerank on | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 6191.6 ms
vocabulary_mismatch | Rerank off | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 40.7 ms
vocabulary_mismatch | Rerank on | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 3983.9 ms
bad_queries | Rerank off | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 45.6 ms
bad_queries | Rerank on | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.927 | Median latency: 4483.2 ms

MRR delta by dataset | original 0.000 | hard 0.000 | messy_notes +0.188 | vocabulary_mismatch 0.000 | bad_queries -0.003
Overall MRR delta (51 answerable queries) | Rerank on − off: +0.029
Saved results to /app/tests/log/search_reranking_comparison_20261210T061157368283Z
```
**Conclusion**
2% increase in search retrieval but latency is grows by 100x
Out of currently tested rerankers, BAAI base model does not receive substantial improvement 
without sacrificing latency

### CPU - `RERANKER+EMBEDDER LATENCY SCALING LAWs`
How does reranker scale with number of notes being scored
```
.\run_test.ps1 test_search_latency -ResetData
```
Test will generate iteratively larger ammount of fake searchable text,
which will be used to test vector retrieval time and reranker output time - their latency.
terminal output >>>
```
Embedding model: BAAI/bge-base-en-v1.5
Reranker model: cross-encoder/ms-marco-MiniLM-L2-v2

Notes | Total chunks | Input chars | Rerank off median (ms) | Rerank on median (ms)
First reranked request (excluded): 1722.5 ms
    1 |            1 |         172 |                   40.4 |                  45.1
    5 |            6 |        1757 |                   87.7 |                  74.3
   10 |           12 |        3577 |                   41.2 |                  89.8
   20 |           25 |        7936 |                   35.9 |                 235.9
   50 |           62 |       19467 |                   52.0 |                 406.4
  100 |          125 |       39717 |                   64.1 |                1116.4
  200 |          250 |       79542 |                   84.8 |                1456.4
  500 |          625 |      199017 |                  167.3 |                3311.6
Saved results to /app/tests/log/search_latency_20261210T071229409914Z/results.csv
```
Looks like linear scaling, reranker scaling worse after first 12 chunks.

### CPU - `BM25`
How well does BM25 search perform on it's own.
```
.\run_test.ps1 test_bm25_search_quality -ResetData
```
terminal output >>>
```
Search method: SQLite FTS5 BM25
original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.944
hard | Hit@1: 0.500 | Hit@3: 0.750 | MRR: 0.640
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938
vocabulary_mismatch | Hit@1: 0.000 | Hit@3: 0.000 | MRR: 0.113
bad_queries | Hit@1: 0.769 | Hit@3: 0.769 | MRR: 0.769
bad_queries | No expected note | Returned results: 3/5
personal_notes | Hit@1: 0.593 | Hit@3: 0.907 | MRR: 0.753
Saved results to /app/tests/log/bm25_search_quality_20261210T072426358340Z
```
Search quality lingers around 0.8 with one exception - vocabulary mismatch.
Vocab mismatch is expected to not work here since bm25 searches only for word's used in query.

### CPU - `HYBRID - BM25+VEC integration`
Does bm25 fused using rrf with vector search help retrieval (no reranking)
#### Re-run original BAAI-base emb quality test
So we can compare
```
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest.test_vector_search_latency_quality) ...
original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 37.0 ms
hard | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 57.1 ms
messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 39.2 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 36.0 ms
bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 38.2 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.667 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 71.4 ms

Overall (105 answerable queries) | MRR: 0.864 | Median latency: 61.1 ms
Saved results to /app/tests/log/vector_search_latency_quality_20261210T083832654773Z
```
Now does this improve after rank fusion with bm25
```
.\run_test.ps1 test_hybrid_search_quality -ResetData
```
terminal output >>>
```
test_hybrid_search_quality (__main__.HybridSearchQualityTest.test_hybrid_search_quality) ...
Search method: Vector + BM25 (RRF)
Embedding model: BAAI/bge-base-en-v1.5

original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median latency: 45.8 ms
hard | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 73.5 ms
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 50.4 ms
vocabulary_mismatch | Hit@1: 0.100 | Hit@3: 0.500 | MRR: 0.379 | Median latency: 91.6 ms
bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.892 | Median latency: 71.8 ms
personal_notes | Hit@1: 0.648 | Hit@3: 0.981 | MRR: 0.815 | Median latency: 209.5 ms

Overall (105 answerable queries) | MRR: 0.817 | Median latency: 134.0 ms
Saved results to /app/tests/log/hybrid_search_quality_20261210T082846918632Z
ok
```

##### Hybrid vs embedding only
| Dataset | MRR change |
|---|---:|
| Original | −4.2% |
| Hard | **+7.3%** |
| Messy notes | **+15.4%** |
| Vocabulary mismatch | **−54.5%** |
| Bad queries | −4.1% |
| Personal notes | −2.2% |
| **Overall** | **−5.5%** |

Vocabulary mismatch tasks really hurt bm25 - therefore it hurts the overall result aswell.
Some datasets `hard`, `messy notes` saw substantial increase, while others - loss in retrieval quality

##### Hybrid vs bm25 only
| Dataset | BM25 MRR | Hybrid MRR | MRR difference | Relative change |
|---|---:|---:|---:|---:|
| Original | 0.9444 | 0.9583 | +0.0139 | +1.5% |
| Hard | 0.6396 | 0.9167 | +0.2771 | +43.3% |
| Messy notes | 0.9375 | 0.9375 | 0.0000 | 0.0% |
| Vocabulary mismatch | 0.1128 | 0.3794 | +0.2667 | +236.5% |
| Bad queries | 0.7692 | 0.8916 | +0.1224 | +15.9% |
| Personal notes | 0.7526 | 0.8151 | +0.0625 | +8.3% |
| **Overall** | **0.7211** | **0.8165** | **+0.0954** | **+13.2%** |

Hybrid search outperforms raw bm25 in every aspect.


### CPU - `VECTOR_VARIANTS` --- have it but optional



### Try encryption git branch
One time run
```
# CPU
docker compose -f docker-compose.cpu.yml stop backend
docker compose -f docker-compose.cpu.yml build backend
docker compose -f docker-compose.cpu.yml run --rm --no-deps backend python3 -m app.encrypt_sqlite

# GPU
docker compose -f docker-compose.yml stop backend
docker compose -f docker-compose.yml build backend
docker compose -f docker-compose.yml run --rm --no-deps backend python3 -m app.encrypt_sqlite
```
Add env var pointer to it in compose >
SQLITE_DB_PATH: data/venote_cpu.encrypted.db

### Test on gpu (swapped pyhon)
gpu works fine
### Re-running the emb quality/latency tests on gpu
```.\run_test.ps1 test_vector_search_quality -Mode gpu -ResetData```

#### Embedding model: sentence-transformers/all-MiniLM-L6-v2 | params: 23M
```
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ...
Embedding model: sentence-transformers/all-MiniLM-L6-v2
original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 19.2 ms
hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 24.2 ms
messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 24.1 ms
vocabulary_mismatch | Hit@1: 0.600 | Hit@3: 1.000 | MRR: 0.783 | Median latency: 30.6 ms
bad_queries | Hit@1: 0.846 | Hit@3: 0.923 | MRR: 0.878 | Median latency: 34.5 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.537 | Hit@3: 1.000 | MRR: 0.769 | Median latency: 70.0 ms
Overall (105 answerable queries) | MRR: 0.804 | Median latency: 64.8 ms
Saved results to /app/tests/log/vector_search_quality_20261210T233753422865Z
ok
```
CPU latency (43.5 ms) -> GPU latency (64.8 ms)
Interesting, small models can run faster on cpu...

#### Embedding model: BAAI/bge-small-en | params: 33M
```
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ...
Embedding model: BAAI/bge-small-en
original | Hit@1: 0.833 | Hit@3: 1.000 | MRR: 0.917 | Median latency: 31.8 ms
hard | Hit@1: 0.625 | Hit@3: 0.875 | MRR: 0.740 | Median latency: 33.1 ms
messy_notes | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.875 | Median latency: 30.2 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 0.900 | MRR: 0.825 | Median latency: 26.6 ms
bad_queries | Hit@1: 0.615 | Hit@3: 0.846 | MRR: 0.740 | Median latency: 31.2 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.630 | Hit@3: 0.981 | MRR: 0.810 | Median latency: 74.1 ms
Overall (105 answerable queries) | MRR: 0.815 | Median latency: 69.8 ms
Saved results to /app/tests/log/vector_search_quality_20261210T234046908692Z
ok
```
(CPU) 55.0 ms -> (GPU) 69.8 ms
CPU model still faster, MRR same

#### Embedding model: BAAI/bge-base-en-v1.5 | params: 110M
```
Embedding model: BAAI/bge-base-en-v1.5
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ... ok

----------------------------------------------------------------------
original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 24.6 ms
hard | Hit@1: 0.750 | Hit@3: 1.000 | MRR: 0.854 | Median latency: 33.0 ms
messy_notes | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.812 | Median latency: 35.3 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 26.4 ms
bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.930 | Median latency: 34.9 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.667 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 75.9 ms
Overall (105 answerable queries) | MRR: 0.864 | Median latency: 69.2 ms
Saved results to /app/tests/log/vector_search_quality_20261210T234300239754Z
```
(CPU) 52.8 ms -> (GPU) 69.2 ms

#### Embedding model: BAAI/bge-large-en-v1.5 | params: 335M
```
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ...
Embedding model: BAAI/bge-large-en-v1.5
original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 36.1 ms
hard | Hit@1: 0.625 | Hit@3: 1.000 | MRR: 0.771 | Median latency: 43.0 ms
messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 45.2 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.833 | Median latency: 42.0 ms
bad_queries | Hit@1: 0.769 | Hit@3: 0.923 | MRR: 0.865 | Median latency: 40.8 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.778 | Hit@3: 1.000 | MRR: 0.886 | Median latency: 97.8 ms
Overall (105 answerable queries) | MRR: 0.891 | Median latency: 79.1 ms
Saved results to /app/tests/log/vector_search_quality_20261210T234611744190Z
ok
```
(CPU) 122.3 ms -> (GPU) 79.1 ms
Now gpu substantially outperforms in latency (1.55x)
So 110M -> 335M is the zone where GPU starts overtaking cpu in my setup


#### Embedding model: intfloat/e5-large-v2 |  params: 335M
```
Embedding model: intfloat/e5-large-v2
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ... original | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 51.8 ms
hard | Hit@1: 0.500 | Hit@3: 0.875 | MRR: 0.698 | Median latency: 41.9 ms
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938 | Median latency: 38.1 ms
vocabulary_mismatch | Hit@1: 0.700 | Hit@3: 1.000 | MRR: 0.850 | Median latency: 50.7 ms
bad_queries | Hit@1: 0.923 | Hit@3: 0.923 | MRR: 0.927 | Median latency: 37.6 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.593 | Hit@3: 1.000 | MRR: 0.796 | Median latency: 97.7 ms
Overall (105 answerable queries) | MRR: 0.844 | Median latency: 80.3 ms
Saved results to /app/tests/log/vector_search_quality_20261210T233251347740Z
ok
```
(CPU) 135.5 ms -> (GPU) 80.3 ms


#### Embedding model: Alibaba-NLP/gte-Qwen2-1.5B-instruct | params: 1.5B
```
Embedding model: Alibaba-NLP/gte-Qwen2-1.5B-instruct
test_vector_search_latency_quality (__main__.VectorSearchLatencyQualityTest) ... ok

----------------------------------------------------------------------
Ran 1 test in 33.781s

OK
original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.958 | Median latency: 60.2 ms
hard | Hit@1: 0.750 | Hit@3: 0.875 | MRR: 0.844 | Median latency: 87.9 ms
messy_notes | Hit@1: 1.000 | Hit@3: 1.000 | MRR: 1.000 | Median latency: 74.6 ms
vocabulary_mismatch | Hit@1: 0.800 | Hit@3: 1.000 | MRR: 0.900 | Median latency: 86.4 ms
bad_queries | Hit@1: 0.923 | Hit@3: 1.000 | MRR: 0.962 | Median latency: 80.7 ms
bad_queries | No expected note | Returned results: 5/5
personal_notes | Hit@1: 0.648 | Hit@3: 1.000 | MRR: 0.824 | Median latency: 112.4 ms
Overall (105 answerable queries) | MRR: 0.879 | Median latency: 103.2 ms
Saved results to /app/tests/log/vector_search_quality_20261210T235332207462Z
```
(CPU) timeout -> (GPU) 103.2 ms


#### Note - docker memory bottleneck (can't download 7B model)
My docker might have a memory bottleneck 9.7 GiB RAM
Check memory limit 
>>> [Math]::Round([double](docker info --format '{{.MemTotal}}') / 1GB, 2)
Open WSL config 
>>> notepad "$env:USERPROFILE\.wslconfig"
Quit Docker Desktop completely.
Run this in PowerShell to stop WSL so the new limit can take effect 
>>> wsl --shutdown
Reopen docker and verify limit
>>> [Math]::Round([double](docker info --format '{{.MemTotal}}') / 1GB, 2)
Result:
>>> 35.24
Old was 9.7.


### Get graphs maybe or any visual representations you can get 


### Issues.
Can overlap issue be solved ? 
Somehow passing context 

Unbalanced test dataset - 21 / 51 notes.


Which search configuration should a local notes app use when people remember the meaning of a note but use different words to find it, and how much latency does that configuration add on the target hardware?


### New test dataset xafs tests (QH queries)
Data is stored as seperate dp_* , and per embedder model so we 
dont need to re-download

#### For GPU run use add `-Mode gpu` 
.\run_test.ps1 test_xafs -Mode gpu -XafsPooled -AllEmbedders


#### Deletes and re-creates all dp_* for current .env embedder model
```
.\run_test.ps1 test_xafs -ResetData
```
#### Use the model configured in .env.cpu
.\run_test.ps1 test_xafs -XafsNotebook dp_003

#### Use a specific cached model
.\run_test.ps1 test_xafs -XafsNotebook dp_003 -Embedder 'BAAI/bge-base-en-v1.5'

#### Run every cached CPU embedder for dp_003, building missing indexes
.\run_test.ps1 test_xafs -XafsNotebook dp_003 -AllEmbedders

#### Run POOLED benchmark, embedder specific, dp non specific
.\run_test.ps1 test_xafs -XafsPooled

#### Run POOLED benchmark, all embedder, all dp
.\run_test.ps1 test_xafs -XafsPooled -AllEmbedders -Mode gpu

#### Fill missing dp__* 
.\run_test.ps1 test_xafs -AllEmbedders

#### Check what's embedded already
.\run_test.ps1 test_xafs -XafsStatus -Mode gpu

##### Extend dataset 
```
uv tool run --from huggingface_hub hf download supermemory/xAFS --repo-type dataset --include "dp_003/*" --local-dir ".\tests\datasets\xafs"
.\run_test.ps1 test_xafs -XafsNotebook dp_003
```
dp_013 (max val)

#### Set point limit example `-PointLimit 30`
.\run_test.ps1 test_xafs -Mode gpu -XafsPooled -AllEmbedders -Rerank -PointLimit 30


### Test results

#### sentence-transformers/all-MiniLM-L6-v2
```
Waiting up to 5 minutes for the cpu test backend...
test_xafs (__main__.XAFSTest.test_xafs) ... Reusing 215/215 indexed xAFS notes
xAFS pooled ready | Queries: 54 | Answer documents: 61 | SQLite notes: 215 | Total Qdrant chunks: 12608
ok

----------------------------------------------------------------------
Ran 1 test in 75.795s

OK
Embedding model: sentence-transformers/all-MiniLM-L6-v2 | Vector dimensions: 384
Embedding chunks: 128 tokens | Overlap: 32 tokens
Reranking cases: off | Configured reranker: cross-encoder/ms-marco-MiniLM-L2-v2
Query | Expected note IDs | Vector Recall@5 | BM25 Recall@5 | Hybrid Recall@5
dp_001/q01 | [1] | 1.000 | 1.000 | 1.000
dp_001/q02 | [2] | 1.000 | 1.000 | 1.000
dp_001/q03 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q04 | [2, 3] | 1.000 | 1.000 | 1.000
dp_001/q05 | [1, 3] | 1.000 | 1.000 | 1.000
dp_001/q06 | [2, 5] | 0.500 | 1.000 | 1.000
dp_001/q07 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q08 | [2] | 1.000 | 1.000 | 1.000
dp_001/q09 | [1] | 1.000 | 1.000 | 1.000
dp_002/q01 | [8] | 1.000 | 1.000 | 1.000
dp_002/q02 | [9] | 1.000 | 1.000 | 1.000
dp_002/q03 | [11, 12] | 0.500 | 1.000 | 0.500
dp_002/q04 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q05 | [6, 15] | 0.500 | 1.000 | 0.500
dp_002/q06 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q07 | [6, 9] | 0.000 | 0.500 | 0.000
dp_002/q08 | [8] | 1.000 | 1.000 | 1.000
dp_002/q09 | [9, 10] | 0.500 | 1.000 | 1.000
dp_003/q01 | [21] | 1.000 | 1.000 | 1.000
dp_003/q02 | [21] | 1.000 | 1.000 | 1.000
dp_003/q03 | [23, 25, 35] | 0.667 | 0.667 | 0.667
dp_003/q04 | [32, 33] | 0.500 | 1.000 | 1.000
dp_003/q05 | [21, 22] | 0.500 | 1.000 | 1.000
dp_003/q06 | [17, 19] | 0.000 | 0.500 | 0.000
dp_003/q07 | [24, 25] | 1.000 | 1.000 | 1.000
dp_003/q08 | [16] | 1.000 | 1.000 | 1.000
dp_003/q09 | [31] | 1.000 | 1.000 | 1.000
dp_004/q01 | [110] | 0.000 | 1.000 | 1.000
dp_004/q02 | [98] | 1.000 | 1.000 | 1.000
dp_004/q03 | [100, 101, 109] | 0.667 | 0.667 | 0.667
dp_004/q04 | [94, 97, 108] | 1.000 | 1.000 | 1.000
dp_004/q05 | [100, 101, 102] | 0.333 | 0.667 | 0.333
dp_004/q06 | [88, 93, 111] | 0.000 | 0.667 | 0.333
dp_004/q07 | [96, 105, 115] | 0.667 | 0.333 | 0.333
dp_004/q08 | [109, 113] | 0.500 | 1.000 | 1.000
dp_004/q09 | [94] | 1.000 | 1.000 | 1.000
dp_005/q01 | [85] | 1.000 | 1.000 | 1.000
dp_005/q02 | [45] | 1.000 | 1.000 | 1.000
dp_005/q03 | [50, 85] | 1.000 | 1.000 | 1.000
dp_005/q04 | [76, 84] | 0.500 | 0.500 | 0.500
dp_005/q05 | [82, 85] | 0.500 | 0.500 | 0.500
dp_005/q06 | [50, 77] | 1.000 | 1.000 | 1.000
dp_005/q07 | [63, 75] | 0.000 | 0.000 | 0.000
dp_005/q08 | [76] | 1.000 | 1.000 | 1.000
dp_005/q09 | [45, 77] | 0.000 | 0.500 | 0.000
dp_006/q01 | [197] | 0.000 | 1.000 | 1.000
dp_006/q02 | [128] | 0.000 | 1.000 | 0.000
dp_006/q03 | [203, 213] | 0.500 | 1.000 | 1.000
dp_006/q04 | [152, 185] | 0.000 | 1.000 | 1.000
dp_006/q05 | [131, 173] | 0.500 | 1.000 | 0.500
dp_006/q06 | [152, 184, 213] | 0.667 | 1.000 | 0.667
dp_006/q07 | [130, 168] | 0.500 | 0.500 | 0.500
dp_006/q08 | [213] | 1.000 | 1.000 | 1.000
dp_006/q09 | [123, 128] | 0.500 | 0.500 | 0.500

Method | Recall@5 (54 queries)
Vector | 0.657
BM25 | 0.861
Hybrid | 0.769

Single-note queries (20) | Hit@1 | Hit@3 | MRR
Vector | 9/20 | 12/20 | 0.580
BM25 | 15/20 | 18/20 | 0.831
Hybrid | 12/20 | 18/20 | 0.743
```


#### BAAI/bge-small-en
```
Waiting up to 5 minutes for the cpu test backend...
test_xafs (__main__.XAFSTest.test_xafs) ... Reusing 215/215 indexed xAFS notes
xAFS pooled ready | Queries: 54 | Answer documents: 61 | SQLite notes: 215 | Total Qdrant chunks: 12608
ok

----------------------------------------------------------------------
Ran 1 test in 81.272s

OK
Embedding model: BAAI/bge-small-en | Vector dimensions: 384
Embedding chunks: 128 tokens | Overlap: 32 tokens
Reranking cases: off | Configured reranker: cross-encoder/ms-marco-MiniLM-L2-v2
Query | Expected note IDs | Vector Recall@5 | BM25 Recall@5 | Hybrid Recall@5
dp_001/q01 | [1] | 1.000 | 1.000 | 1.000
dp_001/q02 | [2] | 1.000 | 1.000 | 1.000
dp_001/q03 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q04 | [2, 3] | 1.000 | 1.000 | 1.000
dp_001/q05 | [1, 3] | 1.000 | 1.000 | 1.000
dp_001/q06 | [2, 5] | 1.000 | 1.000 | 1.000
dp_001/q07 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q08 | [2] | 0.000 | 1.000 | 0.000
dp_001/q09 | [1] | 1.000 | 1.000 | 1.000
dp_002/q01 | [8] | 1.000 | 1.000 | 1.000
dp_002/q02 | [9] | 1.000 | 1.000 | 1.000
dp_002/q03 | [11, 12] | 0.000 | 1.000 | 0.500
dp_002/q04 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q05 | [6, 15] | 1.000 | 1.000 | 1.000
dp_002/q06 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q07 | [6, 9] | 0.000 | 0.500 | 0.000
dp_002/q08 | [8] | 1.000 | 1.000 | 1.000
dp_002/q09 | [9, 10] | 1.000 | 1.000 | 1.000
dp_003/q01 | [21] | 1.000 | 1.000 | 1.000
dp_003/q02 | [21] | 1.000 | 1.000 | 1.000
dp_003/q03 | [23, 25, 35] | 0.667 | 0.667 | 0.667
dp_003/q04 | [32, 33] | 0.000 | 1.000 | 1.000
dp_003/q05 | [21, 22] | 0.500 | 1.000 | 1.000
dp_003/q06 | [17, 19] | 0.500 | 0.500 | 0.500
dp_003/q07 | [24, 25] | 0.500 | 1.000 | 1.000
dp_003/q08 | [16] | 0.000 | 1.000 | 1.000
dp_003/q09 | [31] | 1.000 | 1.000 | 1.000
dp_004/q01 | [110] | 1.000 | 1.000 | 1.000
dp_004/q02 | [98] | 1.000 | 1.000 | 1.000
dp_004/q03 | [100, 101, 109] | 0.667 | 0.667 | 0.667
dp_004/q04 | [94, 97, 108] | 1.000 | 1.000 | 1.000
dp_004/q05 | [100, 101, 102] | 0.333 | 0.667 | 0.667
dp_004/q06 | [88, 93, 111] | 1.000 | 0.667 | 1.000
dp_004/q07 | [96, 105, 115] | 0.667 | 0.333 | 0.667
dp_004/q08 | [109, 113] | 0.500 | 1.000 | 0.500
dp_004/q09 | [94] | 1.000 | 1.000 | 1.000
dp_005/q01 | [85] | 1.000 | 1.000 | 1.000
dp_005/q02 | [45] | 1.000 | 1.000 | 1.000
dp_005/q03 | [50, 85] | 0.500 | 1.000 | 1.000
dp_005/q04 | [76, 84] | 0.500 | 0.500 | 0.500
dp_005/q05 | [82, 85] | 0.500 | 0.500 | 0.500
dp_005/q06 | [50, 77] | 0.500 | 1.000 | 1.000
dp_005/q07 | [63, 75] | 0.500 | 0.000 | 0.500
dp_005/q08 | [76] | 1.000 | 1.000 | 1.000
dp_005/q09 | [45, 77] | 0.000 | 0.500 | 0.500
dp_006/q01 | [197] | 1.000 | 1.000 | 1.000
dp_006/q02 | [128] | 1.000 | 1.000 | 1.000
dp_006/q03 | [203, 213] | 0.500 | 1.000 | 1.000
dp_006/q04 | [152, 185] | 0.500 | 1.000 | 1.000
dp_006/q05 | [131, 173] | 0.000 | 1.000 | 0.500
dp_006/q06 | [152, 184, 213] | 0.333 | 1.000 | 1.000
dp_006/q07 | [130, 168] | 0.500 | 0.500 | 0.500
dp_006/q08 | [213] | 0.000 | 1.000 | 1.000
dp_006/q09 | [123, 128] | 0.500 | 0.500 | 0.500

Method | Recall@5 (54 queries)
Vector | 0.670
BM25 | 0.861
Hybrid | 0.827

Single-note queries (20) | Hit@1 | Hit@3 | MRR
Vector | 12/20 | 17/20 | 0.731
BM25 | 15/20 | 18/20 | 0.831
Hybrid | 14/20 | 17/20 | 0.784
```



#### BAAI/bge-base-en-v1.5
```
test_xafs (__main__.XAFSTest.test_xafs) ... Reusing 215/215 indexed xAFS notes
xAFS pooled ready | Queries: 54 | Answer documents: 61 | SQLite notes: 215 | Total Qdrant chunks: 12608
ok

----------------------------------------------------------------------
Ran 1 test in 81.001s

OK
Embedding model: BAAI/bge-base-en-v1.5 | Vector dimensions: 768
Embedding chunks: 128 tokens | Overlap: 32 tokens
Reranking cases: off | Configured reranker: cross-encoder/ms-marco-MiniLM-L2-v2
Query | Expected note IDs | Vector Recall@5 | BM25 Recall@5 | Hybrid Recall@5
dp_001/q01 | [1] | 1.000 | 1.000 | 1.000
dp_001/q02 | [2] | 1.000 | 1.000 | 1.000
dp_001/q03 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q04 | [2, 3] | 1.000 | 1.000 | 1.000
dp_001/q05 | [1, 3] | 1.000 | 1.000 | 1.000
dp_001/q06 | [2, 5] | 1.000 | 1.000 | 1.000
dp_001/q07 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q08 | [2] | 0.000 | 1.000 | 1.000
dp_001/q09 | [1] | 1.000 | 1.000 | 1.000
dp_002/q01 | [8] | 1.000 | 1.000 | 1.000
dp_002/q02 | [9] | 1.000 | 1.000 | 1.000
dp_002/q03 | [11, 12] | 1.000 | 1.000 | 1.000
dp_002/q04 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q05 | [6, 15] | 0.500 | 1.000 | 0.500
dp_002/q06 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q07 | [6, 9] | 0.000 | 0.500 | 0.500
dp_002/q08 | [8] | 1.000 | 1.000 | 1.000
dp_002/q09 | [9, 10] | 1.000 | 1.000 | 1.000
dp_003/q01 | [21] | 1.000 | 1.000 | 1.000
dp_003/q02 | [21] | 1.000 | 1.000 | 1.000
dp_003/q03 | [23, 25, 35] | 0.667 | 0.667 | 0.667
dp_003/q04 | [32, 33] | 0.500 | 1.000 | 1.000
dp_003/q05 | [21, 22] | 0.500 | 1.000 | 1.000
dp_003/q06 | [17, 19] | 0.500 | 0.500 | 0.500
dp_003/q07 | [24, 25] | 1.000 | 1.000 | 1.000
dp_003/q08 | [16] | 0.000 | 1.000 | 1.000
dp_003/q09 | [31] | 1.000 | 1.000 | 1.000
dp_004/q01 | [110] | 1.000 | 1.000 | 1.000
dp_004/q02 | [98] | 1.000 | 1.000 | 1.000
dp_004/q03 | [100, 101, 109] | 0.667 | 0.667 | 0.667
dp_004/q04 | [94, 97, 108] | 0.667 | 1.000 | 0.667
dp_004/q05 | [100, 101, 102] | 0.333 | 0.667 | 0.333
dp_004/q06 | [88, 93, 111] | 1.000 | 0.667 | 1.000
dp_004/q07 | [96, 105, 115] | 0.667 | 0.333 | 0.667
dp_004/q08 | [109, 113] | 0.500 | 1.000 | 1.000
dp_004/q09 | [94] | 1.000 | 1.000 | 1.000
dp_005/q01 | [85] | 1.000 | 1.000 | 1.000
dp_005/q02 | [45] | 1.000 | 1.000 | 1.000
dp_005/q03 | [50, 85] | 1.000 | 1.000 | 1.000
dp_005/q04 | [76, 84] | 0.500 | 0.500 | 0.500
dp_005/q05 | [82, 85] | 0.500 | 0.500 | 0.500
dp_005/q06 | [50, 77] | 1.000 | 1.000 | 1.000
dp_005/q07 | [63, 75] | 0.500 | 0.000 | 0.000
dp_005/q08 | [76] | 1.000 | 1.000 | 1.000
dp_005/q09 | [45, 77] | 0.000 | 0.500 | 0.000
dp_006/q01 | [197] | 1.000 | 1.000 | 1.000
dp_006/q02 | [128] | 1.000 | 1.000 | 1.000
dp_006/q03 | [203, 213] | 0.500 | 1.000 | 1.000
dp_006/q04 | [152, 185] | 0.500 | 1.000 | 1.000
dp_006/q05 | [131, 173] | 0.500 | 1.000 | 1.000
dp_006/q06 | [152, 184, 213] | 1.000 | 1.000 | 1.000
dp_006/q07 | [130, 168] | 0.500 | 0.500 | 0.500
dp_006/q08 | [213] | 0.000 | 1.000 | 1.000
dp_006/q09 | [123, 128] | 0.000 | 0.500 | 0.500

Method | Recall@5 (54 queries)
Vector | 0.722
BM25 | 0.861
Hybrid | 0.843

Single-note queries (20) | Hit@1 | Hit@3 | MRR
Vector | 13/20 | 16/20 | 0.731
BM25 | 15/20 | 18/20 | 0.831
Hybrid | 13/20 | 16/20 | 0.764
```

#### BAAI/bge-large-en-v1.5
```
Waiting up to 5 minutes for the cpu test backend...
test_xafs (__main__.XAFSTest.test_xafs) ... Reusing 215/215 indexed xAFS notes
xAFS pooled ready | Queries: 54 | Answer documents: 61 | SQLite notes: 215 | Total Qdrant chunks: 12608
ok

----------------------------------------------------------------------
Ran 1 test in 86.322s

OK
Embedding model: BAAI/bge-large-en-v1.5 | Vector dimensions: 1024
Embedding chunks: 128 tokens | Overlap: 32 tokens
Reranking cases: off | Configured reranker: cross-encoder/ms-marco-MiniLM-L2-v2
Query | Expected note IDs | Vector Recall@5 | BM25 Recall@5 | Hybrid Recall@5
dp_001/q01 | [1] | 1.000 | 1.000 | 1.000
dp_001/q02 | [2] | 1.000 | 1.000 | 1.000
dp_001/q03 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q04 | [2, 3] | 1.000 | 1.000 | 1.000
dp_001/q05 | [1, 3] | 1.000 | 1.000 | 1.000
dp_001/q06 | [2, 5] | 1.000 | 1.000 | 1.000
dp_001/q07 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q08 | [2] | 0.000 | 1.000 | 1.000
dp_001/q09 | [1] | 1.000 | 1.000 | 1.000
dp_002/q01 | [8] | 1.000 | 1.000 | 1.000
dp_002/q02 | [9] | 1.000 | 1.000 | 1.000
dp_002/q03 | [11, 12] | 1.000 | 1.000 | 1.000
dp_002/q04 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q05 | [6, 15] | 0.500 | 1.000 | 0.500
dp_002/q06 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q07 | [6, 9] | 0.000 | 0.500 | 0.500
dp_002/q08 | [8] | 1.000 | 1.000 | 1.000
dp_002/q09 | [9, 10] | 1.000 | 1.000 | 1.000
dp_003/q01 | [21] | 1.000 | 1.000 | 1.000
dp_003/q02 | [21] | 1.000 | 1.000 | 1.000
dp_003/q03 | [23, 25, 35] | 0.667 | 0.667 | 0.667
dp_003/q04 | [32, 33] | 0.000 | 1.000 | 0.500
dp_003/q05 | [21, 22] | 0.500 | 1.000 | 1.000
dp_003/q06 | [17, 19] | 0.500 | 0.500 | 0.500
dp_003/q07 | [24, 25] | 1.000 | 1.000 | 1.000
dp_003/q08 | [16] | 0.000 | 1.000 | 1.000
dp_003/q09 | [31] | 1.000 | 1.000 | 1.000
dp_004/q01 | [110] | 1.000 | 1.000 | 1.000
dp_004/q02 | [98] | 1.000 | 1.000 | 1.000
dp_004/q03 | [100, 101, 109] | 0.333 | 0.667 | 0.333
dp_004/q04 | [94, 97, 108] | 1.000 | 1.000 | 1.000
dp_004/q05 | [100, 101, 102] | 0.333 | 0.667 | 0.333
dp_004/q06 | [88, 93, 111] | 1.000 | 0.667 | 1.000
dp_004/q07 | [96, 105, 115] | 0.667 | 0.333 | 0.333
dp_004/q08 | [109, 113] | 1.000 | 1.000 | 1.000
dp_004/q09 | [94] | 1.000 | 1.000 | 1.000
dp_005/q01 | [85] | 1.000 | 1.000 | 1.000
dp_005/q02 | [45] | 1.000 | 1.000 | 1.000
dp_005/q03 | [50, 85] | 1.000 | 1.000 | 1.000
dp_005/q04 | [76, 84] | 1.000 | 0.500 | 0.500
dp_005/q05 | [82, 85] | 0.500 | 0.500 | 0.500
dp_005/q06 | [50, 77] | 1.000 | 1.000 | 1.000
dp_005/q07 | [63, 75] | 0.000 | 0.000 | 0.000
dp_005/q08 | [76] | 1.000 | 1.000 | 1.000
dp_005/q09 | [45, 77] | 0.000 | 0.500 | 0.500
dp_006/q01 | [197] | 0.000 | 1.000 | 0.000
dp_006/q02 | [128] | 1.000 | 1.000 | 1.000
dp_006/q03 | [203, 213] | 0.500 | 1.000 | 1.000
dp_006/q04 | [152, 185] | 0.500 | 1.000 | 1.000
dp_006/q05 | [131, 173] | 0.500 | 1.000 | 0.500
dp_006/q06 | [152, 184, 213] | 0.667 | 1.000 | 1.000
dp_006/q07 | [130, 168] | 0.500 | 0.500 | 0.500
dp_006/q08 | [213] | 1.000 | 1.000 | 1.000
dp_006/q09 | [123, 128] | 1.000 | 0.500 | 0.500

Method | Recall@5 (54 queries)
Vector | 0.735
BM25 | 0.861
Hybrid | 0.809

Single-note queries (20) | Hit@1 | Hit@3 | MRR
Vector | 13/20 | 16/20 | 0.735
BM25 | 15/20 | 18/20 | 0.831
Hybrid | 15/20 | 17/20 | 0.831
```

#### intfloat/e5-large-v2
```
Waiting up to 5 minutes for the cpu test backend...
test_xafs (__main__.XAFSTest.test_xafs) ... Reusing 215/215 indexed xAFS notes
xAFS pooled ready | Queries: 54 | Answer documents: 61 | SQLite notes: 215 | Total Qdrant chunks: 12874
ok

----------------------------------------------------------------------
Ran 1 test in 90.079s

OK
Embedding model: intfloat/e5-large-v2 | Vector dimensions: 1024
Embedding chunks: 128 tokens | Overlap: 32 tokens
Reranking cases: off | Configured reranker: cross-encoder/ms-marco-MiniLM-L2-v2
Query | Expected note IDs | Vector Recall@5 | BM25 Recall@5 | Hybrid Recall@5
dp_001/q01 | [1] | 1.000 | 1.000 | 1.000
dp_001/q02 | [2] | 1.000 | 1.000 | 1.000
dp_001/q03 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q04 | [2, 3] | 1.000 | 1.000 | 1.000
dp_001/q05 | [1, 3] | 1.000 | 1.000 | 1.000
dp_001/q06 | [2, 5] | 1.000 | 1.000 | 1.000
dp_001/q07 | [2, 4] | 1.000 | 1.000 | 1.000
dp_001/q08 | [2] | 1.000 | 1.000 | 1.000
dp_001/q09 | [1] | 1.000 | 1.000 | 1.000
dp_002/q01 | [8] | 1.000 | 1.000 | 1.000
dp_002/q02 | [9] | 1.000 | 1.000 | 1.000
dp_002/q03 | [11, 12] | 0.500 | 1.000 | 0.500
dp_002/q04 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q05 | [6, 15] | 0.500 | 1.000 | 0.500
dp_002/q06 | [10, 11] | 0.500 | 0.500 | 0.500
dp_002/q07 | [6, 9] | 1.000 | 0.500 | 1.000
dp_002/q08 | [8] | 1.000 | 1.000 | 1.000
dp_002/q09 | [9, 10] | 1.000 | 1.000 | 1.000
dp_003/q01 | [21] | 1.000 | 1.000 | 1.000
dp_003/q02 | [21] | 1.000 | 1.000 | 1.000
dp_003/q03 | [23, 25, 35] | 0.667 | 0.667 | 0.667
dp_003/q04 | [32, 33] | 0.000 | 1.000 | 0.500
dp_003/q05 | [21, 22] | 0.500 | 1.000 | 0.500
dp_003/q06 | [17, 19] | 0.500 | 0.500 | 0.500
dp_003/q07 | [24, 25] | 1.000 | 1.000 | 1.000
dp_003/q08 | [16] | 0.000 | 1.000 | 1.000
dp_003/q09 | [31] | 1.000 | 1.000 | 1.000
dp_004/q01 | [110] | 1.000 | 1.000 | 1.000
dp_004/q02 | [98] | 1.000 | 1.000 | 1.000
dp_004/q03 | [100, 101, 109] | 0.667 | 0.667 | 0.667
dp_004/q04 | [94, 97, 108] | 1.000 | 1.000 | 1.000
dp_004/q05 | [100, 101, 102] | 0.000 | 0.667 | 0.333
dp_004/q06 | [88, 93, 111] | 0.333 | 0.667 | 0.333
dp_004/q07 | [96, 105, 115] | 0.333 | 0.333 | 0.667
dp_004/q08 | [109, 113] | 1.000 | 1.000 | 1.000
dp_004/q09 | [94] | 1.000 | 1.000 | 1.000
dp_005/q01 | [85] | 1.000 | 1.000 | 1.000
dp_005/q02 | [45] | 1.000 | 1.000 | 1.000
dp_005/q03 | [50, 85] | 1.000 | 1.000 | 1.000
dp_005/q04 | [76, 84] | 0.500 | 0.500 | 0.500
dp_005/q05 | [82, 85] | 0.500 | 0.500 | 0.500
dp_005/q06 | [50, 77] | 1.000 | 1.000 | 1.000
dp_005/q07 | [63, 75] | 0.000 | 0.000 | 0.000
dp_005/q08 | [76] | 1.000 | 1.000 | 1.000
dp_005/q09 | [45, 77] | 0.000 | 0.500 | 0.500
dp_006/q01 | [197] | 0.000 | 1.000 | 0.000
dp_006/q02 | [128] | 0.000 | 1.000 | 1.000
dp_006/q03 | [203, 213] | 0.500 | 1.000 | 1.000
dp_006/q04 | [152, 185] | 0.500 | 1.000 | 1.000
dp_006/q05 | [131, 173] | 0.500 | 1.000 | 1.000
dp_006/q06 | [152, 184, 213] | 1.000 | 1.000 | 1.000
dp_006/q07 | [130, 168] | 0.500 | 0.500 | 0.500
dp_006/q08 | [213] | 1.000 | 1.000 | 1.000
dp_006/q09 | [123, 128] | 0.500 | 0.500 | 0.500

Method | Recall@5 (54 queries)
Vector | 0.713
BM25 | 0.861
Hybrid | 0.809

Single-note queries (20) | Hit@1 | Hit@3 | MRR
Vector | 11/20 | 17/20 | 0.716
BM25 | 15/20 | 18/20 | 0.831
Hybrid | 14/20 | 17/20 | 0.800
```











## GPU machine specs
```
# CPU
Get-CimInstance Win32_Processor |
    Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed

# Motherboard
Get-CimInstance Win32_BaseBoard |
    Select-Object Manufacturer, Product

# RAM
Get-CimInstance Win32_PhysicalMemory |
    Select-Object Manufacturer, PartNumber, Speed, ConfiguredClockSpeed,
        @{Name="CapacityGB"; Expression={$_.Capacity / 1GB}}

# GPU and VRAM (NVIDIA)
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv

# Operating system
Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, Version, OSArchitecture


# Docker available ram
[math]::Round((docker info --format '{{.MemTotal}}') / 1GB, 2)
```
Component	Specification
CPU	AMD Ryzen 5 3600
CPU cores / threads	6 / 12
CPU base frequency	3.6 GHz
CPU boost frequency	Up to 4.2 GHz (AMD)
GPU	NVIDIA GeForce RTX 3090
VRAM	24 GiB
RAM	64 GiB (2 × 32 GiB)
RAM speed	3200 MT/s
Motherboard	ASRock B450M-HDV R4.0
NVIDIA driver	610.88


## BEIR setup
### Download FiQA using BEIR (NOT USED)
```
docker compose -f docker-compose.test.yml run --rm --no-deps backend python3 -c "from beir import util; util.download_and_unzip('https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/fiqa.zip', '/app/tests/datasets/beir')"
```
### FiQA example mapping

query-id	corpus-id	score
1	14255	1

{"_id": "0", "text": "What is considered a business expense on a business trip?", "metadata": {}}

{"_id": "18850", "title": "", "text": "The IRS Guidance pertaining to the subject.  In general the best I can say is your business expense may be deductible.  But it depends on the circumstances and what it is you want to deduct. Travel Taxpayers who travel away from home on business may deduct related   expenses, including the cost of reaching their destination, the cost   of lodging and meals and other ordinary and necessary expenses.   Taxpayers are considered \u201ctraveling away from home\u201d if their duties   require them to be away from home substantially longer than an   ordinary day\u2019s work and they need to sleep or rest to meet the demands   of their work. The actual cost of meals and incidental expenses may be   deducted or the taxpayer may use a standard meal allowance and reduced   record keeping requirements. Regardless of the method used, meal   deductions are generally limited to 50 percent as stated earlier.    Only actual costs for lodging may be claimed as an expense and   receipts must be kept for documentation. Expenses must be reasonable   and appropriate; deductions for extravagant expenses are not   allowable. More information is available in Publication 463, Travel,   Entertainment, Gift, and Car Expenses. Entertainment Expenses for entertaining clients, customers or employees may be   deducted if they are both ordinary and necessary and meet one of the   following tests: Directly-related test: The main purpose of the entertainment activity is the conduct of business, business was actually conducted   during the activity and the taxpayer had more than a general   expectation of getting income or some other specific business benefit   at some future time.   Associated test: The entertainment was associated with the active conduct of the taxpayer\u2019s trade or business and occurred directly   before or after a substantial business discussion. Publication 463 provides more extensive explanation of these tests as   well as other limitations and requirements for deducting entertainment   expenses. Gifts Taxpayers may deduct some or all of the cost of gifts given in the   course of their trade or business. In general, the deduction is   limited to $25 for gifts given directly or indirectly to any one   person during the tax year. More discussion of the rules and   limitations can be found in Publication 463. If your LLC reimburses you for expenses outside of this guidance it should be treated as Income for tax purposes. Edit for Meal Expenses: Amount of standard meal allowance.   The standard meal allowance is   the federal M&IE rate. For travel in 2010, the rate for most small   localities in the United States is $46 a day. Source IRS P463 Alternately you could reimburse at a per diem rate", "metadata": {}}



### Download NanoQuoraRetrieval using BEIR (NOT USED)
```
docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='sentence-transformers/NanoBEIR-en', repo_type='dataset', allow_patterns=['*/NanoQuoraRetrieval-*.parquet'], local_dir='/app/tests/datasets/beir/nanoquoraretrieval')"
```
OK this one sucks - its a question - same question rephrased mapping 
```
Query (145582)
What is a Scrum Master?

Expected document (145583)
What are the roles and responsibilities of a Scrum Master?
```

### Download NanoHotpotQA using BEIR (NOT USED)
- 5,090 documents
- 50 queries
- 100 relevance mappings
- Wikipedia passages, with questions requiring information from multiple documents.
```
docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='sentence-transformers/NanoBEIR-en', repo_type='dataset', allow_patterns=['*/NanoHotpotQA-*.parquet'], local_dir='/app/tests/datasets/beir/nanohotpotqa')"
```
Bad - expects a multi-hop search system >
```
1. Search for the original query.
2. Retrieve document 1.
3. Extract Kealakekua Bay from it.
4. Perform another search using that information.
5. Retrieve document 2.
```
Venote is one shot retrieval.

### Download NanoMSMARCO using BEIR
- 5,043 documents
- 50 queries
- 50 relevance mappings
- Real-world Bing search queries mapped to relevant web passages, with one passage marked as relevant for each query.
```
docker compose -f docker-compose.test.yml run --rm --no-deps backend python3 -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/NanoBEIR-en', repo_type='dataset', allow_patterns=['corpus/NanoMSMARCO-*.parquet','queries/NanoMSMARCO-*.parquet','qrels/NanoMSMARCO-*.parquet'], local_dir='/app/tests/datasets/beir/nanomsmarco')"
```
Example mapping:
```
Query (924398)
what were the terms of the treaty of nanjing

Expected document (7813557)
Treaty of Nanjing 1842. Treaty of Nanjing was the result of China's humiliating defeat at the hands of the British in the Opium War. Britain took the island of Hong Kong, a very important trading port.
```

### Download NanoNQ using BEIR
- 5,035 documents
- 50 queries
- 57 relevance mappings
- Natural language questions from real Google search queries mapped to relevant Wikipedia passages containing answers.
```
docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='sentence-transformers/NanoBEIR-en', repo_type='dataset', allow_patterns=['*/NanoNQ-*.parquet'], local_dir='/app/tests/datasets/beir/nanonq')"
```
Example mapping:
```
Query (test1009)
who plays heather in beauty and the beast

Expected document (doc35719)
Nicole Gale Anderson[1] (born August 29, 1990) is a Filipino-American actress. She is best known for her role as Heather Chandler on The CW series Beauty & the Beast. She is also known for her roles as Macy Misa in the Disney Channel Original Series Jonas, and as Kelly Parker and Miranda Collins respectively on the ABC Family series Make It or Break It and Ravenswood.
```


### Download NanoFiQA2018 using BEIR
- 4,598 documents (4,571 non-empty)
- 50 queries
- 123 relevance mappings
- Financial questions mapped to relevant answers from the Stack Exchange platform, covering topics such as taxation, investments, banking and personal finance.
```
docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='sentence-transformers/NanoBEIR-en', repo_type='dataset', allow_patterns=['*/NanoFiQA2018-*.parquet'], local_dir='/app/tests/datasets/beir/nanofiqa2018')"
```
Example mapping
```
Query (6787)
Would it make sense to sell a stock, then repurchase it for tax purposes?

Expected document (587120)
What you're talking about is called "tax gain harvesting," and it is considered good tax management. From The Oblivious Investor, investors in the 10% or 15% bracket pay 0% tax on long-term capital gains. For an interesting take on never paying income taxes again, check out Go Curry Cracker. You can claim up to $70,000 or so in capital gains before paying any taxes if you are the 10% or 15% tax bracket.
```


# Note 
Okay
Today plan:
- Programming side: 
    - reranking after fuse (after all) (No.)
    - tests on cpu , possibly extra embedders

- Writing side:
    - tests, missing explanations
    - AI declaration
