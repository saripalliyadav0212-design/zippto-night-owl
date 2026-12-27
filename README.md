# Zippto Night Owl

Are midnight-to-4 AM orders making or losing money? Since launch they lose Rs 21.52 per order, mainly because of the fixed night store cost.

## Files
- `sql/01_clean.sql`: IST conversion, de-duplication, city names, test orders, refunds, store-night costs
- `sql/02_questions.sql`: the 12 business questions
- `answers.md`: each answer with its query
- `run.py`: loads the CSVs into SQLite, runs the SQL, adds the experiment readout
- `app.py`: Streamlit dashboard (reads the aggregates in `data/`)

## Run
    pip install -r requirements.txt
    python run.py path/to/unzipped_dataset
    streamlit run app.py

## Assumptions
- Margin follows `cost_sheet.json`; refunds are not deducted from it.
- Night store cost: 16 night-enabled stores x 56 nights.

Built with AI assistance.
