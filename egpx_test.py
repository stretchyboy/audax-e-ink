import pandas as pd
import numpy as np
from ezgpx import GPX
import os
from geopy.geocoders import Nominatim
from geopy.point import Point
from audax_lib import Feature, Route

geolocator = Nominatim(user_agent="test")

def reverse_geocoding(lat, lon):
    try:
        location = geolocator.reverse(Point(lat, lon))
        return location.raw['display_name'][:30]
    except:
        return None

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points
    on the earth (specified in decimal degrees)
    """
    # Convert latitude and longitude from degrees to radians
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])

    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    r = 6371000  # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def create_route_from_gpx(filepath):
    basepath = os.path.basename(filepath)
    root_ext_pair = os.path.splitext(basepath)
    name = root_ext_pair[0].replace("_"," ")

    #print(name)
    # Parse GPX file
    gpx = GPX(filepath, 'r')

    route = Route.create(name)
    #print(route.VAM)

    # Do stuff with GPX object

    # Convert to Pandas Dataframe
    df = gpx.to_dataframe()

    df['len'] = haversine(df['lat'].shift(), df['lon'].shift(), df['lat'], df['lon'])
    df['dist'] = df['len'].cumsum()
    df.drop(labels=['time'], axis=1, inplace=True)
    #df['time'] = pd.to_datetime(df['time'], format='mixed')#%Y-%m-%d %H:%M:%S.%f%Z')
    #df['dur'] = pd.to_timedelta(df['time'] - df['time'].shift(), "s")
    #df['elapsed'] = df['dur'].cumsum()

    #df['climb'] = df['ele']- df['ele'].shift()
    #df['grad'] = 100 * df['climb'] / df['dist']
    df['grad'] = 100 * (df['ele']- df['ele'].shift()) / df['len']

    #df['climbing'] = df['climb'] > 0.5
    #df["group"] = pd.cut(df['grad'], [-100, -0.5, 0.5, 100], right=False, labels=["Down", "Flat", "Up"])
    df['id'] = (df['ele'].diff() < 0).cumsum()
    df.fillna(0, inplace=True)
    #df['dur'] = df['time'] - df['time'].shift()

    # https://medium.com/@bmxallemand/how-to-read-visualize-modify-and-save-gpx-files-with-python-12f53c24a215

    groups = df.groupby('id').agg(
        dist_start=('dist', "min"),
        dist_end=('dist', "max"),
        elevation_start=('ele', "min"),
        elevation_end=('ele', "max"),
        gradient_max=('grad', "max"),
        count = ("id","count"),
        mid_lat = ("lat","median"),
        mid_lon = ("lon","median")
    )
        
    '''
    start_lat = ("lat","first"),
    start_lon = ("lon","first"),
    end_lat = ("lat","last"),
    end_lon = ("lon","last")
    '''

    groups.fillna(0, inplace=True)
    groups = groups[groups['count'] > 1] 

    groups['gradient_mean'] = (100 * (groups["elevation_end"]- groups["elevation_start"]) / (groups['dist_end'] - groups['dist_start'])).astype(int)

    groups['score'] = ((groups['dist_end'] - groups['dist_start']) * groups['gradient_mean']).astype(int)
    #groups = groups[groups['gradient_mean'] > 2  groups['gradient_max'] > 5] 
    #groups = groups[(groups['gradient_mean'] > 3) | (groups['gradient_max'] > 5)] 
    groups = groups[(groups['score'] > 8000) | (groups['gradient_max'] > 6)] 
    groups = groups[(groups['score'] > 6500)] 

    groups["cat"] = pd.cut(groups['score'], [0, 8000, 16000, 32000, 64000, 80000, 1000000], right=True, labels=["-","4", "3", "2", "1", "HC"])

    #groups['start_name'] = np.vectorize(reverse_geocoding)(groups['start_lat'], groups['start_lon'])
    #groups['end_name'] = np.vectorize(reverse_geocoding)(groups['end_lat'], groups['end_lon'])
    groups['name'] = np.vectorize(reverse_geocoding)(groups['mid_lat'], groups['mid_lon'])

    groups = groups.round(decimals=1)

    #print(groups)
    route.add_feature({"type":"start", "dist":0.0})

    rows = groups.to_dict(orient='records')
    for row in rows:
        #print(row)
        row["type"] = "climb"
        route.add_feature(row)
        #exit()
    route.add_feature({"type":"end", "dist":df['dist'].max()})

create_route_from_gpx('routes/NEW_North by North West 200k Part 1 2024.gpx')
create_route_from_gpx('routes/North by North West 200 Part 2 - 2024.gpx')
