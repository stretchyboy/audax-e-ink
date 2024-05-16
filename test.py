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
            "max_speed":	float
    })
except Exception:
    pass

try:
    routes = db_object.open_table("routes")
    routes.insert([    
        { "name" : "Canterbury Day 1", "length" : 207.0, "min_speed": 14.3, "target_speed": 16.0,"max_speed":30.0},
        { "name" : "Canterbury Day 2", "length" : 200.0, "min_speed": 14.3, "target_speed": 16.0,"max_speed":30.0}
    ])
except Exception:
    pass

try:
    db_object.create_table("features", {
            "route":			str,
            "type":				str,
            "name":				str,
            "description":		str,
            "dist": 		float, 
            "dist_start": 		float, 
            "dist_end":			float,
            "elevation_start":	int,
            "elevation_end":    int,
            "gradient_max":     int,
    })
except Exception:
    pass
    
features = db_object.open_table("features")


features.insert([
    { "route":"Canterbury Day 1", "type": "start", "name":"JCT 600" },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Killamarsh", "dist_start": 21.0, "dist_end": 22.1, "elevation_start": 50, "elevation_end": 112 },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Bolsover", "dist_start": 29.1, "dist_end": 32.0, "elevation_start": 74, "elevation_end": 148, "gradient_max":0 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Gunthorpe", "dist_start": 75.5, "dist_end": 76.3 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Bingham", "dist_start": 82.0, "dist_end": 82.5, "description": "Eat?" },
    { "route":"Canterbury Day 1", "type": "climb", "name":"Harby to Eastwell", "dist_start": 92.0, "dist_end": 96.5, "elevation_start": 37, "elevation_end": 125, "gradient_max":0 },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Stamford", "dist_start": 138.0, "dist_end": 140.0, "description": "On the plan" },
    { "route":"Canterbury Day 1", "type": "receipt_area", "name":"Ortongate Centre", "dist_start": 159.8, "dist_end": 160.2, "description": "Eat and get breakfast?" },
    { "route":"Canterbury Day 1", "type": "end", "name":"6 Sheepwash Way", "description": "Claire & Steve" },
    { "route":"Canterbury Day 2", "type": "start", "name":"6 Sheepwash Way" },
    { "route":"Canterbury Day 2", "type": "climb", "name":"Ickleton", "dist_start": 31.5, "dist_end": 35.20, "elevation_start": 42, "elevation_end": 112, "gradient_max":0 },
    { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Chelmsford", "dist_start": 85.0, "dist_end": 86.0, "description": "Eat and get something for ferry" },
    { "route":"Canterbury Day 2", "type": "receipt_area", "name":"Tilbury", "dist_start": 128.0, "dist_end": 128.75, "description": "Ferry / serious snack" },
    { "route":"Canterbury Day 2", "type": "info", "name":"JCT 600", "dist": 10.0, "description": "The question?" },
    { "route":"Canterbury Day 2", "type": "end", "name":"Canterbury", "description": "Hotel" }
])    

#db_table.vacuum()
'''
try:
    db_table.update(
        {"name": "john"},        #find what
        {"name": "george", "password": "somethingelse"}     # change with
    )
except Exception:
    pass

db_table.vacuum()

print(len(db_table.query({"name": "george"})))

'''