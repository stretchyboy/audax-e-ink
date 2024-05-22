import gc
import os
import time
import math
import micropydatabase
try :
    db_object = micropydatabase.Database.create("audax_db")
except Exception:
    db_object = micropydatabase.Database.open("audax_db")

try:
    #"routes":[ { "name" : "Canterbury Day 1", "length" : 207, "speeds": { "min": 14.3, "target": 16, 
    db_object.create_table("routes", {
            "name":			str, 
            "length":		float, 
            "min_speed":	float,
            "target_speed":	float,
            "max_speed":	float,
            "vam": int,
            "current": int
    })
except Exception:
    pass

try:
    routes_table = db_object.open_table("routes")
    routes_table.update_or_insert_multi([    
        { "name" : "Canterbury Day 1", "length" : 207.0, "min_speed": 14.3, "target_speed": 16.0,"max_speed":30.0, "vam": 234},
        { "name" : "Canterbury Day 2", "length" : 200.0, "min_speed": 14.3, "target_speed": 16.0,"max_speed":30.0, "vam": 234}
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
            "time":             int
    })
except Exception:
    pass
    
features_table = db_object.open_table("features")


features_table.update_or_insert_multi([
    { "route":"Canterbury Day 1", "type": "start", "name":"JCT 600" },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Killamarsh", "dist_start": 21.0, "dist_end": 22.1, "elevation_start": 50, "elevation_end": 112 },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Bolsover", "dist_start": 29.1, "dist_end": 32.0, "elevation_start": 74, "elevation_end": 148, "gradient_max":0 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Gunthorpe", "dist_start": 75.5, "dist_end": 76.3 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Bingham", "dist_start": 82.0, "dist_end": 82.5, "description": "Eat?", "meal":True },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Harby to Eastwell", "dist_start": 92.0, "dist_end": 96.5, "elevation_start": 37, "elevation_end": 125, "gradient_max":0 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Stamford", "dist_start": 138.0, "dist_end": 140.0, "description": "On the plan" },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Ortongate Centre", "dist_start": 159.8, "dist_end": 160.2, "description": "Eat and get breakfast?" },
    { "route":"Canterbury Day 1", "type": "end", "name":"6 Sheepwash Way", "description": "Claire & Steve", "dist":207.0 },
    { "route":"Canterbury Day 2", "type": "start", "name":"6 Sheepwash Way", "description":"Start here" },
    { "route":"Canterbury Day 2", "type": "climb", "name":"Ickleton", "dist_start": 31.5, "dist_end": 35.20, "elevation_start": 42, "elevation_end": 112, "gradient_max":0 },
    { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Chelmsford", "dist_start": 85.0, "dist_end": 86.0, "meal":True, "description": "Eat and get something for ferry" },
    { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Tilbury", "dist_start": 128.0, "dist_end": 128.75, "description": "Ferry / serious snack" },
    { "route":"Canterbury Day 2", "type": "info", "name":"JCT 600", "dist": 10.0, "description": "The question?",  },
    { "route":"Canterbury Day 2", "type": "end", "name":"Canterbury", "description": "Hotel", "dist":207.0 }
], ["route","type","name"])    

FEATUREKEYS = ["route","type","name"]

class Feature():
  data = {}

  def __str__(self):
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
    self.data["time", float(value)]
  
  @property
  def meal(self):
    if "meal" in self.data  and self.data["meal"] is not None:
      return self.data["meal"]
    return False

  @classmethod
  def create_from_data(cls, data):
    new_feature = cls()
    new_feature.id = id
    new_feature.data = data
    '''
    for key, item in data.items():
      setattr(new_feature, key, item)
    '''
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
    features_table.update_or_insert(self.__dict__, FEATUREKEYS)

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
  
  def climbEstimate(self, VAM = 100):
    minutes = (self.climb * 60) / VAM
    distance = (self.climb / (self.gradient / 100 ) )/1000
    seconds = minutes * 60
    return round(seconds)

  @property
  def climb(self):
    return self.elevation_end - self.elevation_start
  
  '''
  def duration_estimate(self, VAM = 100, current_meters_per_hour = 16000):
    standardSeconds = self.length_m / (current_meters_per_hour/3600)
    if self.type == "climb":
      return standardSeconds + self.climbEstimate(VAM)
    if self.meal :
      return standardSeconds + ( 30 * 60 )
    if self.type == "info":
      return standardSeconds + ( 5 * 60 )
    if self.type == "ferry":
      return standardSeconds + ( 60 * 60 )    
    if self.type in ["receipt","receipt_area"]:
      return standardSeconds + ( 15 * 60 )
    return 0
  
  '''
  
  def extraTime(self, VAM = 100, current_meters_per_hour = 16000):
    if self.type == "climb":
      seconds = self.climbEstimate(VAM)
      standardSeconds = self.length_m / (current_meters_per_hour/3600)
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
  features= [] 
  name=     ""
  current =   0
  displayed =   0 #????
  vam = 0

  @classmethod
  def load_by_name(cls, name):
    query_conditions = {"name" : name}
    data = routes_table.find(query_conditions)
    new_route = cls()
    #new_route.id = id
    for key, item in data.items():
      setattr(new_route, key, item)
    new_route.load_features()
    return new_route
    
  def load_features(self): 
    self.features = []    
    for row in features_table.scan({"route":self.name}, show_row=True):
      new_feature = Feature.create_from_data(row)
      self.features.append(new_feature)
    self.features.sort()

  def __str__(self):
    out = []
    out.append(self.name)
    for feature in self.features:
      print("feature", feature)
      out.append(str(feature).replace(self.name, ""))
    return "\n".join(out)

  @property
  def total(self):
    if len(self.features):
      return self.features[-1].dist_end
    return 0.0

  def remaining_s(self, dist:float=0.0):
    return self.total - dist

  @property
  def time(self):
    return self.times[self.current]
  
  @time.setter
  def time(self, t:int):
    self.times[self.current] = t
    #print("@time.setter", self.times)
  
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
  def distance(self, id = None):
    if(id == None):
      id = self.relevant
    
    return self.features[id].dist_end

  @property
  def startSeconds(self):
    
    if len(self.times):
      if self.times[0]:
        return self.times[0]
      
    return 0
  
  @property
  def duration(self, id = None):
    if(id == None):
       id = self.relevant
    
    if len(self.times):
      if self.times[0]:
        if self.times[id]:
          return self.times[id] - self.times[0]
    return 0    

  @property
  def speedKps(self):
    if self.duration == 0 :
      return self.speeds.min / 3600  
  
    return self.distance / self.duration

  @property
  def speedKph(self):
    return self.speedKps *( 3600)
  
  @property
  def estimatedOverallSeconds(self, id = None):
    if(id == None):
       id = self.relevant
    
    remainingSeconds = self.remaining(self.distance)/self.speedKps
    
    extras = [feature.extraTime for feature in self.features[id:]]
    #print("extras", extras)

    extraTotal = sum(extras)
    return self.duration + remainingSeconds + extraTotal

  @property
  def etaSeconds(self):
    return self.startSeconds + self.estimatedOverallSeconds

  @property
  def estimatedOverallKph(self):
    return self.total / (self.estimatedOverallSeconds / 3600)
    