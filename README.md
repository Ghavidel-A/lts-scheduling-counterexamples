# Supplementary Materials and Reproducibility Package

**Linear task scheduling can miss deadlines on multiprocessors without prior processor idling (Scientific Reports)**

## Abolfazl Ghavidel, and Peyman Neamatollahi

## Start here

The included tables, plots and traces can be read directly. Extract the entire archive before running a command. All paths below are relative to the extracted folder containing this file.

- Run `python reproduce.py verify` for integrity checks only. Python 3.10 or later suffices. On Windows, `py -3` can replace `python`.
- Run `python reproduce.py tables --out new_tables` to recreate the analyses, example traces and figures from the supplied runs. This needs NumPy, pandas and Matplotlib. The environment used here is listed in requirements.txt.
- Run `python reproduce.py audit --out new_audit` for the two independent exact-arithmetic checks and the examples. This uses the Python standard library.
- Run `python reproduce.py replay --out new_replay` to compile the independent simulator, rerun eight policies on the supplied inputs, check each result file and rebuild the analyses.
- Run `python reproduce.py full --out new_full --workers 3` to regenerate the inputs, compare them with the stored streams, replay both archived programs, run the independent implementation, check the selected cases with exact fractions and rebuild all tables and figures. This option takes substantially longer.

The two compilation modes require g++ with C++17 support. The original C++ source uses the GNU header bits/stdc++.h. The tested environment used GCC 14.2.0 and CPython 3.12.16 on Linux. For a different operating system or compiler the supplied input streams remove any dependence on the behavior of floating-point sampling. Use a fresh output directory for each run. Without --out the script creates a temporary directory, prints its name and leaves the results there. No mode installs packages or downloads files. Do not use Python's -O option because it disables checks.

## Three data sources

1. **Main survey**. The original generator, seeds 101/102/103, quotas and recorded accepted counts reconstruct 300,000, 181,586 and 79,089 entries for m = 2, 4 and 8. The archive contained aggregate records. Individual records here are regenerated. The wall-clock stop was replaced by the corresponding accepted count. Every aggregate field, including sums to six decimals, matched the archived CSVs. A multiset can recur. The alternative calculation in results/survey/deduplicated.csv keeps its first occurrence within m.
2. **Smaller comparison**. Python seeds 102/103/104 and accepted counts 1,954/1,147/746 for m = 2/3/4. The six rule counts for each m match the archived log. The two additional scores were evaluated on the same regenerated entries. A duplicate in the two-processor sample was retained.
3. **Fixed-quota experiment**. Seeds 2026122602, 2026122604 and 2026122608. Each of the 15 cells contains 5,000 distinct multisets, with the original order used in dispatch. This sample uses separate random draws without execution-time adjustment. Uniqueness is enforced within each processor count of this experiment only. There is no wall-clock cutoff. The deliberate examples do not enter any sampling count.

The original C++ and Python sources in source_records are preserved for verification. That folder's historical labels and equation numbers belong to the earlier analysis. Its C++ counter includes some releases as preemptions. Use the independent runs in results for the current figures. The comparison in results/survey/bridge.csv keeps the original four-policy success condition. The revised mapping also changes how processors are assigned, and the PD2 rule uses index ties when both successor bits are zero.

## Finding each result

| Item | Files |
|---|---|
| Fig. 1a | Conceptual illustration of the slot constraints, drawn by src/plots.py. The two sides are separate examples. |
| Fig. 1b,c, Figs. 2–3, Table S1 | results/examples/{cases,summary,trace_index,all_ties}.csv and src/examples.py |
| Fig. 4, Table S2 | results/original_wilson.csv and results/survey/rates.csv |
| Table 1, diagnostic counts | results/survey/{paired,diagnostics,failure_breakdown,either_failed}.csv |
| Table 3 (Algorithm 1) | src/simulate.cpp, src/validate.py and the traces in results/examples/ |
| Shared input multisets | Run `python src/overlap.py` from the extracted folder for the cross-sample counts. No inputs are removed. |
| Table 2, Table S3 | rates.csv in results and results/survey, plus results/survey/small_counts.csv |
| Fig. 5 and Fig. S1 | results/survey/overhead.csv, cohorts 3 and 4 |
| Table S4, Fig. S2 | results/paired.csv and results/overhead.csv |
| Four-processor input 22740 | data/inputs4.txt, results/sampled_case.csv and results/sampled_trace.csv |
| Files to reproduce plots | src/plots.py and figures in vector PDF and 500 dpi PNG |
| Implementation checks | results/validation.txt, results/survey/validation.txt and reproduced_m*.csv in results/survey |

## Record layout

Each input line is space-delimited. It begins with id, m, bin, n and continues with n ordered pairs C T. Use the experiment, m and id together as the key. Task numbers start at 1. The files data/survey/inputsM.txt and data/survey/smallM.txt are for the main and small studies. The files data/inputsM.txt are for the fixed quotas. Sampling reports list exclusions in the order they were applied. A hit on an already closed band is counted before any duplicate test.

Bins 0 through 4 correspond to A through E. The boundaries of normalized utilization are 0.90, 0.97, 0.995 and 1, with each lower boundary included. Band E is exactly full. Band A in the fixed-quota experiment starts at 0.85. Only examples have bin −1.

Raw CSV files have names runsM.csv or smallM.csv. Their first fields give the line identifier, processor count, load bin, task count, hyperperiod H, number of jobs and total work. The prefixes lts, cap, lag, weighted, offset, gedf, edzl and pd2 identify the eight policies. The scores for lag, weighted, offset and lts are ℓ, (1−u)ℓ, u+ℓ and u+(1−u)ℓ. The raw variables for every policy are as follows.

| Suffix | Meaning |
|---|---|
| fail | 0 for success, 1 for earlier negative laxity, 2 for an observed missed deadline. Both positive codes count once. |
| stop | First detection boundary, or H on success. A miss can occur at H. |
| idle | Unused processor slots from zero up to the stopping boundary. |
| zmax | Peak number of zero-laxity jobs at the start of a simulated slot. |
| changed | Slots when removing demotion at the current state changes the selected set. Always zero outside cap. |
| pre, mig | Preemptions of an unfinished job and processor changes within a job. Failures contain partial counts. |

Averages in overhead.csv use only common successes and weight each input equally after dividing by its job count. Cohort 3 includes LTS, LTS+cap and PD2. Cohort 4 also requires EDZL. In paired.csv the signed difference is the first failure percentage minus the second. Its units are percentage points. Empty endpoints indicate no discordant pairs. In composition.csv, pct_with_unit means the percentage of task sets containing a task with C = T. The small comparison's check_smallM.csv files use 0/1 indicators for the original six rules. The unit test cases use the one-based order of Table S1.

The C++ replay is bounded to the study design, with periods at most 60, hyperperiod at most 720, and no more than 64 processors or tasks. The family proof in the paper has no such computational limit. src/examples.py checks a finite grid and enumerates all tied choices for six named examples. It can also be run alone with an alternative output folder via --out.
