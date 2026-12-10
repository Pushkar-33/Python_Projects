from .models import User

DEMO_PASSWORD = "password123"


def seed_demo_data(db):
    if db.user_count():
        return False
    t = db.create_user("tory", "Tory", DEMO_PASSWORD)
    r = db.create_user("ramy", "Ramy", DEMO_PASSWORD)
    tory = User(t["display_name"], t["username"], t["id"], db=db)
    ramy = User(r["display_name"], r["username"], r["id"], db=db)

    tory.send_email(ramy, 'Hello', 'Hi Ramy, just saying hello!')
    ramy.send_email(tory, 'Re: Hello', 'Hi Tory, hope you are fine.')
    return True
