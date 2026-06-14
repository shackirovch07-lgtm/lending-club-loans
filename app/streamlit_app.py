import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.data import load_clean_data, GRADES

sns.set_theme(style="whitegrid")
st.set_page_config(page_title="Lending Club loans", page_icon="🏦", layout="centered")


@st.cache_data(show_spinner="Loading data...")
def get_data():
    return load_clean_data()


data = get_data()


def show(fig):
    st.pyplot(fig)
    plt.close(fig)


st.title("Lending Club loans: what makes a loan go bad?")
st.write("Python for Data Science (DSBA), 2025/2026. Chingiz Shakirov and Nikita Golubev, group 251-1.")

st.header("Abstract")
st.write("Lending Club is a service where one person asks for a loan and other people put up the money for it. If you are the one investing, the main thing you care about is whether the loan gets paid back. That is what we look at here.")
st.write("There are about 396 thousand loans, and each loan is already either Fully Paid or Charged Off (charged off means the borrower stopped paying). The main result is that the grade and the interest rate are tied very closely to the risk: worse grades and higher rates come with more defaults.")
c1, c2, c3 = st.columns(3)
c1.metric("Loans", str(len(data)))
c2.metric("Default rate", str(round(data["is_default"].mean() * 100, 1)) + "%")
c3.metric("Average rate", str(round(data["int_rate"].mean(), 1)) + "%")

st.header("1. The dataset")
st.write("Each row is one loan with its amount, interest rate, term, grade, some facts about the borrower and the final result in loan_status.")
st.dataframe(data.head(20), width="stretch")
c1, c2 = st.columns(2)
c1.metric("Rows", str(len(data)))
c2.metric("Columns", str(data.shape[1]))

st.header("2. Descriptive statistics")
fields = ["loan_amnt", "int_rate", "installment", "annual_inc", "dti"]
desc = data[fields].describe().T
desc["median"] = data[fields].median()
st.dataframe(desc[["count", "mean", "median", "std", "min", "25%", "75%", "max"]].round(2), width="stretch")
st.write("A typical loan is around 14 thousand with a rate near 13 percent. Income is strongly skewed: a small number of people earn a lot, which pulls the mean above the median.")

st.header("3. Data cleanup")
st.write("We turn the text columns into numbers, build the is_default column, fill the missing values and drop the columns we do not use. This is done in app/data.py, which the notebook and the site share, so they clean the data the same way.")
st.success("No missing values, " + str(len(data)) + " rows and " + str(data.shape[1]) + " columns.")

st.header("4. New columns")
st.write("We build new columns from the others: the total amount paid back, the total interest in dollars, the yearly payment as a share of income, and the grade as a number.")
st.dataframe(data[["grade", "grade_num", "loan_amnt", "installment", "term_months", "total_payment", "total_interest", "payment_to_income"]].head(15), width="stretch")

st.header("5. Plots of single columns")
fig, axes = plt.subplots(2, 2, figsize=(11, 7))
for ax, col, title in zip(axes.flat, ["loan_amnt", "int_rate", "annual_inc", "dti"], ["Loan amount", "Interest rate", "Annual income", "Debt to income"]):
    x = data[col]
    if col == "annual_inc":
        x = x[x <= 250000]
    sns.histplot(x, bins=40, kde=True, color="#4C72B0", ax=ax)
    ax.set_title(title)
    ax.set_xlabel("")
show(fig)
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.boxplot(data=data, x="grade", y="int_rate", order=GRADES, palette="Blues", ax=ax)
ax.set_xlabel("Grade")
ax.set_ylabel("Interest rate, percent")
show(fig)
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.scatterplot(data=data.sample(4000, random_state=1), x="loan_amnt", y="installment", alpha=0.4, s=15, color="#4C72B0", ax=ax)
ax.set_xlabel("Loan amount, dollars")
ax.set_ylabel("Monthly payment, dollars")
show(fig)
st.write("The interest rate goes up with worse grades, and the loan amount and the monthly payment lie almost on a straight line.")

st.header("6. Comparisons")
default_by_grade = (data.groupby("grade")["is_default"].mean() * 100).round(1)
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.barplot(x=default_by_grade.index, y=default_by_grade.values, palette="Reds", ax=ax)
ax.set_xlabel("Grade")
ax.set_ylabel("Default rate, percent")
show(fig)
default_by_term = (data.groupby("term_months")["is_default"].mean() * 100).round(1)
fig, ax = plt.subplots(figsize=(6, 4.5))
sns.barplot(x=default_by_term.index, y=default_by_term.values, palette="Reds", ax=ax)
ax.set_xlabel("Term, months")
ax.set_ylabel("Default rate, percent")
show(fig)
num_cols = ["loan_amnt", "int_rate", "installment", "annual_inc", "dti", "term_months", "grade_num", "is_default"]
fig, ax = plt.subplots(figsize=(9, 7))
sns.heatmap(data[num_cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0, linewidths=0.5, ax=ax)
show(fig)
st.write("The default rate grows from grade A to grade G, longer loans go bad more often, and the interest rate, the grade and the term have the strongest connection with is_default.")

st.header("7. Hypotheses")

st.subheader("Hypothesis 1: a longer term adds risk even for loans with the same grade")
h1 = (data.groupby(["grade", "term_months"])["is_default"].mean() * 100).round(1).reset_index()
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.barplot(data=h1, x="grade", y="is_default", hue="term_months", palette=["#4C72B0", "#C44E52"], ax=ax)
ax.set_xlabel("Grade")
ax.set_ylabel("Default rate, percent")
ax.legend(title="Term, months")
show(fig)
ct = pd.crosstab(data["term_months"], data["is_default"])
chi2, p, dof, expected = stats.chi2_contingency(ct)
st.write("In every grade the 60 month loans default more than the 36 month ones, and the chi square test gives a very small p value. So the term adds risk on top of the grade.")

st.subheader("Hypothesis 2: a higher debt to income adds risk even for loans with the same grade")
data["dti_group"] = np.where(data["dti"] > data["dti"].median(), "high dti", "low dti")
h2 = (data.groupby(["grade", "dti_group"])["is_default"].mean() * 100).round(1).reset_index()
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.barplot(data=h2, x="grade", y="is_default", hue="dti_group", palette=["#4C72B0", "#C44E52"], ax=ax)
ax.set_xlabel("Grade")
ax.set_ylabel("Default rate, percent")
ax.legend(title="")
show(fig)
paid = data[data["is_default"] == 0]["dti"]
charged = data[data["is_default"] == 1]["dti"]
t, p = stats.ttest_ind(charged, paid, equal_var=False)
st.write("Within each grade the borrowers with a higher debt to income default more, and the average debt to income of charged off loans (" + str(round(charged.mean(), 1)) + ") is higher than of paid loans (" + str(round(paid.mean(), 1)) + ") with a very small p value. So the debt level adds risk on top of the grade.")

st.header("8. Conclusions")
st.write("The grade is the main measure of risk: the default rate goes from about 6 percent for grade A to around 48 percent for grade G. A term of 60 months adds risk on its own, even for loans with the same grade, and a higher debt to income does the same. Loans that ended in default also had higher interest rates, and loans for a small business are the riskiest by purpose.")
st.write("So for an investor the grade is the main signal, but the term and the debt to income of the borrower add useful information on top of it.")
