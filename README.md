# MIS 330 Group Project 2

Run the DummyJSON data pipeline from the project root with Python 3.

```sh
python3 -m pip install pandas requests
python3 "Python Scripts/data_collection.py"
python3 "Python Scripts/data_cleansing.py"
python3 "Python Scripts/data_loading.py"
python3 "Python Scripts/data_analysis.py"
```

Collection writes to `raw_data/`, cleansing writes to `clean_data/`, and loading rebuilds the four project tables in `project2.sqlite3`. To analyze the included snapshot, start with the loading step. Analysis prints the results of five SQL queries.

## How cart values are calculated

The analysis sums the discounted values of retained cart line items. In the included snapshot, cleansing kept the first row for each cart and product pair, reducing the line-item count from 800 to 788. The recalculated discounted totals differ from the API-reported totals for 12 of 208 carts. The largest absolute difference is $4,527.49. The query results describe the value of items in the sample carts.
