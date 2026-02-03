import sys
!{sys.executable} -m pip install ingestion_db
import sqlite3
import logging
import pandas as pd
from ingestion_db import ingest_db

logging.basicConfig(
    filename = "logs/get_vendor_log.log",
    level = logging.DEBUG,
    format = "%(asctime)s - %(levelname)s - %(message)s",
    filemode = "a"
)

def create_vendor_summary(conn):
    '''this function will aggregate data from multiple tables and adds the new feature columns'''
    vendor_sales_summary = pd.read_sql_query("""With freight_summary as (select VendorNumber,SUM(Freight) as Freight_cost from vendor_invoice
                                    Group By VendorNumber),
                                    purchase_summary as (select p.VendorNumber,
                                        p.VendorName,
                                        p.Brand,
                                        p.PurchasePrice,
                                        p.Description,
                                        pp.Volume,
                                        pp.price as actualprice,
                                        SUM(Quantity) as TotalPurchaseQuantity,
                                        SUM(Dollars) as TotalPurchaseDollars
                                        From Purchases p
                                        JOIN purchase_prices as pp
                                        ON p.Brand = pp.Brand
                                        where p.PurchasePrice>0
                                        Group By p.VendorNumber,p.VendorName,p.Brand),
                                    sales_summary as (Select VendorNo,
                                     Brand,
                                     SUM(SalesDollars) as TotalSalesDollars,
                                     SUM(SalesPrice) as TotalSalesPrice,
                                     SUM(SalesQuantity) as TotalSalesQuantity,
                                     SUM(ExciseTax) as TotalExciseTax
                                     FROM Sales
                                     Group By VendorNo,Brand)
                                    select 
                                      ps.VendorNumber,
                                      ps.VendorName,
                                      ps.Brand,
                                      ps.Description,
                                      ps.PurchasePrice,
                                      ps.actualprice,
                                      ps.volume,
                                      ps.TotalPurchaseQuantity,
                                      ps.TotalPurchaseDollars,
                                      ss.TotalSalesQuantity,
                                      ss.TotalSalesDollars,
                                      ss.TotalSalesPrice,
                                      ss.TotalExciseTax,
                                      fs.Freight_cost
                                    From purchase_summary ps
                                    Left join sales_summary ss
                                        on ps.VendorNumber = ss.VendorNo
                                        AND ps.Brand = ss.Brand
                                    Left join freight_summary fs
                                        on ps.VendorNumber = fs.VendorNumber
                                    Order By ps.TotalPurchaseDollars DESC""",conn)
    return vendor_sales_summary

def clean_data(df):
    '''this function will clean the data'''
    #changing the datatype of volume from object to float64
    df['Volume'] = df['Volume'].astype('float')
    
     #filling missing value with 0
    df.fillna(0, inplace = True)
    
    #removing white spaces from categorical columns
    df['VendorName']=df['VendorName'].str.strip()
    df['Description']=df['Description'].str.strip()

    #adding the new columns for the better analysis
    vendor_sales_summary['Grossprofit'] = vendor_sales_summary['TotalSalesDollars'] - vendor_sales_summary['TotalPurchaseDollars']
    vendor_sales_summary['Profitmargin'] = (vendor_sales_summary['Grossprofit']/vendor_sales_summary['TotalSalesDollars'])*100
    vendor_sales_summary['Stockturnover'] = vendor_sales_summary['TotalSalesQuantity']/vendor_sales_summary['TotalPurchaseQuantity']
    vendor_sales_summary['SalestoPurchaseRatio'] = vendor_sales_summary['TotalSalesDollars']/vendor_sales_summary['TotalPurchaseDollars']

    return df

if __name__ == '__main__':
    #creating database connection
    conn = sqlite3.connect('inventory.db')
    
    logging.info("Creating Vendor Summary table......")
    summary_df = create_vendor_summary(conn)
    logging.info(summary_df.head())

    logging.info("Cleaning the data......")
    clean_df = clean_data(summary_df)
    logging.info(clean_df.head())

    logging.info("Ingestion data......")
    ingest_db(clean_df,'vendor_sales_summary',conn)
    logging.info('Completed')
    