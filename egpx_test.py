import pandas as pd
import numpy as np
from ezgpx import GPX
import os
from geopy.geocoders import Nominatim
from geopy.point import Point
from audax_lib import Feature, Route
import traceback
import warnings
#warnings.filterwarnings("error")
warnings.simplefilter("error")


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
    try : 
        gpx = GPX(filepath, 'r')
    except Exception:
        print(f"Skipping : File '{filepath}' missing or invalid")
        return None
    
    route = Route.create(name)
    #print(route.VAM)

    # Do stuff with GPX object
    #gpx.remove_gps_errors()
    #gpx.remove_time()
    # Convert to Pandas Dataframe
    try : 
        df = gpx.to_dataframe(["lat", "lon", "ele", "distance_from_start"])
    except Exception as err:
        if err.__str__ == "WARNING:root:No time element in GPX file.":
            pass
        else:
            print(f"Skipping : File '{filepath}' conversion to df Pandas failed")
            #print(traceback.format_exc())
            return None
    

    df['len'] = haversine(df['lat'].shift(), df['lon'].shift(), df['lat'], df['lon'])
    df['dist'] = df['len'].cumsum()
    df.drop(labels=['time'], axis=1, errors='ignore', inplace=True)
    #df['time'] = pd.to_datetime(df['time'], format='mixed')#%Y-%m-%d %H:%M:%S.%f%Z')
    #df['dur'] = pd.to_timedelta(df['time'] - df['time'].shift(), "s")
    #df['elapsed'] = df['dur'].cumsum()

    #df['climb'] = df['ele']- df['ele'].shift()
    #df['grad'] = 100 * df['climb'] / df['dist']
    if 'ele' in df.columns:
        df['grad'] = 100 * (df['ele']- df['ele'].shift()) / df['len']
    else:
        df['ele'] = 0
        df['grad'] = 0
        print(f"Skipping : File '{filepath}' elevation data missing")
        return None
    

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
    route.add_feature({"type":"start", "dist":0.0})

    if len(groups):
        groups['name'] = np.vectorize(reverse_geocoding)(groups['mid_lat'], groups['mid_lon'])
        groups = groups.round(decimals=1)

        
        rows = groups.to_dict(orient='records')
        for row in rows:
            #print(row)
            row["type"] = "climb"
            route.add_feature(row)
            #exit()
    route.add_feature({"type":"end", "dist":df['dist'].max()})


directory = 'routes'
 
# iterate over files in
# that directory
for filename in os.listdir(directory):
    f = os.path.join(directory, filename)
    # checking if it is a file
    if os.path.isfile(f):
        create_route_from_gpx(f)
