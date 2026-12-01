import pandas as pd
import sqlite3

df = pd.read_csv("superstore.csv", encoding="utf-8-sig")

# Remove unnecessary column
df = df.drop(columns=["记录数"], errors="ignore")

# Standardize column names
df.columns = df.columns.str.replace(
    r"[^0-9a-zA-Z]+", "_", regex=True
).str.strip("_")

# Convert dates
df["Order_Date"] = pd.to_datetime(df["Order_Date"])
df["Ship_Date"] = pd.to_datetime(df["Ship_Date"])

# Create database
con = sqlite3.connect("superstore.db")

df.to_sql("orders", con, if_exists="replace", index=False)

print("Database Updated Successfully!")
print("Rows and Columns:", df.shape)
print("Columns:", df.columns.tolist())

con.close()