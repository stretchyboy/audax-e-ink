import gc
import os
import time
import math
import micropydatabase
try :
    db_object = micropydatabase.Database.create("audax_db")
except Exception:
    db_object = micropydatabase.Database.open("audax_db")

TESTDATA = False

try:
    #"routes":[ { "name" : "Canterbury Day 1", "length" : 207, "speeds": { "min": 14.3, "target": 16, 
    db_object.create_table("routes", {
            "name":			str,  
            "min_speed":	float,
            "target_speed":	float,
            "max_speed":	float,
            "vam": int,
            "current": int,
            "displaying": int

    })
except Exception:
    pass

try:
    routes_table = db_object.open_table("routes")
    if TESTDATA:
      routes_table.update_or_insert_multi([    
          { "name" : "Canterbury Day 1"},
          { "name" : "Canterbury Day 2"}
      ])
except Exception:
    pass

try:
    db_object.create_table("features", {
            "route":			str,
            "type":				str,
            "name":				str,
            "description":		str,
            "meal":             bool,
            "dist": 		    float, 
            "dist_start": 		float, 
            "dist_end":			float,
            "elevation_start":	int,
            "elevation_end":    int,
            "gradient_max":     int,
            "time":             int,
            "cat":				str,
    })
except Exception:
    pass
    
features_table = db_object.open_table("features")

if TESTDATA:
  features_table.update_or_insert_multi([
      { "route":"Canterbury Day 1", "type": "start", "name":"JCT 600" },
      { "route":"Canterbury Day 1", "type": "climb", "name":"Killamarsh", "dist_start": 15.0, "dist_end": 16.0, "elevation_start": 100, "elevation_end": 200 },
      { "route":"Canterbury Day 1", "type": "climb", "name":"Bolsover", "dist_start": 31.0, "dist_end": 32.0, "elevation_start": 100, "elevation_end": 150, "gradient_max":0 },
      { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Gunthorpe", "dist_start": 63.0, "dist_end": 64.0 },
      { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Bingham", "dist_start": 79.0, "dist_end": 80.0, "description": "Eat?", "meal":True },
      { "route":"Canterbury Day 1", "type": "climb", "name":"Harby to Eastwell", "dist_start": 92.0, "dist_end": 96.5, "elevation_start": 37, "elevation_end": 125, "gradient_max":0 },
      { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Stamford", "dist_start": 138.0, "dist_end": 140.0, "description": "On the plan" },
      { "route":"Canterbury Day 1", "type": "end", "name":"6 Sheepwash Way", "description": "Claire & Steve", "dist":160.0 },
      { "route":"Canterbury Day 2", "type": "start", "name":"6 Sheepwash Way", "description":"Start here" },
      { "route":"Canterbury Day 2", "type": "climb", "name":"Ickleton", "dist_start": 31.5, "dist_end": 35.20, "elevation_start": 42, "elevation_end": 112, "gradient_max":0 },
      { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Chelmsford", "dist_start": 85.0, "dist_end": 86.0, "meal":True, "description": "Eat and get something for ferry" },
      { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Tilbury", "dist_start": 128.0, "dist_end": 128.75, "description": "Ferry / serious snack" },
      { "route":"Canterbury Day 2", "type": "info", "name":"JCT 600", "dist": 10.0, "description": "The question?",  },
      { "route":"Canterbury Day 2", "type": "end", "name":"Canterbury", "description": "Hotel", "dist":150.0 }
  ], ["route","type","name"])    

FEATUREKEYS = ["route","type","name"]

class Feature():
  data = {}
  VAM = 100
  speed_meters_ph = 16000 #16093
    
  def __repr__(self):
     return "%(route)s : %(type)s : %(name)s dist=%(dist)s" % {"route":self.route, "type":self.type, "name":self.name, "dist":self.dist}

  @property
  def type(self):
    return self.data["type"]

  @property
  def route(self):
    return self.data["route"]
  
  @property
  def name(self):
    return self.data["name"]
  
  @property
  def description(self):
    return self.data["description"]
  

  @property
  def dist_start(self):
    if "dist_start" in self.data and self.data["dist_start"] is not None:
      return self.data["dist_start"]
    if "dist" in self.data and self.data["dist"] is not None:
      return self.data["dist"]
    if "dist_end" in self.data and self.data["dist_end"] is not None:
      return self.data["dist_end"]
    return 0.0
  
  @property
  def dist(self):
    if "dist" in self.data and self.data["dist"] is not None:
      return self.data["dist"]
    if "dist_end" in self.data and self.data["dist_end"] is not None:
      return self.data["dist_end"]
    if "dist_start" in self.data and self.data["dist_start"] is not None :
      return self.data["dist_start"]
    return 0.0
  
  @property
  def dist_end(self):
    if "dist_end" in self.data and self.data["dist_end"] is not None :
      return self.data["dist_end"]
    if "dist" in self.data and self.data["dist"] is not None :
      return self.data["dist"]
    if "dist_start" in self.data and self.data["dist_start"] is not None :
      return self.data["dist_start"]
    return 0.0
  
  @property
  def elevation_start(self):
    if "elevation_start" in self.data and self.data["elevation_start"] is not None :
      return self.data["elevation_start"]
    return 0.0
  
  @property
  def elevation_end(self):
    if "elevation_end" in self.data and self.data["elevation_end"] is not None:
      return self.data["elevation_end"]
    return 0.0
  
  @property
  def gradient_max(self):
    if "gradient_max" in self.data  and self.data["gradient_max"] is not None:
      return self.data["gradient_max"]
    return 0.0
  
  @property
  def time(self):
    if "time" in self.data  and self.data["time"] is not None:
      return self.data["time"]
    return 0.0  
  
  @time.setter
  def time(self, value):
    self.data["time"] = float(value)
  
  @property
  def meal(self):
    if "meal" in self.data  and self.data["meal"] is not None:
      return self.data["meal"]
    return False

  @classmethod
  def create(cls, data):
    new_feature = cls()
    new_feature.data = data
    '''
    for key, item in data.items():
      setattr(new_feature, key, item)
    '''
    new_feature.save()
    return new_feature
  
  
  '''
  @classmethod
  def load_by_id(cls, id):
    data = features_table.find_row(id)
    if data : 
      new_feature = cls()
      new_feature.id = id
      for key, item in data.items():
        setattr(new_feature, key, item)
        return new_feature
    
  def next(self):
    current = 100000000000000000000000000
    current_row = None
    for row in features_table.scan({"route":self.route}, show_row=True):
      if row["dist_start"] > self.dist_start and row["dist_start"] < current:
        current_row = row
        current = row["dist_start"]
    if current_row:
      return Feature.load_by_data(current_row)

  def prev(self):
    current = -1000000
    current_row = None
    for row in features_table.scan({"route":self.route}, show_row=True):
      if row["dist_start"] < self.dist_start and row["dist_start"] > current:
        current_row = row
        current = row["dist_start"]
    if current_row:
      return Feature.load_by_data(current_row)
  '''      

  def save(self):
    features_table.update_or_insert(self.data, FEATUREKEYS)

  def __lt__(self, other):
    # p1 < p2 calls p1.__lt__(p2)
    return self.dist < other.dist

  def __gt__(self, other):
    # p1 > p2 calls p1.__gt__(p2)
    return self.dist > other.dist

  def __eq__(self, other):
    # p1 == p2 calls p1.__eq__(p2)
    return self.dist == other.dist
  
  @property
  def length_m(self):
    return 1000*(self.dist_end - self.dist_start)
                 
  @property
  def gradient(self):    
    if self.dist_end == self.dist_start:
      return 0.0
    return 100 * (self.elevation_end - self.elevation_start) / self.length_m
  
  def climb_estimate(self):
    minutes = (self.climb * 60) / self.VAM
    distance = (self.climb / (self.gradient / 100 ) )/1000
    seconds = minutes * 60
    return round(seconds)

  @property
  def climb(self):
    return self.elevation_end - self.elevation_start
  
  @property
  def extra_time(self):
    if self.time :
      return 0.0
    if self.type == "climb":
      seconds = self.climb_estimate()
      standardSeconds = self.length_m / (self.speed_meters_ph/3600)
      return max(0.0, round(seconds-standardSeconds))
    if self.meal :
      return 30 * 60
    if self.type == "info":
      return 5 * 60
    if self.type == "ferry":
      return 60 * 60
    if self.type in ["receipt","receipt_area"]:
      return 15 * 60
    return 0


class Route():
  features =    []
  data = {} 
  dist_total = 0
  
  @classmethod
  def create(cls, name):
    new_route = cls()
    new_route.data = { "name" : name }
    routes_table.update_or_insert(new_route.data)
    return new_route
    
  @classmethod
  def load_by_name(cls, name):
    query_conditions = {"name" : name}
    data = routes_table.find(query_conditions)
    new_route = cls()
    #new_route.id = id
    #for key, item in data.items():
    #  setattr(new_route, key, item)
    new_route.data = data
    new_route.load_features()
    return new_route
    
  def load_features(self): 
    self.features = []    
    for row in features_table.scan({"route":self.name}, show_row=True):
      new_feature = Feature.create(row)
      new_feature.VAM = self.VAM
      new_feature.speed_meters_ph = self.speed_meters_ph
      self.features.append(new_feature)
    self.features.sort()
    if len(self.features) > 0:
      self.dist_total = self.features[-1].dist_end
    else:
      self.dist_total = 0

  def add_feature(self, data):
    data['route'] = self.name
    feature = Feature.create(data)
    
  def __str__(self):
    out = []
    out.append(self.name)
    for feature in self.features:
      #print("feature", feature)
      out.append(str(feature).replace(self.name, ""))
    
    out.append(str(self.dist_total))
    return "\n".join(out)

  @property
  def current(self):
    if "current" in self.data and self.data["current"] is not None :
      return self.data["current"]
    return 0
  
  @current.setter
  def current(self, val):
    if (val > -1) and val < len(self.features):
      self.data["current"] = val

  def inc_current(self):
    if "current" in self.data and self.data["current"] is not None :
      self.data["current"] += 1
    else:
      self.data["current"] = 0 

  @property
  def displaying(self):
    if "displaying" in self.data and self.data["displaying"] is not None :
      return self.data["displaying"]
    return 0

  @property
  def name(self):
    if self.data and "name" in self.data:
      return self.data["name"]
    return "Default"
  
  '''
  "name":			str,  
  "min_speed":	float,
  "target_speed":	float,
  "max_speed":	float,
  "vam": int,
  "current": int,
  "displaying": int'''


  @property
  def VAM(self):
    if "vam" in self.data and self.data["vam"] is not None :
      return self.data["vam"]
    return 234
  # "min_speed": 14.3, "target_speed": 16.0,"max_speed":30.0, "vam": 234
  
  @property
  def min_speed(self):
    if "min_speed" in self.data and self.data["min_speed"] is not None :
      return float(self.data["min_speed"])
    return 14.3

  @property
  def target_speed(self):
    if "target_speed" in self.data and self.data["target_speed"] is not None :
      return float(self.data["target_speed"])
    return 18.0
  
  @property
  def max_speed(self):
    if "max_speed" in self.data and self.data["max_speed"] is not None :
      return float(self.data["max_speed"])
    return 30.0
  
  '''@property
  def distance_total(self):
    if len(self.features) > 0:
      return self.features[-1].dist_end
    return 0.0
  ''' 

  def remaining_s(self, dist:float=0.0):
    return self.dist_total - dist

  @property
  def time(self):
    #print(([ f.time for f in self.features]))
    return max([ f.time for f in self.features])
  
  @time.setter
  def time(self, t:int):
    self.features[self.current].time = t
    #print("@time.setter", self.current, self.features[self.current].time, len(self.features))
    if(self.current < len(self.features)):
      self.inc_current()
    self.features[self.current].speed_meters_ph = self.speed_meters_ph
    #print("@time.set", self.current)
    
  '''
  @property
  def relevant(self):
    pos = -1
    for i in range(len(self.times)):
      if self.times[i]> 0:
        pos = i
     
    if pos > -1 :
      return pos
      
    return self.current
  ''' 

  @property
  def current_distance(self):
    return self.distance(None)
  

  def distance(self, row_id = None):
    if(row_id == None):
      row_id = self.current
    #print("len(self.features) > id", len(self.features), row_id)
    if len(self.features) > row_id :
      return self.features[row_id].dist_end
    return 0.0
  
  @property
  def start_seconds(self):
    if len(self.features):
      return self.features[0].time  
    return 0
  '''
  @property
  def duration(self, id = None):
    if(id == None):
       id = self.current
    #print("duration", id, "len(self.features)", len(self.features))
    #print("self.features", self.features)
    if len(self.features):
      return self.features[id].time - self.features[0].time
    return 0.0
  '''


  @property
  def duration(self):
    if len(self.features):
      return self.time - self.features[0].time
    return 0.0
  

  @property
  def speed_meters_ph(self):
    return self.speed_kph * 1000
    
  @property
  def speed_kps(self):
    if self.duration == 0 :
      return self.min_speed / 3600  
    return self.current_distance / self.duration

  @property
  def speed_kph(self):
    return self.speed_kps *( 3600)
  
  def dist_remaining(self, dist):
    return self.dist_total - dist

  @property
  def overall_seconds_estimated(self):
    print("overall_seconds_estimated self.current_distance", self.current_distance)
    remainingSeconds = self.dist_remaining(self.current_distance)/self.speed_kps
    
    extras = [feature.extra_time for feature in self.features]
    print("extras", extras)

    extraTotal = sum(extras)
    return self.duration + remainingSeconds + extraTotal

  @property
  def etaSeconds(self):
    return self.start_seconds + self.overall_seconds_estimated

  @property
  def estimatedOverallKph(self):
    return self.dist_total / (self.overall_seconds_estimated / 3600)
    