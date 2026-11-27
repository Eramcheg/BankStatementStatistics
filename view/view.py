

def show_statistics(transactions, merchants, period):
    unique_categories = sorted(list(set(map(lambda merchant:  merchant.get('category'), merchants.values()))))
    statistics = {}
    sum = 0
    for category in unique_categories:
        for t_item in transactions:
            if t_item.category == category:
                sum += t_item.amount
        statistics[category] = sum
        print("--------------------------------------------------------------------------")
        print(f"{period.get('start')}-{period.get('end')} in category {category} you had spent {sum} CZK")
        sum = 0
    print("--------------------------------------------------------------------------")
