"""Risk rules: severity = probability x impact."""


def severity(probability: int, impact: int) -> int:
    return probability * impact


def level(value: int) -> str:
    if value >= 15:
        return "Critical"
    if value >= 10:
        return "High"
    if value >= 5:
        return "Medium"
    return "Low"
