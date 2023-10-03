import json
from audax_lib import AppState, Feature, Route, Routes

testFeature = Feature(dist_end=1, elevation_end=100, type="climb")
assert testFeature.gradient == 10.0
assert testFeature.extraTime == 660

route = Route(
  name="Test 1",
  features=[
    Feature(type = "start", name = "Start"),
    Feature(type = "end", name = "End", dist_end=15.0)
  ])

# Checking the starting condition of Route
#assert len(route.times) == 2
assert route.total == 15.0
assert route.remaining(0) == 15.0
assert route.remaining(15.0) == 0.0
assert route.remaining(7.5) == 7.5

print("route.relevant", route.relevant)
assert route.relevant == 0
assert route.duration == 0
assert route.distance == 0
assert route.speedKps == 15.0 / 3600
assert route.speedKph == 15.0
assert route.estimatedOverallKph == 15
assert route.estimatedOverallSeconds == 3600
assert route.etaSeconds == 3600
assert route.startSeconds == 0

#Set start time
route.time = 1000

#Move to second feature
route.current = 1
assert route.relevant == 0
route.etaSeconds == 4600 
#Set 2nd time
route.time = 2800
assert route.relevant == 1

#print("route.duration", route.duration)
assert route.duration == 1800

#print("route.speedKph", route.speedKph)
assert route.speedKph == 30.0

#"info",
#"receipt",
#"receipt_area",


route = Route(
  name="Test 2",
  features=[
  Feature(type = "start", name = "Start"),
  #Feature(type="climb", name="Hill", dist_start=1, dist_end=2, elevation_start=0, elevation_end=100),
  Feature(type="point", name="Point Test", dist_end=1.5),
  Feature(type="point", name="Point Test", dist_end=3),
  Feature(type="receipt_area", name="Receipt Area Test", dist_start=3.5, dist_end=4.5, meal=True),
  Feature(type="info", name="Info Test", dist_end=6),
  Feature(type="receipt_area", name="Info Test 2", dist_start=7, dist_end=7.5),
  Feature(type="info", name="Info Test 2", dist_end=9),
  Feature(type="point", name="Point Test", dist_end=10.5),
  Feature(type="receipt", name="Receipt Test", dist_end=12),
  Feature(type="point", name="Point Test", dist_end=13.5),
  Feature(type = "end", name = "End", dist_end=15.0)
])
 
# Checking the starting condition of Route 2
#assert len(route.times) == 11
assert route.total == 15.0
assert route.remaining(0) == 15.0
assert route.remaining(15.0) == 0.0
assert route.remaining(7.5) == 7.5
assert route.relevant == 0
assert route.duration == 0
assert route.distance == 0
assert route.speedKps == 15.0 / 3600 
assert route.speedKph == 15.0

#print("route.estimatedOverallSeconds", route.estimatedOverallSeconds, route.estimatedOverallSeconds/60)
assert route.estimatedOverallSeconds == 7200

assert route.estimatedOverallKph == 7.5
assert route.etaSeconds == 7200
assert route.startSeconds == 0

# Tick off each 1.5 km at 15kph 
for i in range(len(route.features)):
  route.current = i
  route.time = 1000 + (i * 360)
  assert route.duration == (i * 360)
  #print("route.speedKph", route.speedKph)
  assert route.speedKph == 15.0
  #print("route.estimatedOverallKph", route.estimatedOverallKph)
  assert route.estimatedOverallKph <= route.speedKph


from datafiles import Missing
item = Route("Test 1", Missing)
print(item)