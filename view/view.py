

def show_statistics(transactions, categories, period):

    statistics = {}
    sum = 0
    a = 0
    for category in categories:
        category_id = category.category_id
        for t_item in transactions:
            if t_item.category == category_id:
                sum += t_item.amount
        if sum==0:
            continue
        statistics[f'{category_id}'] = sum

        print("--------------------------------------------------------------------------")
        print(f"{period.get('start')}-{period.get('end')} in {category.category_name} you had spent {sum} CZK")

        sum = 0
    print("--------------------------------------------------------------------------")