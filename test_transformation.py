
from engine.ingestion import read_rows
from engine.schema import load_schema_config, infer_schema, merge_schema
from engine.transformation import apply_transformations


path = "data/students.csv"

# Load original records
rows = list(read_rows(path))

# Preserve original data for comparison
original_rows = [dict(row) for row in rows]

# Load schema
config = load_schema_config("config/schema.json")

inferred = infer_schema(read_rows(path))

schema = merge_schema(inferred, config["columns"])


# Simulate user-approved operations
approved_actions = [

    {
        "action": "fill_missing",
        "parameters": {
            "column": "age",
            "strategy": "median",
            "row_indices": [2, 8]
        }
    },

    {
        "action": "replace_invalid_with_missing",
        "parameters": {
            "column": "age",
            "row_indices": [3]
        }
    },

    {
        "action": "cap_values",
        "parameters": {
            "column": "marks",
            "row_indices": [8, 10],
            "lower": 60.25,
            "upper": 106.25
        }
    },

    {
        "action": "remove_rows",
        "parameters": {
            "row_indices": [9]
        }
    }
]


# Apply approved transformations
result = apply_transformations(
    rows,
    approved_actions,
    schema
)


print("ORIGINAL RECORDS:", len(original_rows))
print("CLEANED RECORDS:", len(result["rows"]))

print("\nTRANSFORMATION HISTORY:")
for operation in result["transformation_log"]:
    print(operation)


# Verify original data remains unchanged
assert rows == original_rows

print("\nOriginal dataset preserved successfully!")
