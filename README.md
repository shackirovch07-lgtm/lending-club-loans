# Lending Club loans

Final project for Python for Data Science (DSBA), 2025/2026. Chingiz Shakirov and Nikita Golubev, group 251-1.

The dataset is about 396 thousand Lending Club loans. Each loan is already either fully paid or charged off, and we look at which features of a loan are connected to it going bad. The short version: the grade and the interest rate are the strongest signals, and the term and the borrower's debt to income add a bit on top.

## Files

```
Lending_Club_Project.ipynb   the report notebook, already run with plots
data/lending_club_loan.csv   the dataset
app/data.py                  loading and cleaning
app/streamlit_app.py         the report as a web app
app/api.py                   a small REST API
run_web.command              start the web report
run_api.command              start the REST API
requirements.txt             packages
```

The cleaning lives only in app/data.py so the notebook, the website and the API all start from the same cleaned table.

## Notebook

It is already run, so just open it:

```
jupyter lab Lending_Club_Project.ipynb
```

## Web report

Double click run_web.command, it sets up the environment on the first run and opens at http://localhost:8501.

From a terminal:

```
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m streamlit run app/streamlit_app.py
```

## REST API

Double click run_api.command, then open http://localhost:8000/docs. Some examples:

```
curl "http://localhost:8000/loans?grade=C&term=60&limit=5"
curl "http://localhost:8000/stats?group_by=grade&metric=default_rate"
curl -X POST "http://localhost:8000/loans" -H "Content-Type: application/json" -d '{"loan_amnt":15000,"term_months":36,"int_rate":12.5,"grade":"B","annual_inc":70000}'
```

## Deploy the web report

Push this folder to a public GitHub repo, then on https://share.streamlit.io sign in with GitHub, pick the repo, branch main and main file app/streamlit_app.py, and deploy.
