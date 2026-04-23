# GeneBench Replication

A replication of the **GeneBench** bioinformatics AI agent benchmark described in:

> *GeneBench: A Benchmark Suite for Evaluating AI Agents on Genomics and Bioinformatics Tasks*  
> https://doi.org/10.64898/2026.04.22.720113

## Overview

This repository implements the full **103-problem GeneBench suite** and an evaluation harness that runs any LLM through the benchmark via four API providers:

| Provider | CLI flag | Auth env var |
|---|---|---|
| [OpenRouter](https://openrouter.ai) | `--provider openrouter` | `OPENROUTER_API_KEY` |
| [GitHub Models](https://github.com/marketplace/models) | `--provider github` | `GITHUB_TOKEN` |
| [OpenAI](https://platform.openai.com) | `--provider openai` | `OPENAI_API_KEY` |
| [Anthropic](https://console.anthropic.com) | `--provider anthropic` | `ANTHROPIC_API_KEY` |

## Problem Categories

| Category | IDs | Count | Description |
|---|---|---|---|
| `sequence_analysis` | 1–20 | 20 | Reverse complement, ORF finding, BLAST, PCR, GC content, etc. |
| `gene_expression` | 21–35 | 15 | RNA-seq, DESeq2/edgeR, GSEA, normalization, scRNA-seq |
| `variant_analysis` | 36–50 | 15 | VCF format, GWAS, Hardy-Weinberg, variant scoring (CADD, PolyPhen) |
| `protein_analysis` | 51–65 | 15 | UniProt, signal peptides, structural biology, AlphaFold |
| `database_queries` | 66–80 | 15 | NCBI, Ensembl, KEGG, ClinVar, STRING, GTEx |
| `tool_usage` | 81–93 | 13 | BLAST CLI, BWA, samtools, GATK, FastQC, Trimmomatic |
| `literature` | 94–103 | 10 | CRISPR, sequencing methods, epigenomics, Hi-C |

## Quickstart

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your API key

```bash
# Pick ONE of the following:
export OPENROUTER_API_KEY="sk-or-..."
export GITHUB_TOKEN="ghp_..."
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. Run the benchmark

```bash
# Run all 103 problems via OpenRouter
python run_benchmark.py --provider openrouter --model anthropic/claude-3-5-sonnet

# Run via GitHub Models
python run_benchmark.py --provider github --model gpt-4o

# Run via OpenAI
python run_benchmark.py --provider openai --model gpt-4o

# Run via Anthropic
python run_benchmark.py --provider anthropic --model claude-3-5-sonnet-20241022

# Run a specific subset of problems
python run_benchmark.py --provider openrouter --model openai/gpt-4o --problems 1-20

# Run only a specific category
python run_benchmark.py --provider openai --model gpt-4o --category sequence_analysis

# Run only hard problems
python run_benchmark.py --provider openai --model gpt-4o --difficulty hard

# Dry-run: see which problems would be selected (no API calls)
python run_benchmark.py --provider openai --model gpt-4o --dry-run

# List all 103 problems
python run_benchmark.py --list-problems
```

### 4. Using a config file

Copy `config.example.yaml` to `config.yaml`, fill in your details, then:

```bash
python run_benchmark.py --config config.yaml
```

### 5. View results

Results are saved to `results/results_<timestamp>.json`. Each run file contains:
- A summary with overall score and per-category breakdown
- Per-problem details: question, expected answer, agent answer, score

## Repository Structure

```
genebench/
├── __init__.py
├── problems/
│   ├── registry.py          # Central registry of all 103 problems
│   ├── sequence_analysis.py # Problems 1-20
│   ├── gene_expression.py   # Problems 21-35
│   ├── variant_analysis.py  # Problems 36-50
│   ├── protein_analysis.py  # Problems 51-65
│   ├── database_queries.py  # Problems 66-80
│   ├── tool_usage.py        # Problems 81-93
│   └── literature.py        # Problems 94-103
├── harness/
│   ├── base_agent.py        # Abstract base agent
│   ├── openrouter_agent.py  # OpenRouter API wrapper
│   ├── github_models_agent.py # GitHub Models API wrapper
│   ├── openai_agent.py      # OpenAI API wrapper
│   └── anthropic_agent.py   # Anthropic API wrapper
├── evaluators/
│   └── scorer.py            # Scoring logic (exact, contains, numeric, regex)
└── utils/
    └── tools.py             # Sequence utility functions
run_benchmark.py             # CLI entry point
config.example.yaml          # Configuration template
requirements.txt
results/                     # Output directory (auto-created)
```

## Scoring

Problems are scored 0 or 1 using one of four strategies set per-problem:

| Strategy | Description |
|---|---|
| `exact_match` | Agent answer must exactly match (case-insensitive) |
| `contains` | Agent answer must contain **all** expected strings |
| `contains_any` | Agent answer must contain **at least one** expected string |
| `numeric` | Extracted number must be within tolerance of expected value |
| `regex` | Agent answer must match a regular expression |
| `manual` | Requires human evaluation (scores as 0 automatically) |

## License

See [LICENSE](LICENSE).
