import os
import functools
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "lending_club_loan.csv")
EMP_MAP = {"< 1 year": 0, "1 year": 1, "2 years": 2, "3 years": 3, "4 years": 4, "5 years": 5, "6 years": 6, "7 years": 7, "8 years": 8, "9 years": 9, "10+ years": 10}
GRADES = list("ABCDEFG")


@functools.lru_cache(maxsize=1)
def load_clean_data(csv_path=CSV_PATH):
    data = pd.read_csv(csv_path, usecols=lambda c: c not in ("emp_title", "title"))
    data["term_months"] = data["term"].str.extract(r"(\d+)").astype(int)
    data["emp_length_num"] = data["emp_length"].str.strip().map(EMP_MAP)
    data["emp_length_num"] = data["emp_length_num"].fillna(data["emp_length_num"].median())
    data["is_default"] = (data["loan_status"] == "Charged Off").astype(int)
    data["mort_acc"] = data["mort_acc"].fillna(data["mort_acc"].median())
    data["revol_util"] = data["revol_util"].fillna(data["revol_util"].median())
    data["pub_rec_bankruptcies"] = data["pub_rec_bankruptcies"].fillna(0)
    data = data.drop(columns=["address", "term", "emp_length"])
    data = data.dropna().reset_index(drop=True)
    data = data[data["dti"] <= 60].reset_index(drop=True)
    data["grade_num"] = data["grade"].map({g: i + 1 for i, g in enumerate(GRADES)})
    data["total_payment"] = data["installment"] * data["term_months"]
    data["total_interest"] = data["total_payment"] - data["loan_amnt"]
    data["payment_to_income"] = data["installment"] * 12 / data["annual_inc"]
    return data


NUMERIC_FIELDS = ["loan_amnt", "int_rate", "installment", "annual_inc", "dti"]
