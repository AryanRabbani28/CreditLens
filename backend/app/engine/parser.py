def _delta(row: dict) -> int:
    sign = 1 if row["direction"] == "in" else -1
    return sign * row["amount_paisa"] + row["fee_paisa"]


def balance_flags(rows: list[dict]) -> set[int]:
    """Indexes of rows whose printed balance does not follow from the rows before it."""
    # ponytail: row 0 has no opening balance to check against; a misprint there and a jump at
    # row 1 look the same (we flag row 0). Cross-check with the Overview totals in the full parser.
    # The forward scan is O(n^2) in the worst case, fine for statement sizes.
    flags: set[int] = set()
    n = len(rows)
    trusted = rows[0]["balance_paisa"] if rows else 0  # bKash prints no opening balance
    i = 1
    while i < n:
        printed = rows[i]["balance_paisa"]
        exp = trusted + _delta(rows[i])
        if printed == exp:
            trusted = printed
            i += 1
            continue
        k = i + 1
        while k < n:
            exp += _delta(rows[k])
            if rows[k]["balance_paisa"] == exp:
                break
            k += 1
        if k < n:  # chain resumes at k: rows i..k-1 are misprints
            flags.update(range(i, k))
            trusted, i = rows[k]["balance_paisa"], k + 1
        else:  # a real jump (or the last row)
            flags.add(0 if i == 1 else i)
            trusted, i = printed, i + 1
    return flags
