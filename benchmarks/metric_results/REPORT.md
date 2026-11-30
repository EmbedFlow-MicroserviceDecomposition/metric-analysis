# Metrics from the `claude-code` corpus extractions

NED, CHD, CHM, IFN, SM and ICP- for all **101 systems** that have services in the manifest. These are **provisional**: read [Limitations](#limitations) before comparing systems.

## How to reproduce

```bash
git submodule update --init --recursive
uv run python scripts/run_corpus_eval.py
```

On Windows, set `git config core.longpaths true` first. The DeathStarBench submodules (MS042–MS046) contain files under `daprApps_v1/test/socialnet/tmp/` whose names Windows cannot create, so check them out without that folder. MS083 needs its nested submodules.

- Input: the `v4.2` extraction where it exists (52 systems), otherwise `v4.0` (`benchmarks/corpus_runs/claude_code/`).
- Output: `claude_code/summary.csv`, `claude_code/ned_bounds.json` and, per system, `output.json` (service-to-class partition) and the `*_score.json` files.
- Service source code is read from the pinned submodules. NED uses only the code; CHD, CHM and IFN use the extraction; SM and ICP- use both (references inside a service from code, calls between services from the extraction).
- Two consecutive runs produced identical results.

**Removed:** MS076 (`bmo`, Perl) is no longer part of the corpus. Perl classes are not detected, so it had no results.

## Summary

Direction: CHD, CHM and SM higher is better; NED, IFN and ICP- lower is better.

**86 systems with two or more services** (use these for decomposition comparisons):

| Metric | Mean | Median | Min | Max |
| :--- | ---: | ---: | ---: | ---: |
| NED (bounds 5–47) | 0.511 | 0.500 | 0.000 | 1.000 |
| CHD | 0.522 | 0.526 | 0.035 | 1.000 |
| CHM | 0.531 | 0.581 | 0.031 | 1.000 |
| IFN | 3.410 | 1.292 | 0.000 | 65.167 |
| SM | 0.058 | 0.058 | -0.167 | 0.226 |
| ICP- | 0.114 | 0.026 | 0.000 | 1.000 |

The other 15 systems have one service, so IFN and ICP- are 0 by construction.

## Added systems

MS002, MS003 and MS113–MS122 were added after the previous version of this report. For the 90 earlier systems, CHD, CHM, IFN, SM and ICP- are unchanged; only NED moved, because its bounds changed.

| Metric (mean) | 74 earlier multi-service systems | 12 added systems |
| :--- | ---: | ---: |
| NED (bounds 5–47) | 0.551 | 0.268 |
| CHD | 0.572 | 0.219 |
| CHM | 0.572 | 0.277 |
| IFN | 3.443 | 3.208 |
| SM | 0.056 | 0.075 |
| ICP- | 0.124 | 0.053 |

Only 5 of the 98 added services have fewer than two interfaces, because most of these systems were selected for having more. CHD and CHM are therefore much lower for them (see limitation 1), and the two groups are not a like-for-like sample.

Points to review in the new extractions:

- **MS115 (yudao-cloud)** holds 3,735 interfaces and 800 calls. It includes `ai-server`, whose module is commented out upstream, and fans message-bus calls out to every protocol subscriber, each active only if that protocol is enabled.
- **MS120** records the `ui` service's wildcard proxy handlers as interfaces, and health endpoints that a sibling service calls.
- **MS002** records `daytrader-web-service` with no interfaces (server-rendered pages only), and includes echo test endpoints in the other four services.
- **MS119** includes one scheduled job as an interface.

## NED bounds

A service is non-extreme if `lo <= classes <= hi`. NED is the share of services outside that range.

The bounds are the **25th and 75th percentiles of classes per service**, pooled over the 665 services of the multi-service systems (median 14): **lo = 5, hi = 47**. 52% of services fall inside, 153 are smaller and 164 are larger. `scripts/run_corpus_eval.py` recomputes the bounds and writes them to `claude_code/ned_bounds.json`.

Adding systems moved the bounds from 4–42 to 5–47, which changed NED for 20 earlier systems. The choice of bounds is a judgement call, and it changes the result (86 multi-service systems):

| Bounds | Source | Services inside | Mean NED | Median NED |
| :--- | :--- | ---: | ---: | ---: |
| 5–20 | earlier default | 37% | 0.666 | 0.750 |
| 4–42 | previous version of this report | 53% | 0.513 | 0.500 |
| **5–47** | **25th–75th percentile (used)** | **52%** | **0.511** | **0.500** |
| 5–41 | 25th–75th percentile without MS115 | 49% | 0.542 | 0.500 |
| 4–67 | 20th–80th percentile | 60% | 0.440 | 0.333 |
| 2–236 | 10th–90th percentile | 82% | 0.223 | 0.022 |

Class counts are per service: services that declare classes with the same name each count them.

Because the bounds come from this corpus, NED measures how unusual a system's service sizes are relative to it, not against an external standard.

## ICP-

`ICP- = edges crossing services / all edges`, over distinct (caller class, callee class) pairs. It is ICP without call frequencies. References inside a service come from source code and calls between services from the extraction.

A system with no edges at all has nothing crossing a boundary, so its ICP- is 0 by convention (the ratio itself is 0/0). This applies only to MS017, where each service is a single file; `total_edges` is 0 in `summary.csv`.

The two sides come from different methods, so where few references are found inside services, ICP- is high for that reason alone. Multi-service systems above 0.5: MS042, MS044, MS045, MS056, MS075, MS081, MS105 and MS108. Each has at most 13 references inside its services.

## Systems with no calls between services

18 multi-service systems have none: MS009, MS011, MS017, MS018, MS024, MS028, MS059, MS068, MS069, MS073, MS078, MS079, MS080, MS084, MS089, MS096, MS097, MS110.

**SM is not 1 for these systems.** SM is cohesion inside services minus coupling between them. With no calls between services the coupling term is 0, and SM equals the mean over services of `internal edges / classes²`, which is small (0.000 to 0.111 here). IFN is 0 and ICP- is 0, their best values; MS017 has no edges at all, so its ICP- of 0 is the [no-edge convention](#icp-), not a measured ratio.

A keyword search for HTTP, RPC and messaging clients in each service, plus a look at the likely cases, found no missed call. It was not a full code review.

| Reason | Systems |
| :--- | :--- |
| The coupling found is browser code calling an API, which the extraction prompt excludes | MS009, MS017, MS024, MS068, MS073, MS078, MS089, MS096, MS097, MS110 |
| No client call between the listed services found (separate programs, in-process modules, examples or external sites) | MS011, MS018, MS028, MS059, MS069, MS079, MS080, MS084 |

MS078's API also relies on its identity server for authentication, which the prompt excludes.

## References inside services

The previous version found none for 9 systems. Most of this was a bug: the code assumed a file is named after the class it declares, which fails for TypeScript, Ruby, Go and Python. `src/fyp_cdq/extractors/intra_refs.py` now attributes references by declaring class or by import, including TypeScript imports written with a `.js` or `.mjs` extension. In Go and Python files that declare types or classes, top-level functions belong to the one named like the file, otherwise the first declared.

| System | Language | Before | After |
| :--- | :--- | ---: | ---: |
| MS043 | Go | 0 | 11 |
| MS045 | Go | 0 | 6 |
| MS060 | Python | 0 | 1 |
| MS074 | Ruby | 0 | 1,936 |
| MS088 | Ruby | 0 | 752 |
| MS098 | TypeScript | 0 | 462 |
| MS104 | Ruby | 0 | 47 |
| MS017 | Node.js | 0 | 0 (one file per service) |
| MS108 | PHP | 0 | 0 (no references between a service's classes found) |

Counts changed in 50 systems, so SM differs from the previous version. Some counts fell because earlier matches on file names were spurious; MS056 now has none. These are heuristics whose accuracy has not been measured. Rust, C++ and Elixir still use file-name matching.

## Limitations

### 1. CHD and CHM are inflated by a default score

CHD and CHM compare unique operation signatures: interfaces of a service with the same class, method, parameter types and return type count once, even if their endpoints differ.

A service with fewer than two interfaces scores **1.0**. This applies to 251 of 680 scored services, in 64 systems. Averaging only services with two or more interfaces (95 systems have at least one):

| Metric | As computed | Without default services | Systems that move by more than 0.1 |
| :--- | ---: | ---: | ---: |
| CHD | 0.439 | 0.238 | 54 |
| CHM | 0.478 | 0.274 | 53 |

For example, MS069 has no interfaces at all and scores CHD 1.0 and CHM 1.0. The committed scores keep the current definition; whether to change it is an open decision.

### 2. IFN and ICP- of 0 can mean no calls were recorded

See [Systems with no calls between services](#systems-with-no-calls-between-services).

### 3. SM and ICP- depend on static analysis

See [References inside services](#references-inside-services) and [ICP-](#icp-).

### 4. Extraction runs are not consistent

Different runs read the prompt differently (see PR #7). On MS055, the one disputed system whose v4.0 and v4.2 files have the same service keys:

| MS055 | v4.0 | v4.2 |
| :--- | ---: | ---: |
| CHD | 0.208 | 0.105 |
| CHM | 0.083 | 0.184 |

MS029, MS067, MS075 and MS077 also differ between runs and should be treated the same way.

### 5. Some services are not scored

Services with no detected classes are left out of the partition: `media-frontend` (MS042) and `nginx-web-server` (MS044). In MS044, 9 recorded calls involve the missing service. Class detection has not been audited for the other systems, and NED depends on it directly.

## Check against ground truth

The same code was run on the 15 ground-truth files marked `verified`. These are calibration systems the prompt was tuned on, so agreement on the rest of the corpus is likely to be lower. SM and ICP- share their static edges between both sides, so only their calls between services are really compared.

| Metric | Mean absolute difference | Largest difference | Systems within 0.01 |
| :--- | ---: | :--- | ---: |
| CHD | 0.007 | 0.051 (MS047) | 13 / 15 |
| CHM | 0.011 | 0.088 (MS070) | 11 / 15 |
| IFN | 0.008 | 0.118 (MS070) | 14 / 15 |
| SM | <0.001 | <0.001 | 15 / 15 |
| ICP- | <0.001 | 0.002 (MS098) | 14 / 14 |

The five files marked `pending_manual_review` (MS007, MS011, MS015, MS030, MS043) were excluded. They record no inter-service calls and some differ widely from the extractions, so they need review.

## All results

For six-metric correlations, use the 84 rows marked `yes` in [ms_results_review.csv](ms_results_review.csv). The 18 rows marked `no` are the 15 systems with one scored partition, MS076 with no computed metrics, MS011 with independent benchmark workloads and default CHD/CHM, and MS017 with no detected class edges (ICP- is 0 by convention). Exclusion reasons are recorded in `review_notes`.

`Thin` is the number of services with fewer than two interfaces (see limitation 1).

| System | Name | Services | Thin | Interfaces | Calls | NED | CHD | CHM | IFN | SM | ICP- |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MS001 | spring-petclinic-microservices | 5 | 3 | 14 | 6 | 0.000 | 0.678 | 0.643 | 1.200 | 0.096 | 0.072 |
| MS002 | sample.daytrader.microservices | 5 | 1 | 49 | 48 | 0.000 | 0.336 | 0.308 | 9.000 | 0.123 | 0.024 |
| MS003 | acmeair-java | 4 | 0 | 33 | 3 | 0.000 | 0.035 | 0.460 | 0.750 | 0.064 | 0.049 |
| MS004 | ftgo-application | 9 | 1 | 56 | 28 | 0.111 | 0.356 | 0.265 | 2.778 | 0.075 | 0.042 |
| MS007 | coolstore-microservice | 8 | 4 | 20 | 11 | 0.125 | 0.695 | 0.693 | 1.250 | 0.129 | 0.099 |
| MS008 | cargotracker | 1 | 0 | 8 | 0 | 1.000 | 0.266 | 0.554 | 0.000 | 0.028 | 0.000 |
| MS009 | unishop-monolith-to-microservices | 4 | 2 | 10 | 0 | 0.500 | 0.777 | 0.708 | 0.000 | 0.079 | 0.000 |
| MS010 | amazon-ecs-java-microservices | 5 | 3 | 7 | 1 | 0.000 | 0.718 | 0.600 | 0.200 | 0.083 | 0.012 |
| MS011 | monolith-vs-microservices | 2 | 2 | 2 | 0 | 1.000 | 1.000 | 1.000 | 0.000 | 0.111 | 0.000 |
| MS015 | eShop | 11 | 5 | 52 | 50 | 0.273 | 0.637 | 0.582 | 3.182 | 0.079 | 0.042 |
| MS016 | pitstop | 9 | 6 | 18 | 33 | 0.222 | 0.751 | 0.715 | 1.889 | 0.152 | 0.075 |
| MS017 | monolith-to-microservices | 3 | 1 | 4 | 0 | 1.000 | 0.833 | 0.333 | 0.000 | 0.000 | 0.000 |
| MS018 | benchmarking-monolith-to-microservices | 2 | 1 | 3 | 0 | 1.000 | 0.650 | 0.833 | 0.000 | 0.062 | 0.000 |
| MS019 | train-ticket | 45 | 7 | 234 | 158 | 0.111 | 0.447 | 0.684 | 2.222 | 0.100 | 0.203 |
| MS020 | piggymetrics | 4 | 0 | 11 | 3 | 0.000 | 0.349 | 0.250 | 0.750 | 0.096 | 0.025 |
| MS021 | TeaStore | 6 | 1 | 58 | 62 | 0.000 | 0.269 | 0.482 | 4.500 | 0.076 | 0.195 |
| MS022 | mall-swarm | 6 | 2 | 246 | 7 | 0.333 | 0.413 | 0.452 | 0.833 | 0.053 | 0.020 |
| MS023 | microservices-platform | 6 | 2 | 83 | 10 | 0.500 | 0.439 | 0.497 | 1.000 | 0.020 | 0.037 |
| MS024 | jeecg-boot | 2 | 1 | 647 | 0 | 1.000 | 0.532 | 0.587 | 0.000 | 0.004 | 0.000 |
| MS025 | xxl-job | 3 | 0 | 57 | 8 | 0.333 | 0.289 | 0.415 | 2.667 | 0.044 | 0.019 |
| MS026 | spinnaker | 13 | 3 | 762 | 709 | 1.000 | 0.301 | 0.411 | 25.154 | 0.009 | 0.014 |
| MS027 | pravega | 2 | 0 | 91 | 21 | 1.000 | 0.093 | 0.265 | 9.500 | 0.008 | 0.001 |
| MS028 | besu | 39 | 36 | 178 | 0 | 0.385 | 0.949 | 0.931 | 0.000 | 0.089 | 0.000 |
| MS029 | kapua | 6 | 1 | 560 | 19 | 0.500 | 0.457 | 0.543 | 1.833 | 0.038 | 0.002 |
| MS030 | sample-spring-microservices | 2 | 0 | 11 | 1 | 0.000 | 0.302 | 0.217 | 0.500 | 0.090 | 0.091 |
| MS031 | sample-spring-microservices-new | 3 | 0 | 16 | 4 | 0.000 | 0.383 | 0.411 | 1.333 | 0.203 | 0.103 |
| MS032 | event-sourcing-microservices-example | 3 | 0 | 11 | 5 | 0.000 | 0.296 | 0.472 | 1.000 | 0.098 | 0.061 |
| MS033 | java-microservice | 5 | 1 | 23 | 7 | 0.000 | 0.380 | 0.370 | 1.200 | 0.082 | 0.030 |
| MS034 | microservices-sample | 3 | 1 | 4 | 2 | 0.333 | 0.333 | 0.333 | 0.667 | 0.077 | 0.048 |
| MS035 | micro-company | 10 | 5 | 30 | 15 | 0.500 | 0.695 | 0.681 | 1.000 | 0.107 | 0.216 |
| MS036 | java-microservices-examples | 13 | 2 | 131 | 2 | 0.385 | 0.283 | 0.356 | 0.154 | 0.062 | 0.004 |
| MS037 | abixen-platform | 5 | 2 | 133 | 18 | 0.600 | 0.491 | 0.466 | 1.400 | 0.048 | 0.015 |
| MS039 | microservices-demo | 11 | 6 | 27 | 21 | 0.727 | 0.644 | 0.611 | 1.364 | 0.149 | 0.224 |
| MS040 | opentelemetry-demo | 18 | 11 | 46 | 49 | 0.444 | 0.701 | 0.691 | 1.556 | 0.111 | 0.102 |
| MS042 | DeathStarBench-socialNetwork | 13 | 6 | 45 | 36 | 0.923 | 0.728 | 0.689 | 1.846 | 0.172 | 0.732 |
| MS043 | DeathStarBench-hotelReservation | 10 | 7 | 20 | 18 | 0.900 | 0.838 | 0.983 | 1.200 | 0.062 | 0.450 |
| MS044 | DeathStarBench-mediaMicroservices | 13 | 4 | 35 | 25 | 1.000 | 0.688 | 0.649 | 1.077 | 0.226 | 0.536 |
| MS045 | DeathStarBench-swarm-ecommerce | 21 | 12 | 55 | 38 | 0.952 | 0.800 | 0.709 | 1.714 | -0.020 | 0.769 |
| MS047 | robot-shop | 8 | 3 | 28 | 7 | 0.750 | 0.467 | 0.644 | 0.750 | 0.009 | 0.167 |
| MS048 | jaeger | 6 | 4 | 44 | 6 | 0.667 | 0.742 | 0.677 | 1.000 | 0.017 | 0.001 |
| MS049 | thanos | 3 | 2 | 64 | 1 | 0.667 | 0.721 | 0.701 | 0.333 | 0.020 | 0.001 |
| MS050 | argo-cd | 8 | 5 | 138 | 37 | 0.500 | 0.702 | 0.660 | 2.875 | 0.100 | 0.020 |
| MS051 | kubevirt | 7 | 0 | 185 | 74 | 0.714 | 0.261 | 0.346 | 10.429 | 0.064 | 0.007 |
| MS052 | consul | 22 | 20 | 289 | 179 | 0.545 | 0.921 | 0.913 | 5.864 | 0.056 | 0.003 |
| MS053 | faas | 1 | 0 | 25 | 0 | 1.000 | 0.119 | 0.520 | 0.000 | 0.026 | 0.000 |
| MS055 | saleor | 1 | 0 | 1356 | 0 | 1.000 | 0.105 | 0.184 | 0.000 | 0.001 | 0.000 |
| MS056 | example-voting-app | 3 | 3 | 3 | 1 | 1.000 | 1.000 | 1.000 | 0.333 | -0.167 | 1.000 |
| MS057 | rasa_nlu | 1 | 0 | 37 | 0 | 1.000 | 0.055 | 0.292 | 0.000 | 0.010 | 0.000 |
| MS059 | examples | 7 | 6 | 4 | 0 | 0.571 | 0.919 | 0.921 | 0.000 | 0.050 | 0.000 |
| MS060 | agile-lorawan-support | 1 | 1 | 1 | 0 | 1.000 | 1.000 | 1.000 | 0.000 | 0.250 | 0.000 |
| MS061 | marathon | 1 | 0 | 55 | 0 | 1.000 | 0.053 | 0.187 | 0.000 | 0.004 | 0.000 |
| MS062 | front-end | 1 | 0 | 26 | 0 | 0.000 | 0.145 | 0.431 | 0.000 | 0.185 | 0.000 |
| MS063 | kudu | 2 | 0 | 100 | 23 | 1.000 | 0.250 | 0.031 | 6.000 | 0.005 | 0.061 |
| MS064 | hmda-platform | 17 | 7 | 196 | 8 | 0.529 | 0.770 | 0.680 | 0.294 | 0.105 | 0.001 |
| MS066 | milvus | 8 | 0 | 484 | 317 | 1.000 | 0.248 | 0.070 | 26.250 | 0.011 | 0.028 |
| MS067 | mailcow-dockerized | 1 | 0 | 72 | 0 | 1.000 | 0.112 | 0.241 | 0.000 | 0.007 | 0.000 |
| MS068 | crates.io | 2 | 1 | 71 | 0 | 1.000 | 0.558 | 0.551 | 0.000 | 0.001 | 0.000 |
| MS069 | openstates-scrapers | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 | 0.000 | 0.002 | 0.000 |
| MS070 | boulder | 17 | 9 | 137 | 87 | 0.235 | 0.640 | 0.566 | 4.294 | 0.163 | 0.082 |
| MS071 | cortex | 13 | 2 | 96 | 27 | 0.538 | 0.372 | 0.344 | 2.000 | 0.092 | 0.013 |
| MS072 | growi | 4 | 1 | 343 | 20 | 0.250 | 0.281 | 0.519 | 3.750 | 0.067 | 0.002 |
| MS073 | tasking-manager | 2 | 1 | 198 | 0 | 1.000 | 0.526 | 0.782 | 0.000 | 0.007 | 0.000 |
| MS074 | hyrax | 1 | 0 | 147 | 0 | 1.000 | 0.060 | 0.338 | 0.000 | 0.003 | 0.000 |
| MS075 | blockscout | 3 | 0 | 475 | 31 | 1.000 | 0.526 | 0.600 | 3.000 | -0.000 | 0.871 |
| MS077 | Mayan-EDMS | 1 | 0 | 1105 | 0 | 1.000 | 0.239 | 0.390 | 0.000 | 0.001 | 0.000 |
| MS078 | clean-architecture-manga | 3 | 2 | 8 | 0 | 0.333 | 0.758 | 0.714 | 0.000 | 0.036 | 0.000 |
| MS079 | eShopModernizing | 7 | 4 | 30 | 0 | 0.143 | 0.667 | 0.645 | 0.000 | 0.032 | 0.000 |
| MS080 | superdesk | 2 | 2 | 0 | 0 | 0.500 | 1.000 | 1.000 | 0.000 | 0.031 | 0.000 |
| MS081 | coolstore-microservices | 4 | 1 | 20 | 9 | 0.500 | 0.464 | 0.440 | 2.250 | -0.047 | 0.714 |
| MS082 | taskcluster | 12 | 1 | 168 | 63 | 0.333 | 0.307 | 0.661 | 2.250 | 0.141 | 0.142 |
| MS083 | reportportal | 6 | 2 | 367 | 24 | 0.833 | 0.442 | 0.516 | 3.167 | 0.019 | 0.001 |
| MS084 | micro-frontends | 4 | 2 | 7 | 0 | 0.500 | 0.547 | 0.675 | 0.000 | 0.040 | 0.000 |
| MS086 | cds | 6 | 3 | 839 | 407 | 0.833 | 0.638 | 0.623 | 65.167 | 0.026 | 0.001 |
| MS088 | Markus | 1 | 0 | 412 | 0 | 1.000 | 0.025 | 0.462 | 0.000 | 0.010 | 0.000 |
| MS089 | Farmbot-Web-App | 2 | 1 | 172 | 0 | 1.000 | 0.529 | 0.602 | 0.000 | 0.007 | 0.000 |
| MS091 | codalab-competitions | 1 | 0 | 192 | 0 | 1.000 | 0.123 | 0.360 | 0.000 | 0.007 | 0.000 |
| MS095 | waypoint | 4 | 2 | 146 | 223 | 1.000 | 0.579 | 0.608 | 24.750 | 0.004 | 0.026 |
| MS096 | Veniqa | 4 | 2 | 77 | 0 | 1.000 | 0.529 | 0.599 | 0.000 | 0.024 | 0.000 |
| MS097 | FightPandemics | 3 | 2 | 67 | 0 | 0.667 | 0.693 | 0.743 | 0.000 | 0.044 | 0.000 |
| MS098 | ultimate-backend | 9 | 0 | 128 | 56 | 0.333 | 0.375 | 0.067 | 5.667 | 0.039 | 0.061 |
| MS100 | rucio | 1 | 0 | 222 | 0 | 1.000 | 0.234 | 0.231 | 0.000 | 0.005 | 0.000 |
| MS101 | spryker-demoshop | 2 | 0 | 66 | 1 | 1.000 | 0.282 | 0.260 | 0.500 | 0.004 | 0.002 |
| MS102 | Practical.CleanArchitecture | 8 | 0 | 64 | 9 | 0.625 | 0.281 | 0.217 | 0.750 | 0.060 | 0.009 |
| MS103 | run-aspnetcore-microservices | 5 | 1 | 21 | 15 | 0.200 | 0.576 | 0.278 | 1.600 | 0.066 | 0.047 |
| MS104 | web | 1 | 0 | 32 | 0 | 1.000 | 0.100 | 0.523 | 0.000 | 0.017 | 0.000 |
| MS105 | go-micro-services | 5 | 5 | 5 | 6 | 1.000 | 1.000 | 1.000 | 0.800 | -0.047 | 0.571 |
| MS106 | email-microapi | 13 | 4 | 30 | 4 | 0.000 | 0.479 | 0.446 | 0.077 | 0.074 | 0.061 |
| MS107 | lagoon | 9 | 5 | 359 | 103 | 0.333 | 0.666 | 0.708 | 5.333 | 0.065 | 0.038 |
| MS108 | php-ddd-example | 3 | 1 | 6 | 1 | 0.000 | 0.822 | 0.389 | 0.333 | -0.002 | 1.000 |
| MS110 | flagr | 2 | 1 | 40 | 0 | 0.500 | 0.573 | 0.579 | 0.000 | 0.020 | 0.000 |
| MS112 | rasa-sdk | 1 | 0 | 6 | 0 | 0.000 | 0.141 | 0.033 | 0.000 | 0.043 | 0.000 |
| MS113 | stocktrader | 11 | 4 | 42 | 34 | 0.273 | 0.518 | 0.595 | 2.636 | 0.155 | 0.096 |
| MS114 | yas | 14 | 0 | 184 | 34 | 0.143 | 0.243 | 0.106 | 2.214 | 0.045 | 0.018 |
| MS115 | yudao-cloud | 23 | 0 | 3735 | 800 | 1.000 | 0.221 | 0.150 | 6.435 | 0.012 | 0.026 |
| MS116 | youlai-mall | 6 | 0 | 132 | 13 | 0.667 | 0.091 | 0.152 | 1.833 | 0.046 | 0.012 |
| MS117 | quarkus-super-heroes | 6 | 0 | 44 | 10 | 0.000 | 0.191 | 0.209 | 1.667 | 0.136 | 0.059 |
| MS118 | LakesideMutual | 5 | 0 | 45 | 15 | 0.600 | 0.222 | 0.081 | 2.400 | 0.073 | 0.027 |
| MS119 | novel-cloud | 7 | 0 | 47 | 10 | 0.000 | 0.241 | 0.134 | 1.429 | 0.076 | 0.039 |
| MS120 | retail-store-sample-app | 5 | 0 | 34 | 23 | 0.200 | 0.139 | 0.251 | 3.800 | 0.046 | 0.023 |
| MS121 | mogu_blog_v2 | 6 | 0 | 234 | 75 | 0.167 | 0.182 | 0.641 | 2.667 | 0.040 | 0.197 |
| MS122 | scblogs | 6 | 0 | 75 | 30 | 0.167 | 0.205 | 0.238 | 3.667 | 0.088 | 0.062 |
