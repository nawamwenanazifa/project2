from app.extensions import db
from datetime import datetime

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(250), nullable=True)
    password = db.Column(db.String(128), nullable=False)
    user_type = db.Column(db.String(20), default="Customer", nullable=False)
    email_preferences = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)

    def __init__(self, name, email, phone, password, address=None, user_type="Customer", email_preferences=False):
        self.name = name
        self.email = email
        self.phone = phone
        self.address = address
        self.password = password
        self.user_type = user_type
        self.email_preferences = email_preferences















# from app.extensions import db
# from datetime import datetime

# class User(db.Model):
#     __tablename__ = "users"

#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     email = db.Column(db.String(120), unique=True, nullable=False)
#     phone = db.Column(db.String(20), nullable=False)
#     address = db.Column(db.String(250), nullable=True)
#     password = db.Column(db.String(128), nullable=False)
#     user_type = db.Column(db.String(20), default="Customer", nullable=False)
#     email_preferences = db.Column(db.Boolean, default=False)
#     created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
#     updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)

#     def __init__(self, name, email, phone, password, address=None, user_type="Customer", email_preferences=False):
#         self.name = name
#         self.email = email
#         self.phone = phone
#         self.address = address
#         self.password = password
#         self.user_type = user_type
#         self.email_preferences = email_preferences


# # # from app import db
# # # from datetime import datetime

# # # class User(db.Model):
# # #    user_id = db.Column(db.Integer, primary_key=True)
# # #    name = db.Column(db.String(100), nullable=False)   

# # #    email = db.Column(db.String(120), unique=True, nullable=False)
# # #    contact = db.Column(db.String(50), nullable=False)
# # #    password = db.Column(db.Text(), nullable=False)
# # #    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# # #    def __repr__(self):
# # #        return f"<User {self.email}({self.user_type})>"
   
# # #    def get_name(self):
# # #        return self.name
   

# # from app.extensions import db
# # from datetime import datetime


# # class User(db.Model):
# #     __tablename__ = 'users'

# #     user_id = db.Column(db.Integer, primary_key=True)
# #     name = db.Column(db.String(255), nullable=False)
# #     email = db.Column(db.String(255), unique=True, nullable=False)
# #     contact = db.Column(db.String(50), nullable=False)
# #     password = db.Column(db.Text, nullable=False)
# #     user_type = db.Column(db.String(50), default='customer')  # e.g., admin, customer
# #     created_at = db.Column(db.DateTime, default=datetime.utcnow)

# #     # Relationships
# #     orders = db.relationship('Order', back_populates='user')
# #     # chats = db.relationship('Chat', back_populates='user')

# #     def __init__(self, name, email, contact, password, user_type):
# #         super(User, self).__init__()
# #         self.name = name
# #         self.email = email
# #         self.contact = contact
# #         self.password = password
# #         self.user_type = user_type

# #     # def __repr__(self) -> str:
# #     #     return f"<User {self.email}>"
