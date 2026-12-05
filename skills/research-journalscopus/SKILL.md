---
name: research-journalscopus
description: Alur riset lengkap dari topik sampai target jurnal Scopus — cari dan saring literatur (OpenAlex + Semantic Scholar, plus PubMed/medical-mcp untuk kedokteran & kedokteran gigi), petakan paper kunci dan sitasinya, temukan research gap, susun matriks literatur, lalu sintesis di NotebookLM (notebook, tanya-jawab berbasis sumber, briefing doc) dan pilih jurnal tujuan yang terindeks Scopus. Use when the user wants to research a topic for a paper, thesis, skripsi, tesis, or disertasi, do a literature review, find a research gap, build a state-of-the-art / literature matrix, or pick a Scopus journal to submit to — "riset untuk jurnal Scopus", "literature review", "cari research gap", "state of the art", "kajian pustaka", "mau publish di Scopus", including medical, dental (kedokteran gigi), nursing, pharmacy, and public-health topics. Also use it for market research on a health or dental product or service in Indonesia — market size, potensi penjualan, business process, sebaran wilayah, white space, pesaing, harga — "analisa pasar", "potensi pasar", "market size", "potential sales di Indonesia", "di mana market yang tinggi", "proses bisnis".
metadata:
  version: "1.1"
  requires: openalex, semantic-scholar, notebooklm MCP servers; pubmed + medical-mcp for health topics; web search for the market track
---

# Research → Scopus journal

One workflow, three servers:

| Server | Tools (prefix) | Use it for |
|:--|:--|:--|
| **OpenAlex** | `openalex_*` | The backbone: structured search, filters, counts, citation graph, journal (source) data. Free and reproducible. |
| **Semantic Scholar** | `s2_*` | Second source: catches papers OpenAlex misses (incl. local Indonesian journals and conference papers), TLDR one-line summaries, influential-citation counts, citation contexts, paper recommendations. |
| **PubMed** | `pubmed_articles` (`method`: `search_keywords`, `search_advanced`, `get_article_metadata`, `get_article_pdf`) | Health topics: MEDLINE-indexed literature with PMIDs, journal and date filters. |
| **medical-mcp** | `search-medical-literature`, `get-article-details`, `search-clinical-trials`, `search-clinical-guidelines`, `search-drugs`, `search-drug-safety`, `get-health-statistics`, … | Health topics: PubMed with evidence-level tags, ClinicalTrials.gov, guidelines, drug regulators (FDA/EMA/TGA), FAERS safety, WHO statistics. |
| **NotebookLM** | `notebook_*`, `source_*`, `research_*`, `report_create`, `studio_status` | Reading and synthesis over the chosen papers: source-grounded Q&A, briefing docs, study guides. |

Also follow the OpenAlex rules in `planner-konten/references/openalex-riset.md` (filter keys, IDs, group_by counts) and, if installed, the `journal-database` skill (journal profiles and shortlists). Their rules apply here; this skill doesn't repeat them.

Answer in the user's language (usually Bahasa Indonesia). If a server's tools are missing from the session, say which one and continue with the others; OpenAlex alone can do steps 1–4 and 6. Google Scholar is not used: it blocks automated searches with a CAPTCHA.

## Step 0: Scope (ask once, briefly)

Before searching, confirm what you don't know. Ask in one message, and skip what the user already said:
- Topic / research question, and the field (e.g. Informatics, Education, Management).
- Purpose: skripsi/tesis/disertasi, journal article, or proposal.
- Period (default: last 5 years) and language (default: English + Indonesian).
- For journal targeting: Scopus quartile wanted (Q1–Q4), max APC, open access required or not, and deadline if any.

## Step 1: Map the topic (OpenAlex)

1. `openalex_resolve_name` with `entity_type: "topics"` on the topic in English. Keep the best `T…` ID; note its subfield/field.
2. Size it: `openalex_analyze_trends` on works, `group_by: "publication_year"`, `filters: {"primary_topic.id": "T…", "publication_year": "2015-"}`. Rising, flat, or falling? (The current year is partial.)
3. If the topic is narrower than any `T…`, use `filters: {"title_and_abstract.search": "<keywords>"}` instead, and say so.

Range syntax: `"2020-"`, `"2019-2024"`, `">49"`, `"<501"`. `>=`/`<=` are rejected.

## Step 2: Find the literature

**OpenAlex (main set).** `openalex_search_entities`, `entity_type: "works"`:
- Most-cited foundation: `sort: "-cited_by_count"`, `filters: {"primary_topic.id": "T…", "type": "article"}`, `per_page: 25`.
- Recent state of the art: same filters plus `"publication_year": "2022-"`, sorted by `-cited_by_count` and separately by `-publication_date`.
- Reviews to start from: add `"type": "review"`.
- Select: `["id","display_name","publication_year","doi","cited_by_count","author_list","primary_location","open_access","abstract_inverted_index"]`. Drop the abstract field when you only need a list.

**Semantic Scholar (gap filling + summaries).**
- `s2_search_papers` with `query`, `year` (`"2020-"`, `"2019-2023"`), optional `fields_of_study`, `min_citation_count`, `open_access_only`, `publication_types` (`"JournalArticle,Review"`). Run 2–4 targeted searches, in English and Indonesian terms.
- Without an API key the relevance search is usually rate-limited and the tool falls back to **bulk mode** (`mode` says so): results are sorted by citation count, not relevance, and match keywords loosely. Read the titles and drop off-topic hits; in bulk mode `"exact phrase"`, `+required` and `-excluded` work in `query`.
- Add only papers OpenAlex didn't return (match on DOI, else title). Mark their source as "Semantic Scholar".
- `s2_get_papers_batch` with `DOI:…` IDs (up to 100) gets TLDR summaries, abstracts, and `influentialCitationCount` for the shortlist in one call. Use the TLDR to fill the matrix's Key finding draft, then verify.
- `s2_recommend_papers` with 2–5 key paper IDs finds related work; treat the results as candidates and check them like any other hit.
- On `HTTP 429` errors, wait and retry once, then continue with OpenAlex. A free key (semanticscholar.org/product/api) set as `SEMANTIC_SCHOLAR_API_KEY` in the server config removes most throttling.

**Citation graph (key papers).** For the 3–5 most central works, `openalex_get_citation_graph`:
- `direction: "cites"`, `sort: "-cited_by_count"`: who built on it.
- `direction: "related_to"`: neighbours you may have missed.
- `direction: "cited_by"`: its own references (the foundations).
- Semantic Scholar's `s2_citation_graph` (`direction: "citations"` or `"references"`) adds `isInfluential` and the sentence where the paper is cited (`contexts`), which shows *how* later work uses it.

Never invent a paper, author, DOI, or number. Every item in the output must come from a tool result.

## Step 3: Literature matrix

Build a table for the selected papers (typically 15–30):

| # | Author (year) | Title | Journal | Method / study design | Data / context | Key finding | Limitation / gap | Cited by (OpenAlex / S2) | DOI / PMID |

- Fill Method, Data, Finding, and Limitation from the abstract or TLDR (OpenAlex / Semantic Scholar) or from NotebookLM answers (step 5). If neither says it, write "not stated" rather than guessing.
- Group rows by theme or approach when the set is big.
- Offer to export it as CSV or a Google Sheet.

## Step 4: Research gap

Derive gaps from the matrix, not from general knowledge. Look for:
- Methods not yet applied to this problem or context (e.g. Indonesia, SMEs, a specific language).
- Contradicting findings between papers.
- Limitations several papers name ("future work").
- Volume signals: `openalex_analyze_trends` grouped by `authorships.institutions.country_code` or `primary_topic.id` shows where few studies exist.

State each gap in one sentence, cite the 2–3 papers behind it, and suggest one research question per gap.

## Step 5: Synthesis in NotebookLM

NotebookLM actions write to the user's Google account. Creating a notebook and adding sources are fine once the user has asked for NotebookLM work. **Ask before** `notebook_delete`, `source_delete`, or the studio generators (audio, video, slides), which take time and quota.

1. `notebook_list` first; reuse a notebook for this topic if one exists. Otherwise `notebook_create` with a clear title ("Lit review – <topic> – <date>").
2. Add sources, preferring full text:
   - `source_add_url` with the open-access PDF/landing URL (`open_access.oa_url` or `best_oa_location`) or the DOI URL (`https://doi.org/…`).
   - Closed-access paper with no OA copy: add its title + abstract with `source_add_text`, labelled as abstract-only.
   - Keep to the selected set (NotebookLM caps sources per notebook; stay under ~50).
3. `notebook_query` to fill the matrix columns and test the gaps, e.g. "For each source, what method and dataset were used?", "Which limitations do the sources mention?", "Where do the findings disagree?". Follow up in the same conversation.
4. Optional: `research_start` (web) to find more sources → `research_status` → `research_import` only for items that pass the same filters.
5. Deliverables: `report_create` (briefing doc or study guide), then `studio_status` for the link.

NotebookLM answers are grounded in the added sources only. Cross-check any number it reports against the paper or OpenAlex before putting it in the output.

## Health track: medicine, dentistry, nursing, pharmacy, public health

When the topic is clinical or biomedical, run this alongside step 2. PubMed is the primary database for these fields, and reviewers expect it.

1. **Search strategy.** Write the question as PICO (Population, Intervention, Comparison, Outcome), and build the query from MeSH terms + synonyms, e.g. `("Silver Diamine Fluoride"[MeSH] OR "silver diamine fluoride") AND ("Dental Caries"[MeSH] OR caries) AND child*`. Report the exact string and the date run; a literature review needs it to be reproducible.
2. **PubMed search.** `pubmed_articles` with `method: "search_advanced"` (`term`, `title`, `author`, `journal`, `start_date`/`end_date` as `YYYY/MM/DD`, `num_results`) or `"search_keywords"` with full PubMed syntax. `get_article_metadata` by PMID for abstract, MeSH, DOI. `get_article_pdf` only returns a PubMed Central link when a free full text exists.
3. **Evidence level.** `search-medical-literature` (medical-mcp) returns the same PubMed hits tagged with study type and grade (Systematic Review/Meta-analysis → RCT → cohort → case report). The tags are automatic labels from title and abstract; confirm the design from the abstract before relying on it. Ignore its `Rank` line unless a `TYPESAFE_API_KEY` is configured (otherwise it is always 0 / "degraded").
4. **Beyond articles** (medical-mcp):
   - `search-clinical-trials`: registered, ongoing, or unpublished trials on ClinicalTrials.gov. Useful for gaps ("trials registered but no results published").
   - `search-clinical-guidelines`: current practice recommendations to frame the background.
   - `search-drugs`, `search-drug-safety`, `search-drug-nomenclature`: regulatory status, adverse events (FAERS), standard drug names, for pharmacology or materials topics.
   - `get-health-statistics`: WHO Global Health Observatory indicators for the burden-of-disease paragraph (cite the indicator code and year).
5. **Dentistry.** There is no dental-only database here. Use PubMed with dental MeSH terms (`Dental Caries`, `Periodontitis`, `Dental Implants`, `Orthodontics`, `Endodontics`, `Pit and Fissure Sealants`…), and OpenAlex with the Dentistry field: filter `primary_topic.field.id: "35"` (all dentistry), or a subfield via `primary_topic.subfield.id`: `3500` General Dentistry, `3504` Oral Surgery, `3505` Orthodontics, `3506` Periodontics (OpenAlex IDs, checked 2026-11-14). Journal targeting (step 6) works the same.
6. **Merge and dedupe** with the OpenAlex / Semantic Scholar set by DOI, then PMID, then title. Record the PMID in the matrix.
7. **For a systematic review,** keep counts for a PRISMA flow: records per database, duplicates removed, screened, excluded with reasons, included. Say clearly that PubMed alone is not enough for a full systematic review (Scopus, Embase, Cochrane CENTRAL are usually required and are not available through these tools).

Nothing in this track is medical advice. When the user asks a clinical question about a patient, answer with the evidence found and say it does not replace clinical judgment.

## Step 6: Target Scopus journals

1. Where this topic gets published: `openalex_analyze_trends` on works, `group_by: "primary_location.source.id"`, `filters: {"primary_topic.id": "T…", "publication_year": "2021-", "type": "article", "primary_location.source.type": "journal"}`, `per_page: 50`.
2. Add the journals of your key papers from step 2.
3. Profile the candidates with the `journal-database` workflow if installed (otherwise `openalex_search_entities` on sources) (h-index, 2yr citedness, OA/DOAJ, APC, `listed_in`, country) and drop any that fail the user's APC/OA constraints.
4. **Scopus status and quartile.** OpenAlex does not provide Scopus indexing or quartiles. For each finalist:
   - If a browser tool is available, look up the ISSN on scimagojr.com (quartile, SJR, subject area; SJR only lists Scopus journals) and Scopus Sources (scopus.com/sources) for current coverage. Report what the page shows and its date.
   - Otherwise list the finalists with their ISSNs and tell the user to check them there. Never state a quartile or "indexed in Scopus" without a source.
   - Flag discontinued titles and anything that looks predatory: very high volume, generic scope, fast-review promises, no `doaj` in `listed_in`, low citedness.
5. Output a shortlist of 5–10 journals: journal, ISSN, publisher, quartile (with source or "check"), topic-article count, h-index, APC, OA, and a one-line fit reason.

## Market-research track: market size, regions, business process

Use this when the user asks how big a market is, how much can be sold, where demand is highest, how the business works, or who the competitors are, for a health or dental product or service in Indonesia. It sits on top of the literature steps: the clinical evidence (steps 2–3 and the health track) feeds the "need" figure and the product comparison. Skip step 6 (journal targeting) unless they also want to publish.

Scripts live in `scripts/` beside this file. Run them with `python3 -I`, write their output to a scratch folder, and keep the assumptions file you used with the results.

### M1. Scope

Confirm in one line what you assumed, unless the user said it: the product or service and its variants (e.g. metal / self-ligating / aligner), the paying customer, the geography (default: all of Indonesia by province), and the deliverable (report page, doc, sheet, slides).

### M2. Demand side

- **Population by province:** `scripts/provinces.py OUT` → `provinces.json` (BPS mid-2025 population and 2024 GRDP per capita, via Wikipedia because BPS table pages don't fetch). Check it prints 38 provinces and ≈284 million.
- **Target age share:** BPS Sensus 2020 generations (Gen Z 27.94%, Millennials 25.87%) unless the product has its own age band.
- **Need:** from the literature, as a prevalence in the target group (for orthodontics: IOTN DHC 4–5, 12.5–35%, base 20.6%). Use measured indices, not slogans: the Indonesian "80% malocclusion" figure has no traceable primary source and is not used.
- **Ability to pay:** BPS 2024 middle class 17.13% (47.85 M); the aspiring middle class (49.22%) only through instalments, in the high scenario.

### M3. Supply side

- **Dental providers:** `scripts/pdgi_counts.py OUT --competency "Dokter Gigi Spesialis <name>"` reads the public PDGI certification register: national counts for every competency, then each of ~300 branches, rolled up to provinces (`pdgi_by_region.json`). A full run takes ~15 minutes: start it in the background and do M4 meanwhile. `--limit 3` for a quick test. About 10% of specialists have no branch: report the national count and the mapped count side by side.
- **Throughput:** cases per provider per year is usually unknown in Indonesia. Use a published foreign benchmark only as a ceiling (orthodontics: US 2025, 295 starts per orthodontist), and set low/base/high as labelled assumptions.
- **General practitioners** often deliver part of the volume (braces in Indonesia): give them their own line with a share-doing-it and a cases-per-year assumption.
- Other professions: look for the equivalent public register (KKI, a professional association) and say what you used.

### M4. Prices, players, and rules (web search)

- **Prices:** search clinic price pages and consumer-finance articles (OCBC, Halodoc, Cermati), in Indonesian. Record each range with its source and date; a page from before 2023 is flagged as old. Include recurring fees (control visits) in the price per case.
- **Players:** local and regional brands, chains, direct-to-consumer startups (for aligners: Invisalign via dentists, Rata, KLAR, Zenyum). Funding news gives patient counts where they exist.
- **Market reports** (Ken Research, Meticulous, IMARC) are paywalled: quote only the figure their public page states, name what it measures (product vs service), and never use it as an input without saying so.
- **Rules:** search the regulation that limits who may provide the service (e.g. Permenkes 39/2014 on tukang gigi) and note the informal or illegal segment.

### M5. The model

- Copy `scripts/assumptions_orthodontics.json`, replace every value and its `source`, then `scripts/market_model.py ASSUMPTIONS.json DATA_DIR OUT`. It prints three scenarios: addressable people, new cases per year (specialist + GP), the cases-to-addressable ratio, average ticket, value in Rp and US$, value per product, and active users.
- **Consistency check:** new cases per year should be a few % (roughly 2–8%) of the addressable group. Far outside that, an input is off: say which one you changed and why.
- The value is **service revenue paid by patients**, not product sales; say so wherever the number appears.
- The two weakest inputs drive the range (here: cases per provider, GP share). Name them in the result.

### M6. Regions

`market_model.py` also splits the national value by region when `pdgi_by_region.json` is in DATA_DIR: weight = population × min(GRDP per capita ÷ national, 2), the cap damping mining provinces. It flags **white space**: demand share above the mean and specialists per 1 million below the national figure. Present three tiers: largest markets (volume, most competition), white space (expansion priority), and under-served (long term, e.g. tele-dentistry or GP partnerships).

### M7. Business process

Describe, from what you found: the patient journey stage by stage (awareness → consultation → records → plan and payment → fitting → controls → removal → retention), where the cash comes in (deposit, instalments, per-visit fees, packages), the revenue model per product (recurring visits vs upfront package; main cost; chair time), the value chain (manufacturer → distributor → clinic → patient, and who skips it), and the players. Numbers here need sources like everywhere else; a step with no sourced figure gets a description, not a made-up price.

### M8. Deliverables

- Charts that carry the decision: value per scenario split by product; potential per region (highlight the leaders); specialist density for the largest markets against the national average (highlight white space).
- When the user asks for a spreadsheet, build it live: a **Model** sheet with the assumptions as input cells and the results as formulas, and a **Regions** sheet whose potential is `share × Model!<total>`, so changing an assumption updates everything. Add sheets for the comparison table, the literature, prices, the business process, and sources.
- A doc, a slide deck and a report page can carry the same content; keep the numbers identical across them, and check one against the model before handing over.

Never present a model estimate as data: label it "estimasi model", keep the assumptions table with it, and keep official figures (BPS, PDGI) separate from assumptions.

## Final output

1. Topic map: topic ID, trend, size.
2. Literature matrix (step 3) with sources marked OpenAlex / Semantic Scholar / PubMed. For health topics, add the search strings and (for systematic reviews) the PRISMA counts.
3. Research gaps with supporting papers and research questions.
4. NotebookLM: notebook name and link, report link if made.
5. Journal shortlist with the Scopus/quartile check status.
6. Method note: tools, filters, date retrieved, and limits (OpenAlex and Semantic Scholar ≠ Scopus; their citation counts differ from each other and from Scopus/Google Scholar; NotebookLM is grounded only in added sources).
7. Market track (when asked): scenario table and value per product, regional table with tiers and white space, business process, players and prices with sources, the assumptions table, and which inputs drive the range.

Offer to save the matrix and shortlist as a Google Sheet or a doc.
