from dataclasses import dataclass, field
from datafiles import datafile

from typing import List, Dict
# TODO : Proper timezone support not just adding 3600 seconds

class Speed:
    MIN   = 15.0
    TARGET= 16.0
    MAX   = 30.0

@datafile("store/appstate.json")
class AppState():
  current_ride  : str = ""

@datafile("store/routestates/{self.name}.json")    
class RouteState():
    times           : Dict[str, int] 
    name            : str = ""
    current_feature : int = 0

def climbEstimate(VAM, climb, gradient):
    minutes = (climb * 60) / VAM
    distance = (climb / (gradient / 100 ) )/1000
    seconds = minutes * 60
    return round(seconds)


@dataclass
class Feature():
  type:             str   = ""
  name:             str   = ""
  dist_start:       float = 0.0
  dist_end:         float = 0.0
  elevation_start:  float = 0.0
  elevation_end:    float = 0.0
  gradient_max:     float = 0.0
  meal:             bool = False

  @property
  def length_m(self):
    return 1000*(self.dist_end - self.dist_start)
                 
  @property
  def gradient(self):    
    if self.dist_end == self.dist_start:
      return 0.0
    return 100 * (self.elevation_end - self.elevation_start) / self.length_m
  
  @property
  def extraTime(self, VAM = 400):
    if self.type == "climb":
      climb = self.elevation_end - self.elevation_start
      seconds = climbEstimate(VAM, climb, self.gradient)
      standardSeconds = self.length_m / (15000/3600)
      return round(seconds-standardSeconds)
    if self.meal :
      return 30 * 60
    if self.type == "info":
      return 5 * 60
    if self.type == "ferry":
      return 60 * 60
    
    if self.type in ["receipt","receipt_area"]:
      return 10 * 60
    return 0
    
  @property
  def id(self):
    return self.name + str(self.dist_end)

def make_blank_times():
  return [0] * 20 # 100000

@datafile("store/routes/{self.name}.json")
class Route():
  features: List[Feature] 
  #times:    List[int] = field(default_factory=make_blank_times)
  name:     str = ""
  current:  int = 0
  
  #def __post_init__(self):
    #self.times = self.times[:len(self.features)]
  #  pass
  
  def setState(self, routeState):
    self.routeState = routeState

  @property
  def times(self):
    return [0] * 20 # 100000
  
  @property
  def total(self):
    if len(self.features):
      return self.features[-1].dist_end
    return 0.0

  def remaining(self, dist:float=0.0):
    return self.total - dist

  '''
  if (self.routeState):
      if 
      self.routeState
    return 0.0
    '''
 
  @property
  def time(self):
    return self.times[self.current]
  
  @time.setter
  def time(self, t:int):
    self.times[self.current] = t
    #print("@time.setter", self.times)
  
  @property
  def relevant(self):
    pos = -1
    for i in range(len(self.times)):
      if self.times[i]> 0:
        pos = i
     
    if pos > -1 :
      return pos
      
    return self.current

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
  def speedKps(self, id = None):
    if(id == None):
       id = self.relevant
    
    if self.duration == 0 :
      return Speed.MIN / 3600  
  
    return self.distance / self.duration

  @property
  def speedKph(self, id = None):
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


route = Route(
  name="Test 1",
  features=[
    Feature(type = "start", name = "Start"),
    Feature(type = "end", name = "End", dist_end=15.0)
  ])

# Checking the starting condition of Route
#assert len(route.times) == 2
assert route.total == 15.0