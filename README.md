# Zippto Night Owl: are late-night orders making or losing money?

Night orders lose money: contribution margin is -21.52 rupees per order by night and +97.17 by day.

- Dashboard: https://zippto-nightowl.streamlit.app/
- Report and CFO memo: report.pdf
- Answer table: outputs/answer_table.md

## Run
1. Download the dataset and unzip it into `data/`:
   https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip
2. `pip install -r requirements.txt`
3. `mkdir -p outputs && python run.py && python experiment.py`
4. `streamlit run app.py`
