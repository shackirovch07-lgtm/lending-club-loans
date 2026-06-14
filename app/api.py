from typing import Optional, List, Literal
import math
from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel, Field
from app.data import load_clean_data, GRADES

app = FastAPI(title="Lending Club API", version="1.0.0")

data = load_clean_data()
custom_loans: List[dict] = []
out_cols = ["loan_amnt", "term_months", "int_rate", "installment", "grade", "annual_inc", "dti", "purpose", "loan_status", "is_default"]


def records(df):
    rows = df[out_cols].astype(object).to_dict(orient="records")
    for r in rows:
        for k, v in r.items():
            if isinstance(v, float) and math.isnan(v):
                r[k] = None
    return rows


class LoanIn(BaseModel):
    loan_amnt: float = Field(..., gt=0, example=12000)
    term_months: Literal[36, 60] = Field(36)
    int_rate: float = Field(..., gt=0, lt=100, example=13.5)
    grade: str = Field(..., pattern="^[A-G]$", example="B")
    annual_inc: float = Field(..., gt=0, example=65000)
    purpose: str = Field("debt_consolidation", example="car")


class LoanOut(LoanIn):
    id: int
    installment: float
    total_interest: float


@app.get("/")
def root():
    return {"name": "Lending Club API", "loans": int(len(data)), "endpoints": ["GET /loans", "GET /stats", "POST /loans", "GET /loans/custom", "/docs"]}


@app.get("/loans")
def get_loans(grade: Optional[str] = Query(None), term: Optional[int] = Query(None), purpose: Optional[str] = Query(None), min_amnt: Optional[float] = Query(None, ge=0), max_amnt: Optional[float] = Query(None, ge=0), only_default: Optional[bool] = Query(None), limit: int = Query(20, ge=1, le=200), offset: int = Query(0, ge=0)):
    df = data
    if grade is not None:
        df = df[df["grade"] == grade]
    if term is not None:
        if term not in (36, 60):
            raise HTTPException(400, "term must be 36 or 60")
        df = df[df["term_months"] == term]
    if purpose is not None:
        df = df[df["purpose"].str.contains(purpose, case=False, na=False)]
    if min_amnt is not None:
        df = df[df["loan_amnt"] >= min_amnt]
    if max_amnt is not None:
        df = df[df["loan_amnt"] <= max_amnt]
    if only_default is not None:
        df = df[df["is_default"] == (1 if only_default else 0)]
    page = df.iloc[offset:offset + limit]
    return {"total": int(len(df)), "offset": offset, "limit": limit, "count": int(len(page)), "items": records(page)}


@app.get("/stats")
def get_stats(group_by: Literal["grade", "purpose", "term_months"] = Query("grade"), metric: Literal["default_rate", "avg_int_rate", "avg_loan_amnt", "count"] = Query("default_rate")):
    g = data.groupby(group_by)
    if metric == "default_rate":
        res = (g["is_default"].mean() * 100).round(2)
    elif metric == "avg_int_rate":
        res = g["int_rate"].mean().round(2)
    elif metric == "avg_loan_amnt":
        res = g["loan_amnt"].mean().round(2)
    else:
        res = g.size()
    res = res.sort_values(ascending=False)
    return {"group_by": group_by, "metric": metric, "result": {str(k): float(v) for k, v in res.items()}}


@app.post("/loans", response_model=LoanOut, status_code=201)
def create_loan(loan: LoanIn):
    r = loan.int_rate / 100 / 12
    n = loan.term_months
    installment = loan.loan_amnt * r * (1 + r) ** n / ((1 + r) ** n - 1) if r > 0 else loan.loan_amnt / n
    total_interest = round(installment * n - loan.loan_amnt, 2)
    rec = LoanOut(id=len(custom_loans) + 1, installment=round(installment, 2), total_interest=total_interest, **loan.model_dump())
    custom_loans.append(rec.model_dump())
    return rec


@app.get("/loans/custom")
def list_custom():
    return {"count": len(custom_loans), "items": custom_loans}
