import pandas as pd

df = pd.read_csv("superstore.csv", encoding="utf-8-sig")

print("Total Rows and Columns:", df.shape)

print("\nMissing Values:")
print(df.isnull().sum())

print("\nTotal Missing Values:")
print(df.isnull().sum().sum())
print("\nTotal Duplicate Rows:")
print(df.duplicated().sum())
print("\nUnique Values in Each Column:")
print(df.nunique())
print("\nOrder Date Samples:")
print(df["Order.Date"].unique()[:10])

print("\nShip Date Samples:")
print(df["Ship.Date"].unique()[:10])

print("\nInvalid Values Check:")

print("Negative Sales:", (df["Sales"] < 0).sum())
print("Negative Quantity:", (df["Quantity"] < 0).sum())
print("Negative Discount:", (df["Discount"] < 0).sum())
print("Negative Shipping Cost:", (df["Shipping.Cost"] < 0).sum())

print("Invalid Order Dates:", pd.to_datetime(df["Order.Date"], errors="coerce").isna().sum())
print("Invalid Ship Dates:", pd.to_datetime(df["Ship.Date"], errors="coerce").isna().sum())

print("\nStatistical Summary:")
print(df[["Sales", "Profit", "Quantity", "Discount", "Shipping.Cost"]].describe())

print("\nOutlier Detection:")

for col in ["Sales", "Profit", "Quantity", "Discount", "Shipping.Cost"]:
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1

    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    outliers = df[(df[col] < lower) | (df[col] > upper)]

    print(f"{col}: {len(outliers)} outliers")

print("\nDate Range:")

print("First Order Date:", pd.to_datetime(df["Order.Date"]).min())
print("Last Order Date:", pd.to_datetime(df["Order.Date"]).max())

print("First Ship Date:", pd.to_datetime(df["Ship.Date"]).min())
print("Last Ship Date:", pd.to_datetime(df["Ship.Date"]).max())