# When Accuracy Misleads: Sustainability Disclosures and Bank Credit Risk

**Supplementary File S2 · Replication data and analysis code**

Analytical release based on archive V11 of 25 December 2026. This package contains the matching rules, document counts, public source records, stored model outputs and code for the article and Supplementary File S1. The source records cover public bank reports and statistics from the Banks Association of Türkiye. The archive excludes licensed LSEG balance sheet data, provider identifiers, original bank reports and full report texts.

## What the scripts reproduce

The study compares new sustainability topics in annual reports with those identified after adding supplementary reports in both years. The historical exercise holds the number of review places fixed each year. Across 106 forecasts, 10 of 27 places changed hands. Mean absolute error was 0.45 basis points lower with the combined count. The conditional 95% interval for the difference includes zero. The share of observed increases in nonperforming loan ratios captured by the selected banks fell from 32.9% to 24.0%.

| Research question | Files |
| --- | --- |
| Which topics qualify as new? | [Topic comparisons](results/article/Table_2.csv) · [Figure 1](results/article/Figure_1.pdf) · [Figure 2](results/article/Figure_2.pdf) |
| Which banks enter the review list? | [Rankings](results/ranks.csv) · [Figure 3](results/article/Figure_3.pdf) |
| How do forecast error and the share of deterioration captured compare? | [Annual errors](results/article/Table_4a.csv) · [Decomposition](results/article/Table_4b.csv) · [Review lists](results/article/Table_5.csv) · [Figure 4](results/article/Figure_4.pdf) |

## Run from this folder

Use Python 3.12 in a separate environment. Check the supplied manifest before running the scripts. The scripts write to results and do not send data over the network.

    python -m pip install -r requirements.txt
    python verify_files.py
    python reproduce.py

The default run starts with document counts, archived forecasts and estimated panel slopes. It writes the article tables and figures to results/article. The CSV files immediately under results are intermediate outputs. It reconstructs sample counts, set differences, fixed-quota decisions, error intervals, the exact uniform selection distribution and all four figures. Table 3, the alternative penalties and the additional fits for Supplementary Table S6 use stored estimates in this mode. A successful run ends with Completed. Aggregate values are recorded before display rounding. Font rendering and PDF metadata may vary across systems.

## Refit all five forecast exercises and the reported panel models

An independent license for the annual LSEG banking data is required. Supply either the original annual parquet file or a ZIP archive containing Global_Banking_Final_Parquet.zip with Global_Banking_Integrated_Annual.parquet inside it. Use the archived vintage. Revised vendor extracts may differ. No remote account is contacted.

Copy [the matching template](data/matching_keys_template.csv) to a private directory alongside the annual input and name the copy `matching_keys.csv`. The template identifies each of 43 study codes by market and an example annual report. Populate the blank `bank_id` column using your licensed provider identifiers. Keep both private files outside the repository. The default run does not require these files.

    python reproduce.py /path/to/Global_Banking_Integrated_Annual.parquet

The annual input uses string bank_id, integer fiscal_year, datetime period_end, total_assets, total_equity, gross_loans and net_loans. Use the same currency and scale within a bank-year. Only December year ends enter. matching_keys.csv links study codes to the provider identifiers. public_accounts.csv supplies the consolidated items used for Fifth Third and PNC. The program never writes the vendor balances to disk.

The additional run refits the models, compares the panel estimates with reference_effects.csv, and checks every forecast against reference_scores.csv to an absolute tolerance of 0.000001 basis points. The reference scores remain the common input for plotting and rankings after the comparison. The penalty and additional sensitivity checks use the refitted estimates. The licensed run also creates results/refitted with recalculated checks and training windows. The smallest published change in a ratio is larger than this tolerance.

## From records to tables

- tr_register.csv records the 157 Turkish documents. tr_matches.csv stores the 63 topic counts by document. ana denotes the main document and ek denotes a supplement. Where a bank-year has two supplements, the topic qualifies if either document individually meets the threshold. sozluk.json contains the topic definitions in Turkish. terms_en.tsv contains the corresponding 24 English rules. A trailing asterisk denotes a stem.
- tr_risk.csv and tbb_sources.csv identify the ratios, spreadsheet locations and data releases of the Banks Association of Türkiye. Only the availability of the two following ratios is used for the Turkish coverage count.
- case_trace.csv indexes the seven topics in Figure 1, including the page and normalized text signature. One PDF page may contain multiple matching passages. A zero in the count matrix has no passage to list.
- The international register and count matrix cover 412 documents. The 157 panel observations use 400 of them. The other 12 belong to the two training-only observations and the single test-only observation outside the panel. A date_record can be an upper bound on availability. The support field is supplementary evidence where recorded. A current URL may change after archiving.
- observations.csv holds the union of 160 bank-year records across 45 banks. Filter panel for regressions, train_candidate for the maximum historical training window and test for evaluation. The training and test windows overlap across time. No training outcome extends past the fiscal year of its own forecast origin. The selection flags freeze the eligibility review. The programs do not rediscover the sample from an unrestricted universe of banks.
- A1 and S1 identify the prior annual and separate report. A0 and S0 identify current reports. G and U in this file mean annual and combined entries. M is the number removed and E the number added. The identity is U = G − M + E. The article uses mathematical symbols for these counts. K is annual coverage, L is log retained word count, limit is the latest availability bound, dated is document eligibility under the filing or announcement check and panel_dated also imposes repeated observations.
- R0, R1 and R2 are reported nonperforming loan ratios in percentage points for the report year and two subsequent years. src0 through src2 link them to risk_sources.csv by bank, year and source. post is 100 times R2 less 100 times R1, in basis points. R0 is a forecast predictor. R1 enters the outcome only. Outcomes may be recovered from comparative figures. The archive does not establish first-release vintages for every variable.
- In the forecast files A and U are model scores, not topic counts. financial uses financial predictors, base adds annual length and coverage, A adds annual entries to base and U adds combined entries to base. rolling denotes the main exercise. day restricts the dates, no_loans omits loans, China trains only in China for evaluation elsewhere, exCN trains and evaluates outside China. The outside row in stress.csv instead retains the original scores outside China.
- In results/article, Table_1 to Table_5 reproduce the main tables. Table_4a gives errors by year and Table_4b partitions the difference by observed outcome. Its contribution_bp divides each group’s sum of paired error differences by 106. Its net_reduction_pct divides that contribution by the overall error difference. Supplementary Table S1 uses case_trace.csv and case.csv. S2 uses Table2_and_extensions.csv. S3 uses eligibility flags, annual sample sizes printed by the program and ranks.csv. S4 uses stress.csv and penalties.csv. S5 uses S5_annual.csv and uniform_allocation.csv. The two tails of that distribution describe chance allocation under the observed quotas. They do not estimate sampling uncertainty across future years.
- Figures 1–4 use the example bank’s document-level matches, aggregate gains and exclusions, bank-years selected by one model alone, and the mean absolute errors and shares of deterioration at three quotas, respectively. figures.py writes one vector PDF and one preview PNG per figure.

## Additional materials

- Table_S6.csv in results/article corresponds to Supplementary Table S6. The first four rows separate the change in eligible test observations from the effect of restricting training records. The final two rows use the two-passage threshold for the entry counts and then for the coverage control as well. These are exploratory comparisons.
- checks.csv contains the archived sensitivities. The default run reads these figures. With the annual input, audit_methods.py recomputes them and check_findings.py checks the forecasts using a separate implementation. The fixed scores are used for the main rankings after the checks. data/windows.csv records the corresponding training and evaluation counts.
- data/source_audit.csv records the completed comparison of 569 documents against the archive. The eight alternative copies agreed on topic presence under both thresholds. Their file digests differ. The table records previous checks and does not itself re-extract any text.
- The stored forecasts, estimates and sensitivity analyses are study outputs. No third-party credentials, provider identifiers or licensed balance sheet files are included.

## Optional source check

Use local files named by key as in the registers, with a .pdf extension or .html for the Truist filings. Run the following command from the package folder after installing Poppler with pdftotext. The archive used Poppler 25.03.0. The script checks only the registered files present in the supplied directory. It checks source hashes before matching counts and reports the number tested. It does not validate the economic meaning of a passage or establish its first release date.

    python source_check.py /path/to/local/reports

For TBC23A only, supply TBC23A.txt alongside TBC23A.pdf. The optional ocr.py script can regenerate the text with PyMuPDF, Tesseract, the English language pack and a fresh output directory. Use python ocr.py /path/to/input /path/to/fresh/output and copy the resulting TBC23A.txt next to the PDF. Optical recognition and older document versions may change the match counts. Original report files must be obtained separately under applicable access conditions. No right to redistribute third-party material is granted by this package.
