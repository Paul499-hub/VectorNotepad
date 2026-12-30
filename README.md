# VeNote
A local Markdown note-management application with support for multiple keyword and semantic search strategies : 
- vector search
- keyword substring search
- BM25 search
- (BM25 + vector search) joined using reciprocal rank fusion (RRF)
+ optional reranking for vector search accuracy boost.

Implementation allows changing searching parameters such as:
- embedding models (.env)
- reranking models (.env)
- chunk limit (http://127.0.0.1:48721/docs/embed/update_vec_chunk_limit/{chunk_limit})
- chunk overlap (http://127.0.0.1:48721/docs/embed/update_vec_chunk_overlap/{chunk_overlap})

Application can run offline after initial image/model downloads (also use reranked search once - since it's lazy loaded) using (.env)
```.env
HF_HUB_OFFLINE=1
```
0 means application will expect internet connectivity - NOT OFFLINE
1 means it will re-use offline cached models/images - OFFLINE

# ui
<img width="1914" height="978" alt="image" src="https://github.com/user-attachments/assets/4f8cce0d-4cf2-4977-bb58-8ca5417c9141" />


## First-time setup
1. Download or clone the project into a permanent folder.
2. Start Docker Desktop and wait until it is ready.
3. Choose a setup (cpu or gpu) and copy its environment template to the filename shown below. Keep both files in the project folder.
4. For first-time setup, set `HF_HUB_OFFLINE=0` in the environment file and double-click the matching start file. The first launch builds the Docker image and downloads the embedding model.
Also after startup, use one reranking query to lazy load/download reranker model.
5. Once your models are cached, set `HF_HUB_OFFLINE=1` for offline use. The GPU launcher defaults to this mode and uses the existing Docker images.

| Setup | Copy this template | To this filename | Start | Stop | Browser address |
| --- | --- | --- | --- | --- | --- |
| CPU | `.env.cpu.example` | `.env.cpu` | `start_venote_cpu.bat` | `stop_venote_cpu.bat` | <http://127.0.0.1:48725/ui/home> |
| NVIDIA CUDA | `.env.example` | `.env` | `start_venote.bat` | `stop_venote.bat` | <http://127.0.0.1:48721/ui/home> |

Use the matching stop file to shut down VeNote. Closing the browser leaves the containers running.

## System requirements

### Windows setup
- Windows 11, 64-bit, on an Intel or AMD processor.
- Docker Desktop installed and running.
- Docker Desktop configured to use **Linux containers and the WSL2 backend**.
- Hardware virtualization enabled.
- Internet access for the initial image build and model download.

The **CPU setup** uses CPU-only PyTorch and defaults to `sentence-transformers/all-MiniLM-L6-v2`. It runs on Intel or AMD CPUs without a dedicated GPU. The **NVIDIA CUDA setup** requires a compatible NVIDIA GPU and driver.

### GPU compatibility
The current Docker configuration uses **PyTorch 2.5.1 with CUDA 12.1**.
| GPU | Current configuration |
| --- | --- |
| NVIDIA RTX 20-, 30-, 40-series | Expected compatibility targets; individual models have not all been tested |
| NVIDIA RTX 50-series / Blackwell | Requires a newer PyTorch/CUDA configuration |
| Older NVIDIA GPUs | Not validated |
| AMD, Intel, Apple GPUs | Not supported by this NVIDIA CUDA configuration |

The application loads the configured embedding model at startup. The CUDA reranker loads on demand when a request asks for reranking and finds candidates. Browser searches currently use vector scores alone.

**Suggested hardware for the NVIDIA setup** is 12 GB GPU VRAM and 32 GB system RAM.
These are recommendations, not measured minimum requirements. Memory usage
depends on model selection, input lengths, and generation settings.

## Changing embedder models (.env)
1. DELETE /qdrant/collections/notes removes the old collection
2. POST /qdrant/create_collection_default creates the empty collection
3. POST /storage/recreate_from_sqlite_file re-embeds existing SQLite notes into it




