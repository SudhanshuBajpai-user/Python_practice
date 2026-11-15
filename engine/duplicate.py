
class DuplicateDetector:

    def __init__(self, duplicate_keys):

        if not duplicate_keys:
            raise ValueError("Duplicate keys cannot be empty")

        self.duplicate_keys = tuple(duplicate_keys)

        self.seen_records = set()

        self.duplicate_count = 0
        self.skipped_count = 0

    # Normalize values before comparison
    def normalize_value(self, value):

        if value is None:
            return None

        value = str(value).strip()

        if value == "":
            return None

        return value.casefold()

    # Generate comparison key
    def get_duplicate_key(self, row):

        values = []

        for column in self.duplicate_keys:

            if column not in row:
                return None

            value = self.normalize_value(row[column])

            if value is None:
                return None

            values.append(value)

        return tuple(values)

    # Check whether record is duplicate
    def check(self, row):

        duplicate_key = self.get_duplicate_key(row)

        # Skip records with missing duplicate fields
        if duplicate_key is None:
            self.skipped_count += 1
            return False

        if duplicate_key in self.seen_records:

            self.duplicate_count += 1
            return True

        self.seen_records.add(duplicate_key)

        return False

    # Return duplicate statistics
    def get_statistics(self):

        return {
            "duplicate_count": self.duplicate_count,
            "unique_records": len(self.seen_records),
            "skipped_records": self.skipped_count
        }
