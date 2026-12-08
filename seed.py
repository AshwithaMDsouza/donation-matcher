import db
import matcher

db.init()


def user(name, role, email, city):
    db.run("INSERT OR IGNORE INTO users(name,role,email,city) VALUES(?,?,?,?)", (name, role, email, city))
    return db.q("SELECT id FROM users WHERE email=?", (email,), one=True)["id"]


admin = user("Admin", "admin", "admin@demo.com", "Mangaluru")
d1 = user("Ravi Stores", "donor", "ravi@demo.com", "Puttur")
d2 = user("Meera Kulal", "donor", "meera@demo.com", "Mangaluru")
n1 = user("Hope Foundation", "recipient", "hope@demo.com", "Puttur")
n2 = user("Seva Trust", "recipient", "seva@demo.com", "Udupi")

db.add_donation(d1, "Food", "rice", 100)
db.add_donation(d1, "Blankets", "wool blankets", 40)
db.add_donation(d2, "Clothes", "winter jackets", 25)
db.add_donation(d2, "Books", "school textbooks", 60)

db.add_request(n1, "Food", "rice and wheat", 80, 3)
db.add_request(n1, "Blankets", "blankets", 30, 2)
db.add_request(n2, "Clothes", "jackets", 20, 3)
db.add_request(n2, "Books", "textbooks", 50, 1)

print("Seeded. Matches suggested:", matcher.run_matching())