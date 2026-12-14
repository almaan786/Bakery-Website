from helpers import init_db, create_admin


init_db()

username = input("Enter admin username: ")
password = input("Enter admin password: ")

create_admin(username, password)

print("Admin account created successfully.")
