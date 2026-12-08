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