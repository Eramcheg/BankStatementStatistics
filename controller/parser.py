from datetime import datetime


def identify_merchant(m_message, merchants):
    message = m_message.casefold()

    for merchant, m_attributes in merchants.items():
        for keyword in m_attributes.get('alias'):
            if keyword.casefold() in message:
                return merchant
    return "Other"


def identify_transfer_category(name, amount, direction, date, rules):
    name = name.strip().casefold()
    t_date = date

    for rule in rules.get(direction, []):
        names = {n.strip().casefold() for n in rule["names"]}
        date_from = datetime.strptime(rule.get("date_from", "1000-01-01"), "%Y-%m-%d").date()
        date_to = datetime.strptime(rule.get("dates_to", "3000-01-01"), "%Y-%m-%d").date()
        if date_from >= t_date >= date_to:
            continue
        if name not in names:
            continue
        if amount <= rule.get("min_amount", float("-inf")) or amount > rule.get("max_amount", float("inf")):
            continue
        return rule.get("category", "Other")
    return "incoming_payment" if direction == "incoming"  else "outgoing_payment"


