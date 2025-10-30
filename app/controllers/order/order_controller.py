from flask import Blueprint, request, jsonify
from app.models.order import Order
from app.models.order_item import OrderItem
from app.extensions import db
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.status_codes import (
    HTTP_200_OK, HTTP_201_CREATED, HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND, HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_403_FORBIDDEN
)

order = Blueprint('order', __name__, url_prefix='/api/v1/orders')

# ============================================================
# ✅ Helper: Check if logged in user is admin or superadmin
# ============================================================
def is_admin_or_superadmin():
    claims = get_jwt()
    return claims.get('role') in ['admin', 'superadmin']


# ============================================================
# 🧑 USER ROUTES
# ============================================================

# ✅ CREATE ORDER (with items)
@order.route('/', methods=['POST'])
@jwt_required()
def create_order():
    user_id = get_jwt_identity()
    data = request.get_json()

    items_data = data.get('items')
    if not items_data or not isinstance(items_data, list):
        return jsonify({'error': 'Items must be a list'}), HTTP_400_BAD_REQUEST

    try:
        total_amount = 0
        new_order = Order(user_id=user_id, status='pending', total_amount=0)
        db.session.add(new_order)
        db.session.flush()  # Get order ID before commit

        for item in items_data:
            product_id = item.get('product_id')
            quantity = item.get('quantity', 1)

            if not product_id:
                db.session.rollback()
                return jsonify({'error': 'Product ID is required for each item'}), HTTP_400_BAD_REQUEST

            order_item = OrderItem(order_id=new_order.order_id, product_id=product_id, quantity=quantity, price=0)
            total_amount += order_item.price * quantity
            db.session.add(order_item)

        new_order.total_amount = total_amount
        db.session.commit()

        return jsonify({
            'message': 'Order created successfully',
            'order_id': new_order.order_id
        }), HTTP_201_CREATED

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ✅ GET ALL ORDERS (for the logged-in user)
@order.route('/', methods=['GET'])
@jwt_required()
def get_orders():
    user_id = get_jwt_identity()
    orders = Order.query.filter_by(user_id=user_id).all()

    result = []
    for o in orders:
        result.append({
            'order_id': o.order_id,
            'status': o.status,
            'total_amount': o.total_amount,
            'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in o.items]
        })

    return jsonify(result), HTTP_200_OK


# ✅ GET SINGLE ORDER BY ID (for logged-in user)
@order.route('/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order(order_id):
    user_id = get_jwt_identity()
    order_data = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    return jsonify({
        'order_id': order_data.order_id,
        'status': order_data.status,
        'total_amount': order_data.total_amount,
        'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in order_data.items]
    }), HTTP_200_OK


# ✅ UPDATE ORDER STATUS (e.g., cancel)
@order.route('/<int:order_id>/status', methods=['PATCH'])
@jwt_required()
def update_order_status(order_id):
    user_id = get_jwt_identity()
    order_data = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    data = request.get_json()
    status = data.get('status')
    if not status:
        return jsonify({'error': 'Status is required'}), HTTP_400_BAD_REQUEST

    # Prevent cancelling non-pending orders
    if status == 'cancelled' and order_data.status != 'pending':
        return jsonify({'error': 'Only pending orders can be cancelled'}), HTTP_400_BAD_REQUEST

    order_data.status = status
    db.session.commit()
    return jsonify({'message': f'Order status updated to {status}'}), HTTP_200_OK


# ✅ DELETE ORDER (for logged-in user)
@order.route('/<int:order_id>', methods=['DELETE'])
@jwt_required()
def delete_order(order_id):
    user_id = get_jwt_identity()
    order_data = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    db.session.delete(order_data)
    db.session.commit()
    return jsonify({'message': 'Order deleted successfully'}), HTTP_200_OK


# ============================================================
# 🛡️ ADMIN / SUPERADMIN ROUTES
# ============================================================

# ✅ GET ALL ORDERS (Admin)
@order.route('/admin', methods=['GET'])
@jwt_required()
def admin_get_all_orders():
    if not is_admin_or_superadmin():
        return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

    orders = Order.query.all()
    result = []
    for o in orders:
        result.append({
            'order_id': o.order_id,
            'user_id': o.user_id,
            'status': o.status,
            'total_amount': o.total_amount,
            'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in o.items]
        })
    return jsonify(result), HTTP_200_OK


# ✅ GET SINGLE ORDER BY ID (Admin)
@order.route('/admin/<int:order_id>', methods=['GET'])
@jwt_required()
def admin_get_order(order_id):
    if not is_admin_or_superadmin():
        return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

    order_data = Order.query.filter_by(order_id=order_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    return jsonify({
        'order_id': order_data.order_id,
        'user_id': order_data.user_id,
        'status': order_data.status,
        'total_amount': order_data.total_amount,
        'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in order_data.items]
    }), HTTP_200_OK


# ✅ UPDATE ORDER STATUS (Admin)
@order.route('/admin/<int:order_id>/status', methods=['PATCH'])
@jwt_required()
def admin_update_order_status(order_id):
    if not is_admin_or_superadmin():
        return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

    order_data = Order.query.filter_by(order_id=order_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    data = request.get_json()
    status = data.get('status')
    if not status:
        return jsonify({'error': 'Status is required'}), HTTP_400_BAD_REQUEST

    order_data.status = status
    db.session.commit()
    return jsonify({'message': f'Order status updated to {status}'}), HTTP_200_OK


# ✅ DELETE ORDER (Admin)
@order.route('/admin/<int:order_id>', methods=['DELETE'])
@jwt_required()
def admin_delete_order(order_id):
    if not is_admin_or_superadmin():
        return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

    order_data = Order.query.filter_by(order_id=order_id).first()
    if not order_data:
        return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

    db.session.delete(order_data)
    db.session.commit()
    return jsonify({'message': 'Order deleted successfully'}), HTTP_200_OK







# from flask import Blueprint, request, jsonify
# from app.models.order import Order
# from app.models.order_item import OrderItem
# from app.extensions import db
# from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
# from app.status_codes import (
#     HTTP_200_OK, HTTP_201_CREATED, HTTP_400_BAD_REQUEST,
#     HTTP_404_NOT_FOUND, HTTP_500_INTERNAL_SERVER_ERROR,
#     HTTP_403_FORBIDDEN
# )

# order = Blueprint('order', __name__, url_prefix='/api/v1/orders')

# def is_admin_or_superadmin():
#     claims = get_jwt()
#     return claims.get('role') in ['admin', 'superadmin']

# # --- USER ROUTES ---

# @order.route('/', methods=['POST'])
# @jwt_required()
# def create_order():
#     user_id = get_jwt_identity()
#     data = request.get_json()

#     items_data = data.get('items')
#     if not items_data or not isinstance(items_data, list):
#         return jsonify({'error': 'Items must be a list'}), HTTP_400_BAD_REQUEST

#     try:
#         total_amount = 0
#         order = Order(user_id=user_id, status='pending', total_amount=0)
#         db.session.add(order)
#         db.session.flush()

#         for item in items_data:
#             product_id = item.get('product_id')
#             quantity = item.get('quantity', 1)

#             if not product_id:
#                 return jsonify({'error': 'Product ID is required for each item'}), HTTP_400_BAD_REQUEST

#             order_item = order_item(order_id=order.order_id, product_id=product_id, quantity=quantity, price=0)
#             total_amount += order_item.price * quantity
#             db.session.add(order_item)

#         order.total_amount = total_amount
#         db.session.commit()
#         return jsonify({'message': 'Order created', 'order_id': order.order_id}), HTTP_201_CREATED

#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # Get all orders for logged-in user by user
# @order.route('/', methods=['GET'])
# @jwt_required()
# def get_orders():
#     user_id = get_jwt_identity()
#     orders = Order.query.filter_by(user_id=user_id).all()

#     result = []
#     for o in orders:
#         result.append({
#             'order_id': o.order_id,
#             'status': o.status,
#             'total_amount': o.total_amount,
#             'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in o.items]
#         })

#     return jsonify(result), HTTP_200_OK


# # Get order by ID for logged-in user
# @order.route('/<int:order_id>', methods=['GET'])
# @jwt_required()
# def get_order(order_id):
#     user_id = get_jwt_identity()
#     order = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     return jsonify({
#         'order_id': order.order_id,
#         'status': order.status,
#         'total_amount': order.total_amount,
#         'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in order.items]
#     }), HTTP_200_OK


# # Update order status (e.g. cancel) for logged-in user
# @order.route('/<int:order_id>/status', methods=['PATCH'])
# @jwt_required()
# def update_order_status(order_id):
#     user_id = get_jwt_identity()
#     order = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     data = request.get_json()
#     status = data.get('status')
#     if not status:
#         return jsonify({'error': 'Status is required'}), HTTP_400_BAD_REQUEST

#     # Only allow cancelling if current status is pending
#     if status == 'cancelled' and order.status != 'pending':
#         return jsonify({'error': 'Only pending orders can be cancelled'}), HTTP_400_BAD_REQUEST

#     order.status = status
#     db.session.commit()
#     return jsonify({'message': f'Order status updated to {status}'}), HTTP_200_OK


# @order.route('/<int:order_id>', methods=['DELETE'])
# @jwt_required()
# def delete_order(order_id):
#     user_id = get_jwt_identity()
#     order = Order.query.filter_by(order_id=order_id, user_id=user_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     db.session.delete(order)
#     db.session.commit()
#     return jsonify({'message': 'Order deleted'}), HTTP_200_OK


# # --- ADMIN/SUPERADMIN ROUTES ---

# @order.route('/admin', methods=['GET'])
# @jwt_required()
# def admin_get_all_orders():
#     if not is_admin_or_superadmin():
#         return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

#     orders = Order.query.all()
#     result = []
#     for o in orders:
#         result.append({
#             'order_id': o.order_id,
#             'user_id': o.user_id,
#             'status': o.status,
#             'total_amount': o.total_amount,
#             'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in o.items]
#         })
#     return jsonify(result), HTTP_200_OK


# @order.route('/admin/<int:order_id>', methods=['GET'])
# @jwt_required()
# def admin_get_order(order_id):
#     if not is_admin_or_superadmin():
#         return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

#     order = Order.query.filter_by(order_id=order_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     return jsonify({
#         'order_id': order.order_id,
#         'user_id': order.user_id,
#         'status': order.status,
#         'total_amount': order.total_amount,
#         'items': [{'product_id': i.product_id, 'quantity': i.quantity, 'price': i.price} for i in order.items]
#     }), HTTP_200_OK


# @order.route('/admin/<int:order_id>/status', methods=['PATCH'])
# @jwt_required()
# def admin_update_order_status(order_id):
#     if not is_admin_or_superadmin():
#         return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

#     order = Order.query.filter_by(order_id=order_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     data = request.get_json()
#     status = data.get('status')
#     if not status:
#         return jsonify({'error': 'Status is required'}), HTTP_400_BAD_REQUEST

#     order.status = status
#     db.session.commit()
#     return jsonify({'message': f'Order status updated to {status}'}), HTTP_200_OK


# @order.route('/admin/<int:order_id>', methods=['DELETE'])
# @jwt_required()
# def admin_delete_order(order_id):
#     if not is_admin_or_superadmin():
#         return jsonify({'error': 'Admin or Superadmin access required'}), HTTP_403_FORBIDDEN

#     order = Order.query.filter_by(order_id=order_id).first()
#     if not order:
#         return jsonify({'error': 'Order not found'}), HTTP_404_NOT_FOUND

#     db.session.delete(order)
#     db.session.commit()
#     return jsonify({'message': 'Order deleted'}), HTTP_200_OK
