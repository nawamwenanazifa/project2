from flask import Blueprint, request, jsonify
from app.models.order_item import OrderItem
from app.models.order import Order
from app.models.product import Product
from app.extensions import db
from flask_jwt_extended import jwt_required
from app.status_codes import (
    HTTP_200_OK, HTTP_201_CREATED,
    HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND,
    HTTP_500_INTERNAL_SERVER_ERROR
)

# Blueprint registration
order_item = Blueprint('order_item', __name__, url_prefix='/api/order-items')


# ============================================================
# ✅ GET ALL ORDER ITEMS (Admin or reporting use)
# ============================================================
@order_item.route('/', methods=['GET'])
@jwt_required()
def get_all_order_items():
    try:
        items = OrderItem.query.all()
        if not items:
            return jsonify({'message': 'No order items found'}), HTTP_404_NOT_FOUND

        items_list = [{
            'id': item.id,
            'order_id': item.order_id,
            'product_id': item.product_id,
            'quantity': item.quantity,
            'price': item.price
        } for item in items]

        return jsonify({'order_items': items_list}), HTTP_200_OK

    except Exception as e:
        print("Error:", e)
        return jsonify({
            'message': 'An error occurred while fetching order items',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR


# ============================================================
# ✅ GET ORDER ITEMS FOR A SPECIFIC ORDER
# ============================================================
@order_item.route('/order/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order_items(order_id):
    try:
        items = OrderItem.query.filter_by(order_id=order_id).all()
        if not items:
            return jsonify({'message': 'No items found for this order'}), HTTP_404_NOT_FOUND

        items_list = [{
            'id': item.id,
            'order_id': item.order_id,
            'product_id': item.product_id,
            'quantity': item.quantity,
            'price': item.price
        } for item in items]

        return jsonify({'order_items': items_list}), HTTP_200_OK

    except Exception as e:
        print("Error:", e)
        return jsonify({
            'message': 'An error occurred while fetching order items',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR


# ============================================================
# ✅ GET A SINGLE ORDER ITEM
# ============================================================
@order_item.route('/<int:item_id>', methods=['GET'])
@jwt_required()
def get_single_order_item(item_id):
    try:
        item = OrderItem.query.get(item_id)
        if not item:
            return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

        return jsonify({
            'order_item': {
                'id': item.id,
                'order_id': item.order_id,
                'product_id': item.product_id,
                'quantity': item.quantity,
                'price': item.price
            }
        }), HTTP_200_OK

    except Exception as e:
        print("Error:", e)
        return jsonify({
            'message': 'An error occurred while fetching the order item',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR


# ============================================================
# ✅ CREATE ORDER ITEM
# ============================================================
@order_item.route('/', methods=['POST'])
@jwt_required()
def create_order_item():
    data = request.get_json()
    order_id = data.get('order_id')
    product_id = data.get('product_id')
    quantity = data.get('quantity')

    # Validation
    if not order_id or not product_id or not quantity:
        return jsonify({'message': 'Order ID, Product ID, and quantity are required'}), HTTP_400_BAD_REQUEST

    try:
        order = Order.query.get(order_id)
        product = Product.query.get(product_id)

        if not order:
            return jsonify({'message': 'Order not found'}), HTTP_404_NOT_FOUND
        if not product:
            return jsonify({'message': 'Product not found'}), HTTP_404_NOT_FOUND
        if quantity <= 0:
            return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

        price = product.price * quantity

        new_item = OrderItem(
            order_id=order_id,
            product_id=product_id,
            quantity=quantity,
            price=price
        )

        db.session.add(new_item)
        db.session.commit()

        return jsonify({
            'message': 'Order item created successfully',
            'order_item': {
                'id': new_item.id,
                'order_id': new_item.order_id,
                'product_id': new_item.product_id,
                'quantity': new_item.quantity,
                'price': new_item.price
            }
        }), HTTP_201_CREATED

    except Exception as e:
        print("Error:", e)
        db.session.rollback()
        return jsonify({
            'message': 'An error occurred while creating the order item',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR


# ============================================================
# ✅ UPDATE ORDER ITEM (e.g., quantity)
# ============================================================
@order_item.route('/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_order_item(item_id):
    data = request.get_json()
    quantity = data.get('quantity')

    # Validation
    if quantity is None:
        return jsonify({'message': 'Quantity is required'}), HTTP_400_BAD_REQUEST
    if quantity <= 0:
        return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

    try:
        item = OrderItem.query.get(item_id)
        if not item:
            return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

        product = Product.query.get(item.product_id)
        if not product:
            return jsonify({'message': 'Associated product not found'}), HTTP_404_NOT_FOUND

        item.quantity = quantity
        item.price = product.price * quantity

        db.session.commit()

        return jsonify({
            'message': 'Order item updated successfully',
            'order_item': {
                'id': item.id,
                'order_id': item.order_id,
                'product_id': item.product_id,
                'quantity': item.quantity,
                'price': item.price
            }
        }), HTTP_200_OK

    except Exception as e:
        print("Error:", e)
        db.session.rollback()
        return jsonify({
            'message': 'An error occurred while updating the order item',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR


# ============================================================
# ✅ DELETE ORDER ITEM
# ============================================================
@order_item.route('/<int:item_id>', methods=['DELETE'])
@jwt_required()
def delete_order_item(item_id):
    try:
        item = OrderItem.query.get(item_id)
        if not item:
            return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

        db.session.delete(item)
        db.session.commit()

        return jsonify({'message': 'Order item deleted successfully'}), HTTP_200_OK

    except Exception as e:
        print("Error:", e)
        db.session.rollback()
        return jsonify({
            'message': 'An error occurred while deleting the order item',
            'error': str(e)
        }), HTTP_500_INTERNAL_SERVER_ERROR



# from flask import Blueprint, request, jsonify
# from app.models.order_item import OrderItem
# from app.models.order import Order
# from app.models.product import Product
# from app.extensions import db
# from flask_jwt_extended import jwt_required, get_jwt_identity
# from app.status_codes import (
#     HTTP_200_OK, HTTP_201_CREATED,
#     HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND,
#     HTTP_500_INTERNAL_SERVER_ERROR
# )

# order_item = Blueprint('order_item', __name__, url_prefix='/api/order-items')

# # ============================================================
# # ✅ GET ALL ORDER ITEMS (admin or reporting purpose)
# # ============================================================
# @order_item.route('/', methods=['GET'])
# @jwt_required()
# def get_all_order_items():
#     try:
#         items = OrderItem.query.all()
#         if not items:
#             return jsonify({'message': 'No order items found'}), HTTP_404_NOT_FOUND

#         items_list = [{
#             'id': item.id,
#             'order_id': item.order_id,
#             'product_id': item.product_id,
#             'quantity': item.quantity,
#             'price': item.price
#         } for item in items]

#         return jsonify({'order_items': items_list}), HTTP_200_OK

#     except Exception as e:
#         print("Error:", e)
#         return jsonify({'message': 'An error occurred while fetching order items', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # ============================================================
# # ✅ GET ORDER ITEMS FOR A SPECIFIC ORDER
# # ============================================================
# @order_item.route('/order/<int:order_id>', methods=['GET'])
# @jwt_required()
# def get_order_items(order_id):
#     try:
#         items = OrderItem.query.filter_by(order_id=order_id).all()
#         if not items:
#             return jsonify({'message': 'No items found for this order'}), HTTP_404_NOT_FOUND

#         items_list = [{
#             'id': item.id,
#             'order_id': item.order_id,
#             'product_id': item.product_id,
#             'quantity': item.quantity,
#             'price': item.price
#         } for item in items]

#         return jsonify({'order_items': items_list}), HTTP_200_OK

#     except Exception as e:
#         print("Error:", e)
#         return jsonify({'message': 'An error occurred while fetching order items', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # ============================================================
# # ✅ GET A SINGLE ORDER ITEM
# # ============================================================
# @order_item.route('/<int:item_id>', methods=['GET'])
# @jwt_required()
# def get_single_order_item(item_id):
#     try:
#         item = OrderItem.query.get(item_id)
#         if not item:
#             return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

#         return jsonify({
#             'order_item': {
#                 'id': item.id,
#                 'order_id': item.order_id,
#                 'product_id': item.product_id,
#                 'quantity': item.quantity,
#                 'price': item.price
#             }
#         }), HTTP_200_OK

#     except Exception as e:
#         print("Error:", e)
#         return jsonify({'message': 'An error occurred while fetching the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # ============================================================
# # ✅ CREATE ORDER ITEM
# # ============================================================
# @order_item.route('/', methods=['POST'])
# @jwt_required()
# def create_order_item():
#     data = request.get_json()
#     order_id = data.get('order_id')
#     product_id = data.get('product_id')
#     quantity = data.get('quantity')

#     if not order_id or not product_id or not quantity:
#         return jsonify({'message': 'Order ID, Product ID, and quantity are required'}), HTTP_400_BAD_REQUEST

#     try:
#         order = Order.query.get(order_id)
#         product = Product.query.get(product_id)

#         if not order:
#             return jsonify({'message': 'Order not found'}), HTTP_404_NOT_FOUND
#         if not product:
#             return jsonify({'message': 'Product not found'}), HTTP_404_NOT_FOUND
#         if quantity <= 0:
#             return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

#         price = product.price * quantity

#         new_item = OrderItem(
#             order_id=order_id,
#             product_id=product_id,
#             quantity=quantity,
#             price=price
#         )

#         db.session.add(new_item)
#         db.session.commit()

#         return jsonify({
#             'message': 'Order item created successfully',
#             'order_item': {
#                 'id': new_item.id,
#                 'order_id': new_item.order_id,
#                 'product_id': new_item.product_id,
#                 'quantity': new_item.quantity,
#                 'price': new_item.price
#             }
#         }), HTTP_201_CREATED

#     except Exception as e:
#         print("Error:", e)
#         db.session.rollback()
#         return jsonify({'message': 'An error occurred while creating the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # ============================================================
# # ✅ UPDATE ORDER ITEM (e.g., quantity)
# # ============================================================
# @order_item.route('/<int:item_id>', methods=['PUT'])
# @jwt_required()
# def update_order_item(item_id):
#     data = request.get_json()
#     quantity = data.get('quantity')

#     if quantity is None:
#         return jsonify({'message': 'Quantity is required'}), HTTP_400_BAD_REQUEST
#     if quantity <= 0:
#         return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

#     try:
#         item = OrderItem.query.get(item_id)
#         if not item:
#             return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

#         product = Product.query.get(item.product_id)
#         if not product:
#             return jsonify({'message': 'Associated product not found'}), HTTP_404_NOT_FOUND

#         item.quantity = quantity
#         item.price = product.price * quantity

#         db.session.commit()

#         return jsonify({
#             'message': 'Order item updated successfully',
#             'order_item': {
#                 'id': item.id,
#                 'order_id': item.order_id,
#                 'product_id': item.product_id,
#                 'quantity': item.quantity,
#                 'price': item.price
#             }
#         }), HTTP_200_OK

#     except Exception as e:
#         print("Error:", e)
#         db.session.rollback()
#         return jsonify({'message': 'An error occurred while updating the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# # ============================================================
# # ✅ DELETE ORDER ITEM
# # ============================================================
# @order_item.route('/<int:item_id>', methods=['DELETE'])
# @jwt_required()
# def delete_order_item(item_id):
#     try:
#         item = OrderItem.query.get(item_id)
#         if not item:
#             return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

#         db.session.delete(item)
#         db.session.commit()

#         return jsonify({'message': 'Order item deleted successfully'}), HTTP_200_OK

#     except Exception as e:
#         print("Error:", e)
#         db.session.rollback()
#         return jsonify({'message': 'An error occurred while deleting the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR




# # from flask import Blueprint, request, jsonify
# # from app.models.order_item import OrderItem
# # from app.models.order import Order
# # from app.models.product import Product
# # from app.extensions import db
# # from flask_jwt_extended import jwt_required, get_jwt_identity
# # from app.status_codes import (
# #     HTTP_200_OK, HTTP_201_CREATED,
# #     HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND,
# #     HTTP_500_INTERNAL_SERVER_ERROR
# # )


# # order_item = Blueprint('order_item', __name__, url_prefix='/api/order-items')

# # # Get all items for a specific order
# # @order_item.route('/order/<int:order_id>', methods=['GET'])
# # @jwt_required()
# # def get_order_items(order_id):

# #     #Optionnal verify ownersip of the order needed
# #     try:
# #         items = OrderItem.query.filter_by(order_id=order_id).all()
# #         if not items:
# #             return jsonify({'message': 'No items found for this order'}), HTTP_404_NOT_FOUND

# #         items_list = [{
# #             'id': item.id,
# #             'order_id': item.order_id,
# #             'product_id': item.product_id,
# #             'quantity': item.quantity,
# #             'price': item.price
# #         } for item in items]

# #         return jsonify({'order_items': items_list}), HTTP_200_OK

# #     except Exception as e:
# #         print("Error:", e)
# #         return jsonify({'message': 'An error occurred while fetching order items', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    

# #     # create an order item(usually done inside order creation)
# # @order_item.route('/', methods=['POST'])
# # @jwt_required()
# # def create_order_item():
# #     data = request.get_json()
# #     price = data.get('price')
# #     order_id = data.get('order_id')
# #     product_id = data.get('product_id')
# #     quantity = data.get('quantity')

# #     if not order_id or not product_id or not quantity:
# #         return jsonify({'message': 'Order ID, Product ID, and quantity are required'}), HTTP_400_BAD_REQUEST

# #     try:
# #         order = Order.query.get(order_id)
# #         product = Product.query.get(product_id)

# #         if not order:
# #             return jsonify({'message': 'Order not found'}), HTTP_404_NOT_FOUND
# #         if not product:
# #             return jsonify({'message': 'Product not found'}), HTTP_404_NOT_FOUND
# #         if quantity <= 0:
# #             return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

# #         price = product.price * quantity

# #         new_item = OrderItem(
# #             order_id=order_id,
# #             product_id=product_id,
# #             quantity=quantity,
# #             price=price
# #         )

# #         db.session.add(new_item)
# #         db.session.commit()

# #         return jsonify({
# #             'message': 'Order item created successfully',
# #             'order_item': {
# #                 'id': new_item.id,
# #                 'order_id': new_item.order_id,
# #                 'product_id': new_item.product_id,
# #                 'quantity': new_item.quantity,
# #                 'price': new_item.price
# #             }
# #         }), HTTP_201_CREATED

# #     except Exception as e:
# #         print("Error:", e)
# #         db.session.rollback()
# #         return jsonify({'message': 'An error occurred while creating the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    
# #     # update an order item (e.g., change quantity)
# # @order_item.route('/<int:item_id>', methods=['PUT'])
# # @jwt_required()
# # def update_order_item(item_id):
# #     data = request.get_json()
# #     quantity = data.get('quantity')

# #     if quantity is None:
# #         return jsonify({'message': 'Quantity is required'}), HTTP_400_BAD_REQUEST
# #     if quantity <= 0:
# #         return jsonify({'message': 'Quantity must be greater than zero'}), HTTP_400_BAD_REQUEST

# #     try:
# #         item = order_item.query.get(item_id)
# #         if not item:
# #             return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

# #         product = Product.query.get(item.product_id)
# #         if not product:
# #             return jsonify({'message': 'Associated product not found'}), HTTP_404_NOT_FOUND

# #         item.quantity = quantity
# #         item.price = product.price * quantity

# #         db.session.commit()

# #         return jsonify({
# #             'message': 'Order item updated successfully',
# #             'order_item': {
# #                 'id': item.id,
# #                 'order_id': item.order_id,
# #                 'product_id': item.product_id,
# #                 'quantity': item.quantity,
# #                 'price': item.price
# #             }
# #         }), HTTP_200_OK

# #     except Exception as e:
# #         print("Error:", e)
# #         db.session.rollback()
# #         return jsonify({'message': 'An error occurred while updating the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    
# #     # delete an order item
# # @order_item.route('/<int:item_id>', methods=['DELETE'])
# # @jwt_required()
# # def delete_order_item(item_id):
# #     try:
# #         item = OrderItem.query.get(item_id)
# #         if not item:
# #             return jsonify({'message': 'Order item not found'}), HTTP_404_NOT_FOUND

# #         db.session.delete(item)
# #         db.session.commit()

# #         return jsonify({'message': 'Order item deleted successfully'}), HTTP_200_OK

# #     except Exception as e:
# #         print("Error:", e)
# #         db.session.rollback()
# #         return jsonify({'message': 'An error occurred while deleting the order item', 'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR