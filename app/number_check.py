import re

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
LIST_MARKER = re.compile(r"^\s*\d+[.)]\s", re.MULTILINE)
UNITS = {
    "k": 1e3,
    "thousand": 1e3,
    "ribu": 1e3,
    "m": 1e6,
    "million": 1e6,
    "juta": 1e6,
}
UNIT = re.compile(r"\s?(k|m|thousand|million|ribu|juta)\b", re.IGNORECASE)


def read_number(text):
    readings = {text.replace(",", ""), text.replace(".", "").replace(",", ".")}
    values = set()
    for reading in readings:
        if reading.count(".") <= 1:
            decimals = len(reading.partition(".")[2])
            values.add((float(reading), decimals))
    return values


def collect_numbers(value):
    if isinstance(value, dict):
        return set().union(*(collect_numbers(item) for item in value.values()))
    if isinstance(value, (list, tuple)):
        return {float(len(value))}.union(*(collect_numbers(item) for item in value))
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {abs(float(value))}
    return {number for match in NUMBER.findall(str(value)) for number, _ in read_number(match)}


def read_amounts(text):
    for match in NUMBER.finditer(text):
        unit = UNIT.match(text, match.end())
        scales = [UNITS[unit.group(1).lower()] if unit else 1]
        if text[match.end() :].lstrip().startswith("%"):
            scales.append(0.01)
        readings = [
            (value * scale, 0.5 * scale * 10**-decimals + 1e-6)
            for value, decimals in read_number(match.group())
            for scale in scales
        ]
        yield match.group() + (unit.group() if unit else ""), readings


def find_unsupported_numbers(answer, sources):
    known = collect_numbers(sources)
    return [
        label
        for label, readings in read_amounts(LIST_MARKER.sub("", answer))
        if not any(abs(number - value) <= margin for value, margin in readings for number in known)
    ]


def states_number(answer, expected):
    return any(
        abs(expected - value) <= min(margin, abs(expected) * 0.01)
        for _, readings in read_amounts(answer)
        for value, margin in readings
    )
