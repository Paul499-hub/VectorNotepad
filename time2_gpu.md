
## The point
Point of the testing is to figure out what combination of parameters/models achieves
best search results within tested scope.
Test variables:
embedder model
reranker model
point_limit 
chunk limit / chunk overlap

embedder latency
reranker latency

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
### Result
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
```


## GPU test run - `EMBEDDING MODEL QUALITY ai-gen`
How good is each individual embedding model
```.\run_test.ps1 test_vector_search_quality -ResetData -Mode gpu -AllEmbedders```
### Data graphic
(a path might change slightly in future) run in browser
```
file:///C:/Users/Paul1/Desktop/Main/CODING/VN/tests/log/vector_search_quality_20261217T083629824738Z/report.html
```


## Note
Ok does this hold true (best models) if we use xafs dataset ? 
    BAAI/bge-large-en-v1.5 
    Alibaba-NLP/gte-Qwen2-1.5B-instruct


## GPU test run - `BM25 ai-gen`
How well does BM25 do in ai dataset (shows vocab mismatch problem)
```
test_bm25_search_quality (__main__.BM25SearchQualityTest)

Search method: SQLite FTS5 BM25
original | Hit@1: 0.917 | Hit@3: 1.000 | MRR: 0.944
hard | Hit@1: 0.500 | Hit@3: 0.750 | MRR: 0.640
messy_notes | Hit@1: 0.875 | Hit@3: 1.000 | MRR: 0.938
vocabulary_mismatch | Hit@1: 0.000 | Hit@3: 0.000 | MRR: 0.113
bad_queries | Hit@1: 0.769 | Hit@3: 0.769 | MRR: 0.769
personal_notes | Hit@1: 0.593 | Hit@3: 0.907 | MRR: 0.753
Saved results to /app/tests/log/bm25_search_quality_20261217T110950419800Z
```
The vocabulary mismatch issue is visable in this dataset 
MRR: 0.113 at vocabulary_mismatch set.







## GPU test run - `RERANKER MODEL LATENCY COMPARISON`
```
docker compose -f docker-compose.test.yml run --rm --no-deps -T backend python3 -m tests.test_reranker_latency -v
```
### Result
```
Reranker: cross-encoder/ms-marco-MiniLM-L2-v2
   1 candidates | 5.12 ms
   5 candidates | 9.66 ms
  10 candidates | 7.78 ms
  20 candidates | 13.41 ms
  50 candidates | 22.57 ms
 100 candidates | 39.65 ms
 150 candidates | 56.29 ms
 200 candidates | 79.08 ms
 500 candidates | 196.44 ms

Reranker: cross-encoder/ms-marco-MiniLM-L6-v2
   1 candidates | 8.22 ms
   5 candidates | 8.47 ms
  10 candidates | 10.76 ms
  20 candidates | 16.26 ms
  50 candidates | 26.96 ms
 100 candidates | 55.63 ms
 150 candidates | 79.06 ms
 200 candidates | 126.65 ms
 500 candidates | 274.69 ms

Reranker: BAAI/bge-reranker-v2-m3
   1 candidates | 20.23 ms
   5 candidates | 33.65 ms
  10 candidates | 44.40 ms
  20 candidates | 51.13 ms
  50 candidates | 104.71 ms
 100 candidates | 213.30 ms
 150 candidates | 298.57 ms
 200 candidates | 406.00 ms
 500 candidates | 982.83 ms
Open tests/log/reranker_latency_20261217T110558717545Z/latency.svg
```





## GPU test run - `EMBEDDING MODEL QUALITY xafs`  1
This shows vector | BM25 | Hybrid | Hybrid + Reranked 
scores with reranker at .env
```.\run_test.ps1 test_xafs -Mode gpu -XafsPooled -AllEmbedders -Rerank -PointLimit 150```
Results in log folder, look for names like - `xafs_gpu_{reranker}_{timestamp}.html`
Example: `xafs_gpu_BAAIbge_reranker_v2_m3_20261217T0916302278298Z.html`

Best reranker is so far : Reranker BAAI/bge-reranker-v2-m3
Best combination: BAAI/bge-small-en  | Hybrid + Rerank | 0.912 MRR (bge large and base same mrr)
Best recall@5: BM25
Point limit was stable for these tests - 150
Now we need to try and see if lower point limit produces different results
```file:///C:/Users/Paul1/Desktop/Main/CODING/VN/tests/log/xafs_gpu_PointLimit30_BAAIbge_reranker_v2_m3_20261217T1124087273965Z.html
```
Interesting result, point limit went down from 150 to 30, and yet result 
shows even higher MRR high/score with bge large model at 0.915MRR 

Metric	Limit 150	Limit 30
Recall@5	83.3%	78.5%
Hit@1	    82.4%	88.2%
Hit@3	    100%	94.1%
MRR	        0.912	0.915


## Note
Okay so xafs is a quality dataset, but beir provides 
lots of quality datasets i can swap between easily. 
I will make a test module which allows to swap between datasets and will use
datasets that do not build 50K notes/chunks because of lack of time.

## GPU test run - `EMBEDDING MODEL QUALITY NanoMSMARCO`
```
.\run_test.ps1 test_beir -Mode gpu -Dataset NanoMSMARCO -AllEmbedders -Rerank -PointLimit 150
```
## Result
```
file:///C:/Users/Paul1/Desktop/Main/CODING/VN/tests/log/beir_nanomsmarco_gpu_20261217T1311068839774Z.html
```

## GPU test run - `EMBEDDING MODEL QUALITY NanoNQ`
```
.\run_test.ps1 test_beir -Mode gpu -Dataset NanoNQ -AllEmbedders -Rerank -PointLimit 150
```

## GPU test run - `EMBEDDING MODEL QUALITY NanoFiQA2018`
```
.\run_test.ps1 test_beir -Mode gpu -Dataset NanoFiQA2018 -AllEmbedders -Rerank -PointLimit 150
```


## TEMP
🔴 Six tests calling disabled endpoints
test_msmarco_sweep.py	Sends obsolete reranker_window_size and reranker_overlap parameters.
run_msmarco_matrix.py	Experiments with those same obsolete parameters.

