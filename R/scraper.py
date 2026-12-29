from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import pandas as pd
from bs4 import BeautifulSoup
import lxml
from io import StringIO
import os

chrome_options = Options()
options = [
  "--headless",
  "--disable-gpu",
  "--window-size=1920,1200",
  "--ignore-certificate-errors",
  "--disable-extensions",
  "--no-sandbox",
  "--disable-dev-shm-usage"
]
for option in options:
  chrome_options.add_argument(option)

driver = webdriver.Chrome(service=Service(), options=chrome_options)

# Run this in a loop until the table loads because sometimes it doesn't
not_empty = False
i = 0

while not_empty == False:
  # Navigate to the URL
  url = 'https://www.asx.com.au/markets/trade-our-derivatives-market/derivatives-market-prices/short-term-derivatives'
  driver.get(url)

  # Extract the page source
  pg_source = driver.page_source
  
  # Parse the HTML using BeautifulSoup
  soup = BeautifulSoup(pg_source, 'html.parser')
  
  # Find the table containing the data
  table = soup.find('table')
  
  i += 1
  print("Iteration", i)
  print(type(table).__name__)
  
  cr_futures = pd.DataFrame()
  
  if type(table).__name__ != "NoneType":
    # Read the table data into a pandas DataFrame
    cr_futures = pd.read_html(StringIO(str(table)))[0]
  
  # Terminate the loop if we get a table with data in it
  if cr_futures.index.size > 0:
    not_empty = True
    
  # Terminate the loop if it runs too many times
  if i > 100:
    not_empty = True

driver.quit()

# Keep only useful columns
cr_futures = cr_futures[['Expiry date', 'Previous settlement']]

# Rename columns
cr_futures = cr_futures.rename(columns={'Expiry date': 'date', 'Previous settlement': 'rate_date'})

## Clean up the data

# Extract cash rate numeric
cr_futures['cash_rate'] = cr_futures['rate_date'].str.replace(r'^(.*)As of \d+/\d+/\d+', r'\1', regex=True).str.strip()

# Extract data scrape date
cr_futures['scrape_date'] = cr_futures['rate_date'].str.replace(r'^[\d\. ]+ As of (\d{2}/\d{2}/\d{2})', r'\1', regex=True)

# Convert month/year to full date format
cr_futures['date'] = pd.to_datetime(cr_futures['date'].apply(lambda x: f"01 {x}"), format="%d %b %y")

# Drop NA rows and convert columns to appropriate types
cr_futures['cash_rate'] = 100 - pd.to_numeric(cr_futures['cash_rate'], errors = "coerce")
cr_futures['cash_rate'] = cr_futures['cash_rate'].round(2)
cr_futures = cr_futures[cr_futures['cash_rate'].notna()]
cr_futures['scrape_date'] = pd.to_datetime(cr_futures['scrape_date'], format="%d/%m/%y")
cr_futures.drop(columns='rate_date', inplace = True)

## Save to file

# Name by settlement date so repeat runs on one day can't overwrite an earlier
# settlement. The prefix differs from the older scraped_cash_rate_* files, which
# are named by run date and would otherwise clash.
settlement_date = cr_futures['scrape_date'].max().strftime('%Y-%m-%d')

# Create file paths
daily_data_path = os.path.join("daily-data", f"settlement_cash_rate_{settlement_date}.csv")
latest_data_path = os.path.join("latest-data", "scraped_cash_rate_latest.csv")

# Write the DataFrame to CSV files
cr_futures.to_csv(daily_data_path, index=False)
cr_futures.to_csv(latest_data_path, index=False)
