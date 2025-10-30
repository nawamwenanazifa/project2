from flask import Blueprint, request, jsonify
from app.status_codes import (
    HTTP_400_BAD_REQUEST, HTTP_409_CONFLICT, HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_200_OK, HTTP_401_UNAUTHORIZED, HTTP_201_CREATED
)

from app.models.user import User
from app.extensions import db, bcrypt
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
import validators

auth = Blueprint('auth', __name__, url_prefix='/api/auth')

# USER REGISTRATION
@auth.route('/register', methods=['POST'])
def register_user():
    data = request.json

    name = data.get('name')
    email = data.get('email')
    contact = data.get('contact')
    password = data.get('password')
    user_type = data.get('user_type', 'customer')  # Default to 'customer' if not provided

    if not name or not email or not contact or not password or not user_type:
        return jsonify({'message': 'All fields are required'}), HTTP_400_BAD_REQUEST

    if not validators.email(email):
        return jsonify({'message': 'Invalid email format'}), HTTP_400_BAD_REQUEST

    if User.query.filter_by(email=email).first():
        return jsonify({'message': 'Email already registered'}), HTTP_409_CONFLICT

    try:
        hashed_password = bcrypt.generate_password_hash(password)

        new_user = User(
            name=name,
            email=email,
            contact=contact,
            password=hashed_password,
            user_type=user_type
        )

        db.session.add(new_user)
        db.session.commit()

        return jsonify({
            "message": f"{new_user.name} registered successfully as {new_user.user_type}.",
            "user": {
                "user_id": new_user.user_id,
                "name": new_user.name,
                "email": new_user.email,
                "contact": new_user.contact,
                "user_type": new_user.user_type
            }

        }), HTTP_201_CREATED
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# USER LOGIN
@auth.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({'message': 'Email and password are required'}), HTTP_400_BAD_REQUEST

    user = User.query.filter_by(email=email).first()

    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify({'message': 'Invalid email or password'}), HTTP_401_UNAUTHORIZED

    access_token = create_access_token(identity={'user_id': user.user_id, 'user_type': user.user_type})
    refresh_token = create_refresh_token(identity={'user_id': user.user_id, 'user_type': user.user_type})

    return jsonify({
        'message': f'Welcome back, {user.name}',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': {
            'user_id': user.user_id,
            'name': user.name,
            'email': user.email,
            'contact': user.contact,
            'user_type': user.user_type
        }
    }), HTTP_200_OK


# BASIC LOGOUT
@auth.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    jti = get_jwt()["jti"]
    jwt_blacklist.add(jti)
    return jsonify({"message": "Logout successful"}), HTTP_200_OK



#  Added the missing CRUD-related and security features below


# Initialize a simple in-memory blacklist
jwt_blacklist = set()

# REFRESH TOKEN ENDPOINT
@auth.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    new_access_token = create_access_token(identity=identity)
    return jsonify({"access_token": new_access_token}), HTTP_200_OK


# LOGOUT REFRESH TOKEN
@auth.route('/logout-refresh', methods=['POST'])
@jwt_required(refresh=True)
def logout_refresh():
    jti = get_jwt()["jti"]
    jwt_blacklist.add(jti)
    return jsonify({"message": "Refresh token revoked"}), HTTP_200_OK


# TOKEN BLACKLIST CHECKER
from app.extensions import jwt  # make sure jwt is imported in your extensions.py

@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    return jwt_payload["jti"] in jwt_blacklist



# from flask import Blueprint, request, jsonify
# from app.status_codes import (
#     HTTP_400_BAD_REQUEST, HTTP_409_CONFLICT, HTTP_500_INTERNAL_SERVER_ERROR,
#     HTTP_200_OK, HTTP_401_UNAUTHORIZED, HTTP_201_CREATED
# )

# from app.models.user import User
# from app.extensions import db, bcrypt
# from flask_jwt_extended import (
#     create_access_token, create_refresh_token, 
# jwt_required, get_jwt_identity
# )
# import validators


# auth = Blueprint('auth', __name__, url_prefix='/api/auth')

# # USER REGISTRATION
# @auth.route('/register', methods=['POST'])
# def register_user():
#     data = request.json

#     name = data.get('name')
#     email = data.get('email')
#     contact = data.get('contact')
#     password = data.get('password')
#     user_type = data.get('user_type', 'customer')  # Default to 'customer' if not provided

#     # Validation

#     if not name or not email or not contact or not password or not user_type:
#         return jsonify({'message': 'All fields are required'}), HTTP_400_BAD_REQUEST

#     if not validators.email(email):
#         return jsonify({'message': 'Invalid email format'}), HTTP_400_BAD_REQUEST

#     if User.query.filter_by(email=email).first():
#         return jsonify({'message': 'Email already registered'}), HTTP_409_CONFLICT

    
#     try:
#         hashed_password = bcrypt.generate_password_hash(password)

#         new_user = User(
#          name=name,
#          email=email,
#          contact=contact,
#          password=hashed_password,
#          user_type=user_type
#          )

#         db.session.add(new_user)
#         db.session.commit()

#         return jsonify({
#             "message": f"{new_user.name} registered successfully as {new_user.user_type}.",
#             "user": {
#                 "user_id": new_user.user_id,
#                 "name": new_user.name,
#                 "email": new_user.email,
#                 "contact": new_user.contact,
#                 "user_type": new_user.user_type
#             }

#         }) , HTTP_201_CREATED
#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    


#     # USER LOGIN
# @auth.route('/login', methods=['POST'])
# def login():
#     data = request.get_json()

#     email = data.get('email')
#     password = data.get('password')

#     if not email or not password:
#         return jsonify({'message': 'Email and password are required'}), HTTP_400_BAD_REQUEST

#     user = User.query.filter_by(email=email).first()

#     if not user or not bcrypt.check_password_hash(user.password, password):
#         return jsonify({'message': 'Invalid email or password'}), HTTP_401_UNAUTHORIZED

#     access_token = create_access_token(identity={'user_id': user.user_id, 'user_type': user.user_type})
#     refresh_token = create_refresh_token(identity={'user_id': user.user_id, 'user_type': user.user_type})

#     return jsonify({
#         'message': f'Welcome back, {user.name}',
#         'access_token': access_token,
#         'refresh_token': refresh_token,
#         'user': {
#             'user_id': user.user_id,
#             'name': user.name,
#             'email': user.email,
#             'contact': user.contact,
#             'user_type': user.user_type
#         }
#     }), HTTP_200_OK

# #LOGOUT (Basic)
# @auth.route('/logout', methods=['POST'])
# @jwt_required()
# def logout():
#     return jsonify({"message": "Logout successful"}), HTTP_200_OK






    