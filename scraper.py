import requests 
import json
from dataclasses import dataclass
from typing import Tuple
from bs4 import BeautifulSoup
import pandas as pd
from itertools import groupby


@dataclass
class Config:
    start_url: str
    num_of_features: int

@dataclass 
class Page:
    url: str
    content: bytes 
    status_code: int
    response_url: str

def fetch_page(base_url: str, page_number: int) -> Page:
    url = f'{base_url}page{page_number}.html'
    result = requests.get(url)
    page = Page(url, result.content, result.status_code, result.url)
    return page

def parse_page(page: Page, include_header: bool):
    html = page.content.decode("utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")
    records = []

    form = soup.select_one("form#filter_frm")
    if not form:
        return []

    
    tables = form.find_all("table")
    table_of_products = None
    try:
        table_of_products = tables[2] 
    except IndexError:
        print("No products table is found in the html")
        return []    
    
    records = []
    for i, tr in enumerate(table_of_products.find_all("tr")):
        if i == 0 and not include_header:
            continue 

        td_rows = tr.find_all("td")
        
        # Only extract specified amount of rows (dirty hack only for BMW cars, TODO universal solution for all products)
        td_rows = td_rows[-5:]
        cells = [" ".join(td.stripped_strings) for td in td_rows]
        records += [cells]

    return records

def get_config() -> Config:
    with open('config.json') as f:
        config = json.load(f)
    start_url = config['start_url']
    num_of_features = config['num_of_features']
    c = Config(start_url=start_url, num_of_features=num_of_features)
    return c

def records_to_dataframe(records: list, header: list) -> pd.DataFrame:
    # TODO maybe do some checks or smth
    df = pd.DataFrame(records, columns=header)
    return df

def main():
    config = get_config()
    header = []
    records = []

    # Set limit in case of error
    for page_number in range(1,100):
        print(f"Fetching page {page_number}... ", end='')
        page = fetch_page(config.start_url, page_number)
        print(f"{page.status_code}")

        # Redirected to the start - break
        if page.response_url == config.start_url:
            print("Finished scraping")
            break

        include_header = True if page_number == 1 else False 

        records += parse_page(page, include_header)
        if include_header:
            header = records[0]
            records.pop(0)

    products_df = records_to_dataframe(records, header)
    products_df.to_csv("data/products.csv", index=False)
        

if __name__ == "__main__":
    main()