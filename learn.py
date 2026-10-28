# with open("experiment.txt","r") as file:
#     print(file.readline())
#     print(file.readline().strip())

import csv

with open("dummy.csv","r",newline="") as file:
    reader=csv.DictReader(file)

    for row in reader:
        try:
            age = int(row["age"])
            print("VALID:", row["name"], age)
        except (ValueError, TypeError):
            print("INVALID:", row["name"], row["age"])

# values=["20","","unknown"]
# for value in values:
#     try:
#         print(int (value))
#     except ValueError:
#         print("Onteger :", repr(value))