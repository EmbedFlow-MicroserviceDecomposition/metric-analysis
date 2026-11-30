# Comparative Decomposition Quality (CDQ)

Evaluation framework for benchmarking software architecture quality and decomposition metrics on real-world and reference microservice systems.

Part of the Final Year Project (FYP): **"Automatic Microservice Decomposition using Improved Code Embedding"**.

---

## 📌 Motivation & Objectives

While monolithic decomposition research has proposed numerous decomposition tools (e.g., Mono2Micro, FoMo, CARGO, CHGNN), systematic evaluation on the **target microservices themselves** provides critical ground truth baselines.

This repository:
1. **Curates and links benchmark microservice codebases** via Git submodules (`codebases/microservices/`).
2. **Standardizes architecture partitions** across Java, C# .NET, Go, Python, and Node.js microservices into universal `output.json` schemas.
3. **Evaluates quantitative decomposition metrics**, starting with **Non-Extreme Distribution (NED)** implemented directly in `src/fyp_cdq/metrics/ned.py`, with an extensible architecture designed for multi-codebase comparative metrics.
4. **Maintains minimal code duplication and standalone operation**: No TSV tables or custom submodule scripts are executed at runtime. All codebase exploration is performed directly on the repository structures.

---

## 📐 Non-Extreme Distribution (NED)

**NED** is the share of services whose class count is extreme (lower is better, $0$ = none):

$$NED = 1 - \frac{|\{k : lo \le |C_k| \le hi\}|}{K}$$

The default bounds are $lo = 4$ and $hi = 42$ classes, the 25th and 75th percentiles of service sizes across the multi-service corpus systems.

## 📡 ICP- (Inter-partition Communication, unweighted)

**ICP-** is the fraction of call edges that cross service boundaries, in $[0, 1]$ (lower is better):

$$ICP^{-} = \frac{\sum_i \sum_{j \neq i} e_{i,j}}{\sum_i \sum_j e_{i,j}}$$

$e_{i,j}$ is the number of distinct static (caller class, callee class) edges from service $i$ to service $j$. Unlike ICP, call frequency is not used. With no edges at all, ICP- is 0 by convention.

---

## 🚀 Quickstart

This project is managed with [`uv`](https://github.com/astral-sh/uv).

### 1. Installation

```bash
# Clone this repository (with submodules if public)
git clone --recurse-submodules <repo_url>
cd fyp-cdq

# Install dependencies into virtual environment
uv sync
```

### 2. Running Metric Evaluations

The evaluation CLI runs in the form:
`uv run python scripts/run_eval.py <system_id> <metric> [options]`

#### Example 1: Evaluate MS010 with custom bounds

```bash
uv run python scripts/run_eval.py MS010 ned --lo 3 --hi 30
```

#### Example 2: Evaluate MS001 (Spring PetClinic) with default bounds

```bash
uv run python scripts/run_eval.py MS001 ned
```

#### Example 3: Evaluate MS016 (Pitstop Garage Management)

```bash
uv run python scripts/run_eval.py MS016 ned
```

### 3. Error Handling

- **Unsupported metric**:
  ```bash
  uv run python scripts/run_eval.py MS010 unknown_metric
  # Error: Unsupported metric 'unknown_metric'. Supported metrics: NED
  ```
- **Missing or unsupported monolith requirement**:
  If a metric requires both monolith and microservice codebases and the monolith is missing, an error is reported immediately:
  `Error: Metric '<name>' requires both monolith and microservice codebases, but monolith codebase was not found for '<system>'.`

---

## 📦 Managing Git Submodules

Submodules are added directly using standard Git commands. For fast setup and minimal storage consumption, shallow clones (`--depth 1`) are used:

```bash
# Add a microservice codebase submodule
git submodule add --depth 1 https://github.com/spring-petclinic/spring-petclinic-microservices.git codebases/microservices/MS001_spring-petclinic-microservices

# Add a monolithic counterpart submodule (for later dual-codebase metrics)
git submodule add --depth 1 https://github.com/spring-projects/spring-petclinic.git codebases/monoliths/P01_spring-petclinic
```

Systems split across several repositories (`MS002`, `MS003`, `MS113`) use one folder per system, with one submodule per repository inside it. The manifest `path` points to that folder.

---

## 📊 Benchmark Results

NED, CHD, CHM, IFN, SM and ICP- for the whole corpus are in [`benchmarks/metric_results/REPORT.md`](benchmarks/metric_results/REPORT.md). Regenerate them with:

```bash
uv run python scripts/run_corpus_eval.py
```

---

## 🏗️ Repository Architecture

```
fyp-cdq/
├── pyproject.toml              # UV project configuration and dependencies
├── uv.lock                     # Locked dependencies
├── README.md                   # Project documentation and benchmark report
├── .gitignore                  # Git ignore rules (includes references/)
├── .gitmodules                 # Submodule definitions (public https:// URLs)
├── references/                 # Ignored reference scripts (ned_sota.py, build_tsvs.py)
├── recon_tables/               # Reference reconciliation tables
├── codebases/                  # Submodules
│   ├── microservices/          # Cloned microservices codebases
│   └── monoliths/              # Cloned monolithic codebases (for dual-codebase metrics)
├── scripts/
│   └── run_eval.py             # CLI runner for metric evaluation
├── src/fyp_cdq/                # Core modular Python package
│   ├── config.py               # Central paths and constants
│   ├── models.py               # MicroserviceSystem, Partition, MetricResult
│   ├── extractors/
│   │   ├── base.py             # BaseExtractor interface
│   │   ├── java_extractor.py   # Java AST parser (javalang + regex fallback)
│   │   ├── generic_extractor.py# Polyglot parser (C#, Python, Go, Node.js)
│   │   └── service_detector.py # Auto-detects microservices via POM/Gradle/Docker
│   ├── metrics/
│   │   ├── base.py             # BaseMetric interface (needs_monolith flag)
│   │   ├── ned.py              # Self-contained NED metric evaluator
│   │   ├── icp_minus.py        # ICP- metric
│   │   └── registry.py         # Pluggable metric registry
│   └── pipeline.py             # Single-system single-metric evaluator
├── outputs/                    # Output partitions and score JSONs
└── tests/                      # Automated test suite (pytest)
    ├── test_ned.py
    ├── test_extractors.py
    ├── test_models.py
    └── test_pipeline.py
```

---

## 🧪 Testing

Run the test suite using `pytest`:

```bash
uv run pytest
```
