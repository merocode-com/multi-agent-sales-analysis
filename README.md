# Sales Analysis

A **multi-agent** project for sales analysis.

> ⚠️ **Work in progress** — this project is under active development and not yet complete.

## Overview

The goal is a web page where you ask a question about coffee sales in plain
English and get a checked answer as text and tables. Three agents will work on
each question, using either OpenAI or Claude:

1. **Planner** works out what you are asking and writes a plan.
2. **Analyst** queries the sales data and drafts the answer.
3. **Verifier** checks the answer before you see it.

The app will run on your own PC, with your own API keys.

## Status

🚧 The data notebooks and the database access are ready. The agents and the web
page are not built yet.

- [x] Explore the data
- [x] Clean the data and save it to a local database
- [x] Read-only database access for the agents
- [ ] Small wrapper for OpenAI and Claude
- [ ] Planner, analyst and verifier agents
- [ ] Web page

## Getting started

You need Git and [uv](https://docs.astral.sh/uv/getting-started/installation/), which
installs the right Python and packages for you. These commands are for PowerShell
on Windows. If you do not have uv yet, install it and open a new PowerShell window:

```powershell
winget install --id=astral-sh.uv -e
```

Then get the project and start Jupyter:

```powershell
git clone https://github.com/merocode-com/multi-agent-sales-analysis.git
cd multi-agent-sales-analysis
uv run --locked --group notebooks jupyter lab
```

`pyproject.toml` lists the packages the project uses directly and the range of
versions it accepts. `uv.lock` holds the exact version and checksums of every
package, so each install gets the same versions. After changing `pyproject.toml`,
run `uv lock` and commit both files. To move to newer versions within the ranges,
run `uv lock --upgrade`, then run the tests and both notebooks.

In Jupyter, open the `notebooks` folder and run these in order:

1. `01_explore.ipynb` shows what is in the original files. It changes nothing.
2. `02_clean.ipynb` cleans the data and creates `data/sales.db`. This file is
   not stored in Git, so run the notebook once to create it.

The notebooks do not need an API key.

## Tests

```powershell
uv run --locked python -m unittest
```

The tests check that normal questions about the data work and that unsafe
queries are refused. They use small throwaway databases and need no API key.

GitHub also runs the tests and both notebooks after every push to `main` and
for every pull request. Each week, Dependabot suggests package updates as pull
requests, so the tests check an update before anyone accepts it.

## API keys

The app will read your keys from a file named `.env`, which Git ignores. When
the app is ready, copy `.env.example` to `.env` and put your keys in the copy.
Never put a real key in `.env.example`, a notebook or any other shared file.

The app will send your question and the results needed to answer it to the
provider you choose. The results can include anonymous card IDs.

## Dataset

This project uses the **Coffee Sales** dataset from Kaggle. Each row is one
vending machine sale: date and time, payment type, product and amount.

- **Source:** https://www.kaggle.com/datasets/ihelon/coffee-sales
- **Author:** ihelon
- **License:** [CC0 1.0 (Public Domain Dedication)](https://creativecommons.org/publicdomain/zero/1.0/) — free to use without restriction or attribution
- **Location in repo:** `data/coffee-sales/`

The two files come from two different machines, so the project
[keeps them separate](docs/adr/0006-keep-machines-separate.md).

| | Machine 1 | Machine 2 |
|---|---|---|
| File | `index_1.csv` | `index_2.csv` |
| Sales | 3,636 | 262 |
| Dates | 1 March 2024 to 23 March 2025 | 8 February to 23 March 2025 |
| Products | 8 | 30 |
| Card sales | 3,547 | 182 |
| Cash sales | 89 | 80 |
| Anonymous card IDs | Yes, for card sales ([kept](docs/adr/0007-keep-anonymous-card-ids.md)) | No |

Neither file states a currency.

To refresh the data, download it from the Kaggle link above (a free Kaggle
account is required), place the files in `data/coffee-sales/` and run both
notebooks again. The figures above may then change.

## Project structure

```
multi-agent-sales-analysis/
├── .github/
│   ├── dependabot.yml    # Weekly package update suggestions
│   └── workflows/        # Automatic tests on GitHub
├── app/
│   └── database.py       # Read-only access to the clean data
├── data/
│   └── coffee-sales/     # Original data (index_1.csv, index_2.csv)
├── docs/
│   └── adr/              # Decision records: what was decided and why
├── notebooks/
│   ├── 01_explore.ipynb  # Explore the original files
│   └── 02_clean.ipynb    # Clean the data and create data/sales.db
├── tests/                # Automated tests
├── .env.example          # Template for your API keys
├── .gitignore
├── .python-version       # The Python version uv uses
├── LICENSE
├── README.md
├── pyproject.toml        # Packages the project uses directly
└── uv.lock               # Exact versions of every package
```

The reasons behind the main choices are in the
[decision records](docs/adr/README.md).

## License

- **Code** in this repository is licensed under the [MIT License](LICENSE)
  © 2026 Amira Ghoneim and Merocode.
- **Data** in `data/coffee-sales/` comes from Kaggle and is released under
  [CC0 1.0 (Public Domain)](https://creativecommons.org/publicdomain/zero/1.0/),
  free to use without restriction or attribution.
