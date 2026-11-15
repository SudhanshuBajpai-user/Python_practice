
def batched(rows, size):
    """
    Divide an iterable of records into batches.
    """

    if not isinstance(size, int) or isinstance(size, bool):
        raise TypeError("Batch size must be an integer")

    if size < 1:
        raise ValueError("Batch size must be at least 1")

    batch = []

    for row in rows:

        batch.append(row)

        if len(batch) == size:
            yield batch
            batch = []

    # Handle remaining records
    if batch:
        yield batch
