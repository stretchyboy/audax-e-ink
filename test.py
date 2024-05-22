from audax_lib import Feature, Route

day2 = Route.load_by_name("Canterbury Day 1")

print(day2)

print([feature.extraTime()/60 for feature in day2.features])


'''
feature = Feature.load_by_data({ "route":"Canterbury Day 2", "type": "info", "name":"JCT 600"})

print(feature)

feature2 = feature.prev()
print(feature2)

feature3 = feature.next()
print(feature3)
'''