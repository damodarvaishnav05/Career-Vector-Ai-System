# CareerVector AI System

Advanced **Streamlit** app that compares your resume against a job description and returns a weighted match score, strengths, missing skills, and an apply/pass recommendation — fully **offline** using local NLP (no API keys).

## Features

- **Multi-format input**: PDF, DOCX, TXT (upload or paste)
- **Weighted scoring**: technical skills, semantic fit (TF-IDF), experience, education, soft skills
- **Skill extraction**: taxonomy-based matching with fuzzy fallback
- **Visual dashboard**: gauge, radar chart, category bars, skill heatmap
- **Actionable output**: strengths, prioritized gaps, next steps, JSON export
- **Recommendations**: Strong Apply → Pass with confidence score



## Quick Start

```bash
cd careervector-ai-system
python -m venv .venv

# Windows
.venv\Scripts\activate

# On windows for bash terminal
source .venv/Scripts/activate


pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Project Structure
```
careervector-ai-system/
├── app.py                    # Streamlit UI
├── careervector/
│   ├── analyzer.py           # Main orchestrator
│   ├── matcher.py            # Semantic + experience analysis
│   ├── models.py             # Result dataclasses
│   ├── recommender.py        # Apply/pass logic
│   ├── scorer.py             # Weighted scoring
│   ├── skills.py             # Skill taxonomy & extraction
│   └── text_extractor.py     # PDF/DOCX/TXT parsing
├── data/
│   └── skills_taxonomy.json  # Skill categories
└── requirements.txt
```



## Scoring Model


| Category          | Weight |
| ----------------- | ------ |
| Technical Skills  | 40%    |
| Semantic Fit      | 25%    |
| Experience        | 15%    |
| Education & Certs | 10%    |
| Soft Skills       | 10%    |

## Streamlit app deployed - 
https://career-vector-ai-system-nn1.streamlit.app/
