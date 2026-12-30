from decimal import Decimal

from model.db_models import Transaction, Category


def show_statistics(transactions: list[Transaction], categories: list[Category], period):

    statistics = {}
    sum:Decimal = Decimal("0")

    for category in categories:
        category_id = category.category_id
        for transaction in transactions:
            if transaction.category_id == category_id:
                sum += transaction.amount
        if sum == 0:
            continue
        statistics[f'{category_id}'] = sum

        print("--------------------------------------------------------------------------")
        print(f"{period.get('start')}-{period.get('end')} in {category.category_name} you had spent {sum} CZK")

        sum = 0
    print("--------------------------------------------------------------------------")