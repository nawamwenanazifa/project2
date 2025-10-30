from flask import Blueprint, request, jsonify
from app.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_401_UNAUTHORIZED,
    HTTP_201_CREATED,
    HTTP_403_FORBIDDEN,
    HTTP_200_OK,
    HTTP_404_NOT_FOUND
)
import validators
from app.models.user import User
#from app.models.bookings import Booking
from app.extensions import db, bcrypt
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash
from sqlalchemy import or_

# users blueprint
user = Blueprint('user', __name__, url_prefix='/api/users')

# ===============================
# ✅ CREATE ADMIN USER
# ===============================
@user.route('/create-admin', methods=['POST'])
@jwt_required()
def create_admin():
    try:
        # Get logged-in user identity
        identity = get_jwt_identity()
        current_user_id = identity.get('user_id')
        current_user = User.query.filter_by(user_id=current_user_id).first()

        # Only super admins can create admins
        if current_user.user_type != 'super_admin':
            return jsonify({'error': 'Only super admins can create admin users'}), HTTP_403_FORBIDDEN

        data = request.json
        name = data.get('name')
        email = data.get('email')
        contact = data.get('contact')
        password = data.get('password')

        # Validation
        if not name or not email or not contact or not password:
            return jsonify({'message': 'All fields are required'}), HTTP_400_BAD_REQUEST

        if not validators.email(email):
            return jsonify({'message': 'Invalid email format'}), HTTP_400_BAD_REQUEST

        if User.query.filter_by(email=email).first():
            return jsonify({'message': 'Email already registered'}), HTTP_409_CONFLICT

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

        new_admin = User(
            name=name,
            email=email,
            contact=contact,
            password=hashed_password,
            user_type='admin'
        )

        db.session.add(new_admin)
        db.session.commit()

        return jsonify({
            "message": f"{new_admin.name} registered successfully as {new_admin.user_type}.",
            "user": {
                "user_id": new_admin.user_id,
                "name": new_admin.name,
                "email": new_admin.email,
                "contact": new_admin.contact,
                "user_type": new_admin.user_type
            }
        }), HTTP_201_CREATED

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ CREATE GUEST USER
# ===============================
@user.route('/create-guest', methods=['POST'])
def create_guest_user():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    contact = data.get('contact')
    password = data.get('password')

    hashed_password = generate_password_hash(password)

    guest_user = User(
        name=name,
        email=email,
        contact=contact,
        password=hashed_password,
        user_type='guest'
    )

    try:
        db.session.add(guest_user)
        db.session.commit()

        return jsonify({
            "message": "Guest user created successfully.",
            "user": {
                "user_id": guest_user.user_id,
                "name": guest_user.name,
                "email": guest_user.email,
                "contact": guest_user.contact,
                "user_type": guest_user.user_type
            }
        }), HTTP_201_CREATED
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Failed to create guest user", "details": str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ GET ALL USERS
# ===============================
@user.route('/all', methods=['GET'])
@jwt_required()
def get_all_users():
    try:
        all_users = User.query.all()
        users_data = []

        for u in all_users:
            users_data.append({
                'user_id': u.user_id,
                'name': u.name,
                'email': u.email,
                'contact': u.contact,
                'user_type': u.user_type,
                'created_at': u.created_at
            })

        return jsonify({
            'message': 'All users retrieved successfully',
            'total_users': len(users_data),
            'users': users_data
        }), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ GET USER BY ID
# ===============================
@user.route('/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    try:
        u = User.query.filter_by(user_id=user_id).first()

        if not u:
            return jsonify({'error': 'User not found'}), HTTP_404_NOT_FOUND

        # Retrieve user's bookings if any
        bookings = []
        if hasattr(u, 'bookings'):
            bookings = [{
                'id': b.id,
                'booking_status': b.booking_status,
                'amount': b.amount,
                'booking_date': b.booking_date,
                'start_time': b.start_time,
                'end_time': b.end_time,
                'user_id': b.user_id,
                'service_id': b.service_id
            } for b in u.bookings]

        return jsonify({
            'message': 'User retrieved successfully',
            'user': {
                'user_id': u.user_id,
                'name': u.name,
                'email': u.email,
                'contact': u.contact,
                'user_type': u.user_type,
                'created_at': u.created_at,
                'bookings': bookings
            }
        }), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ UPDATE USER DETAILS
# ===============================
@user.route('/update/<int:user_id>', methods=['PUT', 'PATCH'])
@jwt_required()
def update_user(user_id):
    try:
        current_user = get_jwt_identity()
        logged_in_user = User.query.filter_by(user_id=current_user['user_id']).first()
        u = User.query.filter_by(user_id=user_id).first()

        if not u:
            return jsonify({'error': 'User not found'}), HTTP_404_NOT_FOUND

        if logged_in_user.user_type != 'admin' and u.user_id != current_user['user_id']:
            return jsonify({'error': 'Unauthorized action'}), HTTP_401_UNAUTHORIZED

        data = request.get_json()

        u.name = data.get('name', u.name)
        u.email = data.get('email', u.email)
        u.contact = data.get('contact', u.contact)
        u.user_type = data.get('user_type', u.user_type)

        if 'password' in data:
            hashed_password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
            u.password = hashed_password

        db.session.commit()

        return jsonify({
            'message': f'{u.name} details updated successfully',
            'user': {
                'user_id': u.user_id,
                'name': u.name,
                'email': u.email,
                'contact': u.contact,
                'user_type': u.user_type
            }
        }), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ DELETE USER
# ===============================
@user.route('/delete/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    try:
        current_user = get_jwt_identity()
        logged_in_user = User.query.filter_by(user_id=current_user['user_id']).first()
        u = User.query.filter_by(user_id=user_id).first()

        if not u:
            return jsonify({'error': 'User not found'}), HTTP_404_NOT_FOUND

        if logged_in_user.user_type != 'admin' and u.user_id != current_user['user_id']:
            return jsonify({'error': 'Unauthorized action'}), HTTP_401_UNAUTHORIZED

        Booking.query.filter_by(user_id=u.user_id).delete()
        db.session.delete(u)
        db.session.commit()

        return jsonify({'message': f'{u.name} and associated bookings deleted successfully'}), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ===============================
# ✅ SEARCH USERS BY NAME (customers)
# ===============================
@user.route('/search', methods=['GET'])
@jwt_required()
def search_users():
    try:
        search_query = request.args.get('query')
        if not search_query:
            return jsonify({'error': 'No query parameter provided'}), HTTP_400_BAD_REQUEST

        users_found = User.query.filter(
            (User.name.ilike(f"%{search_query}%")) & (User.user_type.ilike('customer'))
        ).all()

        if len(users_found) == 0:
            return jsonify({'message': 'No users found'}), HTTP_404_NOT_FOUND

        users_data = []
        for u in users_found:
            user_info = {
                'user_id': u.user_id,
                'name': u.name,
                'email': u.email,
                'contact': u.contact,
                'user_type': u.user_type,
                'created_at': u.created_at,
                'bookings': []
            }

            if hasattr(u, 'bookings'):
                user_info['bookings'] = [{
                    'id': b.id,
                    'booking_status': b.booking_status,
                    'amount': b.amount,
                    'booking_date': b.booking_date,
                    'start_time': b.start_time,
                    'end_time': b.end_time,
                    'user_id': b.user_id,
                    'service_id': b.service_id
                } for b in u.bookings]

            users_data.append(user_info)

        return jsonify({
            'message': f'Users with name containing "{search_query}" retrieved successfully',
            'total_results': len(users_data),
            'users': users_data
        }), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR




# from flask import Blueprint, request, jsonify
# from app.status_codes import (
#     HTTP_400_BAD_REQUEST,
#     HTTP_409_CONFLICT,
#     HTTP_500_INTERNAL_SERVER_ERROR,
#     HTTP_401_UNAUTHORIZED,
#     HTTP_201_CREATED,
#     HTTP_403_FORBIDDEN
# )
# import validators
# from app.models.user import User
# from app.extensions import db, bcrypt
# from flask_jwt_extended import jwt_required, get_jwt_identity
# from werkzeug.security import generate_password_hash, check_password_hash

# # users blueprint
# user = Blueprint('user', __name__, url_prefix='/api/users')


# # Users Admin endpoint
# @user.route('/create-admin', methods=['POST'])
# @jwt_required()
# def create_admin():
#     try:
#         # Getting the id of the currently logged in user
#         identity = get_jwt_identity()
#         # To check for the reults (a dictionary) of using the get_jwt_identity() function
#         print("JWT identity:", identity)

#         # getting the id of the curently logged in user
#         current_user_id = identity.get('user_id')
        
#         # Checking for and storing the id of the currently logged in user
#         current_user = User.query.filter_by(user_id=current_user_id).first()
#         # print("Current user:", current_user)

#         if current_user.user_type != 'super_admin':
#             return jsonify({'error': 'Only super admins can create admin users'}), HTTP_403_FORBIDDEN
        
         
#         data = request.json
#         # print("Received:", data)

#         name = data.get('name')
#         email = data.get('email')
#         contact = data.get('contact')
#         password = data.get('password')

#         # Validation
#         if not name or not email or not contact or not password:
#             return jsonify({'message': 'All fields are required'}), HTTP_400_BAD_REQUEST

#         if not validators.email(email):
#             return jsonify({'message': 'Invalid email format'}), HTTP_400_BAD_REQUEST

#         if User.query.filter_by(email=email).first():
#             return jsonify({'message': 'Email already registered'}), HTTP_409_CONFLICT

#         hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

#         new_admin = User(
#             name=name,
#             email=email,
#             contact=contact,
#             password=hashed_password,
#             user_type='admin'
#         )

#         db.session.add(new_admin)
#         db.session.commit()

#         return jsonify({
#             "message": f"{new_admin.name} registered successfully as {new_admin.user_type}.",
#             "user": {
#                 "user_id": new_admin.user_id,
#                 "name": new_admin.name,
#                 "email": new_admin.email,
#                 "contact": new_admin.contact,
#                 "user_type": new_admin.user_type
#             }
#         }), HTTP_201_CREATED

#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR

# # ✅ Guest user endpoint (moved out of create_admin)
# @user.route('/create-guest', methods=['POST'])
# def create_guest_user():
#     data = request.get_json()

#     name = data.get('name')
#     email = data.get('email')
#     contact = data.get('contact')
#     password = data.get('password')

#     hashed_password = generate_password_hash(password) 

#     guest_user = User(
#         name=name,
#         email=email,
#         contact=contact,
#         password=hashed_password,
#         user_type='guest'
#     )

#     try:
#         db.session.add(guest_user)
#         db.session.commit()

#         return jsonify({
#             "message": "Guest user created successfully.",
#             "user": {
#                 "user_id": guest_user.user_id,
#                 "name": guest_user.name,
#                 "email": guest_user.email,
#                 "contact": guest_user.contact,
#                 "user_type": guest_user.user_type
#             }
#         }), HTTP_201_CREATED
#     except Exception as e:
#         db.session.rollback()
#         return jsonify({"error": "Failed to create guest user", "details": str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
