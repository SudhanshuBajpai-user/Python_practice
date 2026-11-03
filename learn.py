# with open("experiment.txt","r") as file:
#     print(file.readline())
#     print(file.readline().strip())


# import csv

# with open("dummy.csv","r",newline="") as file:
#     reader=csv.DictReader(file)

#     for row in reader:
#         try:
#             age = int(row["age"])
#             print("VALID:", row["name"], age)
#         except (ValueError, TypeError):
#             print("INVALID:", row["name"], row["age"])


# values=["20","","unknown"]
# for value in values:
#     try:
#         print(int (value))
#     except ValueError:
#         print("Onteger :", repr(value))


# def gen_num():
#     yield 10
#     yield 20
#     yield 30

# for num in gen_num():
#     print(num)

import csv 

# def read_csv_rows():
#     with open("dummy.csv","r") as file:
#         yield csv.DictReader(file)

# for row in read_csv_rows():
#     print(row["age"])


# import csv


# def read_csv_rows(path):
#     with open(path,"r") as file:
#             reader=csv.DictReader(file)
#             for row in reader:
#                  yield row
# def validate_rows(row):
#     try:
#         a=int(row['age'])
#         print(row,"[]")
#     except ValueError:
#          print(row,"[Missing Value]")

# for row in read_csv_rows("dummy.csv"):
#     validate_rows(row)

# def validate_schema(path,expected_columns):
#      with open(path,"r") as file:
#         reader=csv.DictReader(file)
#         missing=set(reader.fieldnames)-set(expected_columns)
#         print(missing)
# expected_columns = ["name", "age", "score"]
# validate_schema("dummy.csv", expected_columns)


# import json

# with open("students.json","r") as file:
#     reader=json.load(file)
#     for row in reader:
#         print(row["age"])

# def batched(rows, size):
#     if size < 1:
#         raise ValueError("Batch size must be at least 1")

#     batch = []

#     for row in rows:
#         batch.append(row)

#         if len(batch) == size:
#             yield batch
#             batch = []

#     if batch:
#         yield batch


# rows = (n for n in range(7))

# for batch in batched(rows, 3):
#     print(batch)


# import csv


# # Layer 1: Read CSV records one at a time
# def read_csv_rows(path):
#     with open(path, "r", newline="", encoding="utf-8") as file:
#         reader = csv.DictReader(file)

#         for row in reader:
#             yield row


# # Layer 2: Group records into batches
# def batched(rows, size):
#     if size < 1:
#         raise ValueError("Batch size must be at least 1")

#     batch = []

#     for row in rows:
#         batch.append(row)

#         if len(batch) == size:
#             yield batch
#             batch = []

#     # Emit any remaining records
#     if batch:
#         yield batch


# # Layer 3: Run the pipeline and display results
# def run_pipeline(path, batch_size=3):
#     for batch_number, batch in enumerate(
#         batched(read_csv_rows(path), batch_size),
#         start=1
#     ):
#         print(f"\nBatch {batch_number} | Records: {len(batch)}")

#         for row in batch:
#             print(row)


# if __name__ == "__main__":
#     run_pipeline("dummy.csv", batch_size=3)


# def validate_row(row):
#     errors = []

#     try:
#         age = row.get("age")

#         if age is None or str(age).strip() == "":
#             errors.append('Missing Age')
#             return errors
#         a=int(row.get("age"))
#     except ValueError:
#         errors.append('Invalid Integer')
#         return errors
#     return errors

# test_records = [
#     {"name": "Rahul", "age": "20"},
#     {"name": "Priya", "age": ""},
#     {"name": "Aman", "age": "unknown"},
#     {"name": "Meera", "age": " 23 "}
# ]

# for row in test_records:
#     print(row["name"], validate_row(row))

# def process_batch(batch):
#     valid_records = []
#     invalid_records = []

#     # Iterate through the batch
#     for row in batch:
#         error=validate_row(row)
#         if error==[]:
#             valid_records.append(row)
#         else:
#             invalid_records.append(row)
#     # Call validate_row(row)
#     # Separate valid and invalid records

#     return valid_records, invalid_records

# marks = np.array([75, 80, 82, 78, 85, 79, 150])

# q1 = np.percentile(marks, 25)
# q3 = np.percentile(marks, 75)

# iqr = q3 - q1

# lower = q1 - 1.5 * iqr
# upper = q3 + 1.5 * iqr

# outliers = marks[(marks < lower) | (marks > upper)]

# print("Q1:", q1)
# print("Q3:", q3)
# print("Outliers:", outliers)


import numpy as np
import pandas as pd

df = pd.DataFrame({
    "name": ["Rahul", "Priya", "Aman", "Neha", "Karan", "Meera"],
    "age": [20, 21, 19, 22, 20, 75],
    "marks": [75, 80, 82, 78, 85, 150]
})

def detect_outliers(df, columns):
    for col in columns:
        arr=df[col]
        q1=np.percentile(col,25)
        q3=np.percentile(col,75)
        iqr=q3-q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = arr[(arr < lower) | (arr > upper)]
        print(col,outliers)

detect_outliers(df, ["age", "marks"])