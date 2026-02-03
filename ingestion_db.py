import pandas as pd
import os
from sqlalchemy import create_engine
import time

import logging
logger = logging.getLogger(__name__)

engine = create_engine('sqlite:///inventory.db')

def ingest_db(df, table_name, engine):
    '''This function will ingest dataframe into database'''
    df.to_sql(table_name, con = engine, if_exists = 'replace', index = False)

def load_raw_data():
    '''This function will load csv file into dataframe and ingest into db'''
    start = time.time()
    for file in os.listdir('data'):
        if '.csv' in file:
            df = pd.read_csv('data/' +file)
            logging.info(f'---ingesting file {file} in db')
            ingest_db(df,file[:-4],engine)
    end = time.time()
    total_time = (end-start)/60
    logging.info('------ingesting complete--------')
    logging.info(f'\n Total time taken : {total_time} minutes')\

if __name__ == '__main__':
    load_raw_data()
    
