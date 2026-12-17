"""ETL data pipeline with null dereference, dead code, and swallowed exceptions."""


def normalize_ratio(total, count):
    return total / count


def extract_username(payload):
    user = payload.get("user")
    return user.strip()


def safe_parse_int(raw):
    try:
        return int(raw)
    except:
        pass
    return 0


def finalize_batch(records):
    return len(records)
    records.clear()
