from app.extensions import db
from datetime import datetime

class Order(db.Model):
    __tablename__ = 'orders'

    order_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # ✅ Corrected
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), nullable=False, default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref='orders')  # ✅ Works with your User model
    order_items = db.relationship('OrderItem', back_populates='order')

    def __repr__(self):
        return f"<Order {self.order_id} - User {self.user_id} - ${self.total_amount}>"

# # from app.extensions import db
# # from datetime import datetime


# # class Order(db.Model):
# #     order_id = db.Column(db.Integer, primary_key=True)
# #     user_id = db.Column(db.Integer, nullable=False)
# #     total_amount = db.Column(db.Float, nullable=False)
# #     status = db.Column(db.String(50), nullable=False, default='Pending')
# #     created_at = db.Column(db.DateTime, default=datetime.utcnow)

# #     # Relationship: An order can have many order items
# #     user = db.relationship('User', backref='orders', lazy=True)
# #     order_items = db.relationship('order_item', backref='order', lazy=True)


# #     def __repr__(self):
# #         return f"<Order {self.order_id} - User {self.user_id} - ${self.total_amount}>"

# from app.extensions import db
# from datetime import datetime


# class Order(db.Model):
#     __tablename__ = 'orders'

#     order_id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
#     total_amount = db.Column(db.Float, nullable=False)
#     status = db.Column(db.String(50), nullable=False, default='Pending')
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)

#     user = db.relationship('User', back_populates='orders')
#     order_items = db.relationship('OrderItem', back_populates='order')

#     def __repr__(self):
#         return f"<Order {self.order_id} - User {self.user_id} - ${self.total_amount}>"
