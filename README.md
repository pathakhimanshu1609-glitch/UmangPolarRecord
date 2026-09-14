# PolarRecord.in — Automated Polar Science Public Outreach & Digital Archive Portal

An AI-powered public outreach platform and digital archive system for India's polar and cryosphere scientific expeditions across **Antarctica** (Bharati, Maitri, Dakshin Gangotri), the **Arctic** (Himadri), the **Southern Ocean**, and **Himalayan** research stations.

---

## 📌 Executive Summary

**PolarRecord.in** bridges the gap between complex polar research data (70–80 page PDF expedition reports, raw CSV/XLSX environmental datasets, academic publications) and public science outreach. Using generative AI analysis pipelines, the system automatically ingests scientific documents and datasets, extracts empirical metrics, and produces multi-channel outreach assets—including automated homepage feed posts, plain-language dataset breakdowns, and staged social media captions.

---

## 🎯 Key Capabilities & Core Modules

### 1. Automated Document & Dataset Ingestion
* **Full PDF Text Extraction**: Ingests lengthy multi-page expedition reports (up to 70–80+ pages) without truncation using `pypdf`.
* **Empirical Dataset Parsing**: Reads raw CSV and XLSX files via `pandas`, automatically computing row counts, column metrics, min/max/mean statistics, and temporal coverage ranges.

### 2. Multi-Tier AI Content Generation
* **Category 1: Automated Homefeed Posts (50–80+ words each)**:
  * **Post Type A ("Did You Know?")**: Insight-focused post highlighting key takeaways, intriguing facts, or environmental anomalies from the uploaded document.
  * **Post Type B ("Newsflash")**: Headline-driven announcement post featuring a direct link back to the original full report or dataset.
* **Category 2: Social Media Outreach Captions (50–80+ words each)**:
  * Generates 2 clickbait, highly shareable social media captions with emojis, engaging hooks, call-to-actions, and trending hashtags (`#PolarScience`, `#Antarctica`, `#Arctic`, `#PolarData`).
* **Website Post Summaries (80–120+ words)**: Structured, executive blog posts summarizing expedition findings.
* **Plain-Language Explanations**: Translates raw numerical data tables into accessible, non-technical insights for students and the general public.

### 3. Direct Publishing & Staging Review Panel (`/review`)
* **Direct Asset Access**: Primary reports, datasets, publications, and institutional activities are published immediately upon upload.
* **Staging Area**: AI-generated captions and homepage feed items populate directly into the Review Panel in `draft` status for editorial review.
* **1-Click Caption Tools**: Includes a 1-click **"Copy Caption"** clipboard tool with live feedback (`✓ Copied!`) and an **"Export All Staged Captions (.txt)"** button for social media managers.

### 4. Dynamic 2-Tier GCMD Category System
* Implements the **GCMD Science Keywords** standard with 12 Primary Categories (*Atmosphere, Cryosphere, Oceans, Land Surface, Biosphere, Climate Indicators, Solid Earth, Paleoclimate, Agriculture, Bio-Classification, Spectral/Engineering, Sun-Earth Interaction*) and dynamic subcategory dependent selectors.

### 5. Interactive Media & UI Components
* **In-Card Photo Slideshows**: Multi-image preview widgets with navigation buttons (`<` / `>`) and counter badges (`1 / 3`).
* **Inline Document Preview**: PDF modal preview iframe enabling users to view report documents inline without downloading.

---

## 🛠️ Technical Approach

```mermaid
flowchart TD
    A[User Uploads PDF Report / Dataset] --> B[Direct Storage & Asset Record Creation]
    A --> C[AI Extraction Pipeline]
    
    subgraph Data Extraction & Processing
        C -->|PDF File| D[PyPDF Text Extractor]
        C -->|CSV / XLSX File| E[Pandas Data Profiler]
    end

    D --> F[Gemini LLM Processing Pipeline]
    E --> F

    subgraph Multi-Tier Generation
        F --> G[Website Blog Summary]
        F --> H[Post Type A: Did You Know - 50+ w]
        F --> I[Post Type B: Newsflash - 50+ w]
        F --> J[Clickbait Social Captions 1 & 2 - 50+ w]
    end

    G --> K[Staging Area / Review Queue]
    H --> K
    I --> K
    J --> K

    K -->|Admin 1-Click Copy / Export| L[Social Media Export .txt]
    K -->|Admin Approve & Publish| M[Public Home Feed]
```

1. **Storage & Database Concurrency**:
   - Files are stored in secure local upload paths with hashed identifiers.
   - SQLite database runs in **Write-Ahead Logging (WAL) journal mode** with extended busy timeouts (`timeout=30`) to ensure high concurrency during AI tasks.
2. **Word Count Safeguard Engine (`_ensure_min_words`)**:
   - Strict prompt engineering supplemented by an automated post-processor ensuring every single generated post and caption strictly meets or exceeds **50 to 80 words**.

---

## 📊 Feasibility & Viability

* **Technical Feasibility**: Built using lightweight Python Flask, SQLite (WAL mode), and Google Gemini LLM API. Requires minimal server overhead and can run efficiently on standard cloud or on-premise infrastructure.
* **Operational Viability**: Eliminates manual content writing bottlenecks for scientific outreach teams. Automates content drafting while keeping human-in-the-loop editorial control.
* **Scalability**: Decoupled architecture allows effortless scaling—moving to PostgreSQL and cloud object storage (S3/GCS) when file volumes grow.

---

## 🌟 Impact & Benefits

| Beneficiary | Benefit |
| :--- | :--- |
| **General Public & Students** | Access to plain-language scientific summaries and engaging "Did You Know" facts without getting bogged down by scientific jargon. |
| **Research Institutions** | Automated promotion of expensive polar research expeditions and datasets, increasing repository visibility and citations. |
| **Social Media & Outreach Teams** | Instant generation of ready-to-use, clickbait social captions with 1-click clipboard copy and text export tools. |
| **Scientists & Policy Makers** | Searchable archive categorized under GCMD scientific standards with inline previews and instant metadata access. |

---

## ⚠️ Risks, Challenges & Solutions

| Risk / Challenge | Potential Impact | Technical Solution Implemented |
| :--- | :--- | :--- |
| **Hallucination / Inaccurate Summaries** | Misrepresenting scientific data to the public | Generated AI content is held in `draft` status inside the **Staging Area (`/review`)** for mandatory admin verification before public release. |
| **Extremely Long Documents (70–80+ Pages)** | Text truncation or token limit exhaustion | Integrated `pypdf` with a generous 400,000 character buffer, allowing full document analysis. |
| **Truncated / Short AI Teasers** | Underwhelming 1-line posts (e.g. 10 words) | Implemented `_ensure_min_words()` post-processor guaranteeing **50–80+ words** per post. |
| **Database Locks Under Concurrent Requests** | Server errors during simultaneous uploads | Configured SQLite with **WAL (Write-Ahead Logging)** mode and 30-second timeout. |

---

## 💻 Tech Stack

* **Backend Framework**: Python 3.13 / Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF
* **AI & LLM Integration**: Google Gemini API (`google-genai` / `google.generativeai`)
* **Data Processing & PDF Parsing**: `pandas`, `openpyxl`, `pypdf`
* **Database**: SQLite3 with **WAL Journaling**
* **Frontend**: HTML5, Jinja2 Templates, Tailwind CSS, JavaScript (ES6+), FontAwesome / Feather Icons

---

## 🚀 Getting Started

### 1. Prerequisites
* Python 3.10+
* Google Gemini API Key

### 2. Installation
```bash
# Clone repository
git clone https://github.com/your-org/polar-record.git
cd polar-record/voyage

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file in `voyage/`:
```env
SECRET_KEY=your_secret_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Running the Application
```bash
python run.py
```
The portal will be available at `http://127.0.0.1:5000`.
