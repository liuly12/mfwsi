# -*- coding: utf-8 -*-
"""
Created on Mon Oct  2 19:59:00 2023

@author: leyan
"""

import requests
import json
import pandas as pd
import geopandas as gpd
from tqdm import tqdm
import os
from shapely.geometry import Point

data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
# %%
# read and select monitoring stations
response_API = requests.get("http://environment.data.gov.uk//hydrology/landing/id/open/stations?from=2000-01-01&to=2016-01-01&observedProperty=groundwaterLevel&_limit=100000")
data = response_API.text
parse_json = json.loads(data)
# extract the easting and northing into a dataframe
stations_loc = []
for station_info in parse_json['items']:
    stations_loc.append([station_info['@id'],
                        station_info['easting'],
                        station_info['northing']]
                        )
stations_loc = pd.DataFrame(stations_loc, columns = ['@id', 'easting', 'northing'])
# converting to geodataframes
geometry = [Point(xy) for xy in zip(stations_loc.easting, stations_loc.northing)]
stations_loc = stations_loc.drop(['easting', 'northing'], axis=1)
stations_loc = gpd.GeoDataFrame(stations_loc, crs="EPSG:27700", geometry=geometry)
# save as geojson
#stations_loc.to_file("borehole_locations.geojson", driver = 'GeoJSON')
# map with catchment boundaries
cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson"))
cb = cb.set_crs(27700, allow_override=True)
cb = cb[['wfdid', 'geometry']]
merged = cb.sjoin(stations_loc)[['index_right', 'wfdid', '@id']].set_index('index_right')
# read and download
for wfdid in tqdm(merged['wfdid'].unique()):
    idxs = merged.groupby('wfdid').get_group(wfdid)['@id']
    # # remove a corner station at 1823
    # idxs = idxs[idxs != 'http://environment.data.gov.uk/hydrology/id/stations/6aead97c-0040-4e31-889d-01f628faf990']
    # #
    df = []
    for idx in idxs:
        # select the item with the id
        for item in parse_json['items']:
            if item['@id'] == idx:
                break
        measures = item['measures'] # a list
        measures = [measure for measure in measures if 'period' not in measure.keys()]
        if len(measures) > 1:
            print('Warning: measures at '+idx+' have more than 1 record after filtering - please do a manual check')
        elif len(measures) == 0:
            # subdaily is the only available data series - use this one
            measures = item['measures']
        measure = measures[0] # a dict
        url = measure['@id'] + '/readings.csv'
        df_ = pd.read_csv(url)[['date', 'value']]
        df_ = df_.groupby(pd.PeriodIndex(df_['date'], freq="M"))['value'].mean()
        df.append(df_)
    df = pd.concat(df, axis = 1)
    df.columns = idxs
    df = df.sort_index()
    df.to_csv(wfdid+'.csv', index = True)
