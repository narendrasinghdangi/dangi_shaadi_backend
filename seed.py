"""Creates SYNTHETIC demo profiles (fake names/numbers) for local testing only. Password for all: demo1234
Run only against a dev database. Usage: python seed.py"""
import random
import bcrypt
from app.db import init_db, now, profiles, users

cities = [("Indore", "Indore", "Madhya Pradesh", 22.7196, 75.8577), ("Ujjain", "Ujjain", "Madhya Pradesh", 23.1765, 75.7885),
          ("Dewas", "Dewas", "Madhya Pradesh", 22.9676, 76.0534), ("Bhopal", "Bhopal", "Madhya Pradesh", 23.2599, 77.4126),
          ("Ratlam", "Ratlam", "Madhya Pradesh", 23.3315, 75.0367), ("Khargone", "Khargone", "Madhya Pradesh", 21.8236, 75.6131),
          ("Udaipur", "Udaipur", "Rajasthan", 24.5854, 73.7125), ("Kota", "Kota", "Rajasthan", 25.2138, 75.8648),
          ("Vadodara", "Vadodara", "Gujarat", 22.3072, 73.1812), ("Jhansi", "Jhansi", "Uttar Pradesh", 25.4484, 78.5685)]
fem = "Priya Anjali Neha Pooja Kavita Sneha Ritu Divya Meena Sapna Nisha Komal".split()
mal = "Rahul Amit Vikas Sandeep Rohit Mukesh Deepak Ajay Manoj Nitin Sachin Kunal".split()
edu = ["12th", "Graduate", "Post Graduate", "B.Tech / B.E.", "MBA", "Diploma"]
occ = ["Farmer", "Teacher", "Software Engineer", "Business", "Government Job", "Student", "Shopkeeper"]
gotras = ["Kashyap", "Bhardwaj", "Vashishth", "Gautam", "Atri"]
init_db()
h = bcrypt.hashpw(b"demo1234", bcrypt.gensalt()).decode()
n = 0
for names, g in ((fem, "female"), (mal, "male")):
    for i, name in enumerate(names):
        phone = f"600000{1000 + n}"; n += 1
        if users.find_one({"phone": phone}):
            continue
        c = cities[(i * 3 + (g == "male")) % len(cities)]
        uid = users.insert_one({"phone": phone, "password_hash": h, "premium_until": None, "created_at": now()}).inserted_id
        lat, lng = c[3] + random.uniform(-.05, .05), c[4] + random.uniform(-.05, .05)
        profiles.insert_one({"user_id": uid, "name": name, "gender": g, "dob": f"{1992 + i % 9}-0{1 + i % 9}-1{i % 9}",
                             "height_cm": (168 if g == "male" else 153) + i, "marital_status": "Never Married", "education": edu[i % 6],
                             "occupation": occ[(i + 2) % 7], "income": f"{2 + i % 6} LPA", "gotra": gotras[i % 5], "mother_tongue": "Hindi",
                             "diet": "Vegetarian" if i % 3 else "Non-Vegetarian", "village": c[0], "district": c[1], "state": c[2],
                             "lat": lat, "lng": lng, "loc": {"type": "Point", "coordinates": [lng, lat]}, "about": "Demo profile (synthetic data).",
                             "photos": [], "min_age": 21, "max_age": 40, "max_distance_km": 200, "active": True, "updated_at": now()})
print("Seeded. Login 6000001000 (female) / 6000001012 (male), password demo1234")
