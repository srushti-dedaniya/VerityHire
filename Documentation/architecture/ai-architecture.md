# VerityHire — AI & Intelligence Architecture (Phase B)

## Hybrid Resume Intelligence Pipeline

Both the **Student Portal** and **HR Portal** share the exact same backend engine:

1. **Secure Ingestion (`app/services/storage_service.py`)**: Validates file extension (`.pdf`/`.docx`), MIME type, magic-byte header (`%PDF-` / `PK\x03\x04`), archive integrity (checks `word/document.xml`, rejects macros/zip-bombs), file size (`MAX_RESUME_SIZE_MB=10`), and SHA-256 deduplication. Files are stored privately under UUID filenames outside public web roots.
2. **Document Parsing (`app/resume_parser/`)**:
   - `pdf_parser.py` — PyMuPDF (`fitz`) text, hyperlink, multi-column geometry, and heading font-size extraction; detects scanned/image-only PDFs (`ocr_required`).
   - `docx_parser.py` — `python-docx` paragraphs, headings, tables, and relationship hyperlinks.
   - `parser_factory.py` — Dispatches by validated document type.
   - `text_extractor.py` — Sections raw text (`summary`, `education`, `experience`, `projects`, `skills`, `certifications`, `achievements`) without inventing missing values.
   - `layout_analyzer.py` — Separate formatting, readability, structure, and completeness checks.
3. **JD Intelligence (`app/matching_engine/jd_parser.py`)**: Classifies requirements into **mandatory**, **preferred**, and **optional** while separating company boilerplate from hiring criteria.
4. **Skill Taxonomy (`app/ai_engine/skill_taxonomy.py`)**: Normalized canonical taxonomy across 7 categories with strict alias boundaries (`React.js → React`, `JS → JavaScript`, `Postgres → PostgreSQL`, `Node → Node.js`, `Java` guarded against `JavaScript`, `C` guarded against `C++`/`C#`).
5. **Pluggable Semantic Matching (`app/matching_engine/embeddings.py`)**:
   - Default CPU baseline: **`TfIdfSemanticProvider`** (`scikit-learn` word + bigram sublinear TF-IDF cosine similarity). Zero paid API keys or multi-GB downloads required.
   - Optional upgrade: **`SentenceTransformerProvider`** (`sentence-transformers/all-MiniLM-L6-v2`) lazily loaded when installed locally and selected via `EMBEDDING_PROVIDER=sentence-transformers`.
6. **Explainable Weighted Scoring (`app/matching_engine/scoring.py`)**:
   - **Job Compatibility Score** = normalized weighted sum across:
     - Technical Skills: `35%`
     - Experience Relevance: `20%`
     - Project Relevance: `20%`
     - Education Compatibility: `10%`
     - Semantic Similarity: `10%`
     - Resume Completeness: `5%`
     *(Dimensions omitted by the JD are dynamically normalized out rather than unfairly penalizing candidates.)*
   - **Resume Quality Score** — separate score measuring formatting, readability, structure, and completeness.
   - **Evidence Coverage Score** — separate score measuring the fraction of JD skills backed by project/experience descriptions (`supported`) vs bare list mentions (`mentioned`).
   - Every score carries a disclaimer: alignment is **not** a hiring probability or external truth score.
7. **Grounded Resume Improvement (`app/ai_engine/resume_improvement.py`)**: Generates bullet rewrite suggestions using only facts already present in the resume; never invents metrics, awards, revenue, or technologies.

## Current Limitations & Phase C Boundary

- External GitHub repository, live deployment, and certificate verification are **not** performed in Phase B (marked `external_verification_pending` where applicable; scheduled for Phase C).
- Scanned image-only PDFs return `ocr_required` instead of silent empty scores (OCR integration is optional/future).
- Baseline matching uses TF-IDF cosine similarity rather than neural embeddings until `sentence-transformers` is explicitly installed.
- Model evaluation metrics (precision, recall, F1, NDCG) must be benchmarked on a labeled, legally obtained dataset before advertising accuracy numbers.
