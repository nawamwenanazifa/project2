from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models.category import Category
from app.models.user import User
from app.status_codes import (
    HTTP_200_OK, HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND, HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR, HTTP_403_FORBIDDEN
)
from flask_jwt_extended import jwt_required, get_jwt_identity

category = Blueprint('category', __name__, url_prefix='/api/categories')


# -------------------------------
# CREATE CATEGORY
# -------------------------------
@category.route('/create-category', methods=['POST'])
@jwt_required()
def create_category():
    try:
        identity = get_jwt_identity()
        current_user_id = identity.get('user_id')
        current_user = User.query.get(current_user_id)

        if not current_user or current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can create categories'}), HTTP_403_FORBIDDEN

        data = request.get_json()
        name = data.get('name')
        description = data.get('description', '')

        if not name:
            return jsonify({'message': 'Category name is required'}), HTTP_400_BAD_REQUEST

        if Category.query.filter_by(name=name).first():
            return jsonify({'message': 'Category with this name already exists'}), HTTP_409_CONFLICT

        new_category = Category(name=name, description=description)
        db.session.add(new_category)
        db.session.commit()

        return jsonify({
            'message': 'Category created successfully',
            'category': {
                'id': new_category.category_id,
                'name': new_category.name,
                'description': new_category.description
            }
        }), HTTP_200_OK

    except Exception as e:
        print(e)
        return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR


# -------------------------------
# GET ALL CATEGORIES
# -------------------------------
@category.route('/', methods=['GET'])
def get_categories():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        search = request.args.get('search', '')

        query = Category.query
        if search:
            query = query.filter(Category.name.ilike(f'%{search}%'))

        paginated = query.paginate(page=page, per_page=per_page, error_out=False)
        categories = [{
            'id': cat.category_id,
            'name': cat.name,
            'description': cat.description,
            'created_at': cat.created_at
        } for cat in paginated.items]

        return jsonify({
            'message': 'Categories retrieved successfully',
            'total': paginated.total,
            'page': paginated.page,
            'pages': paginated.pages,
            'categories': categories
        }), HTTP_200_OK

    except Exception as e:
        print(e)
        return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR


# -------------------------------
# GET SINGLE CATEGORY
# -------------------------------
@category.route('/<int:category_id>', methods=['GET'])
def get_category(category_id):
    try:
        category_obj = Category.query.get_or_404(category_id)

        products = [{
            'id': p.product_id,
            'name': p.name,
            'price': p.price,
            'description': p.description,
            'created_at': p.created_at
        } for p in category_obj.products]

        return jsonify({
            'id': category_obj.category_id,
            'name': category_obj.name,
            'description': category_obj.description,
            'created_at': category_obj.created_at,
            'products': products
        }), HTTP_200_OK

    except Exception as e:
        print(e)
        return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR


# -------------------------------
# UPDATE CATEGORY
# -------------------------------
@category.route('/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_category(category_id):
    try:
        identity = get_jwt_identity()
        current_user_id = identity.get('user_id')
        current_user = User.query.get(current_user_id)

        if not current_user or current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can update categories'}), HTTP_403_FORBIDDEN

        category_obj = Category.query.get_or_404(category_id)
        data = request.get_json()

        category_obj.name = data.get('name', category_obj.name)
        category_obj.description = data.get('description', category_obj.description)
        db.session.commit()

        return jsonify({
            'message': 'Category updated successfully',
            'category': {
                'id': category_obj.category_id,
                'name': category_obj.name,
                'description': category_obj.description
            }
        }), HTTP_200_OK

    except Exception as e:
        print(e)
        return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR


# -------------------------------
# DELETE CATEGORY
# -------------------------------
@category.route('/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    try:
        identity = get_jwt_identity()
        current_user_id = identity.get('user_id')
        current_user = User.query.get(current_user_id)

        if not current_user or current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can delete categories'}), HTTP_403_FORBIDDEN

        category_obj = Category.query.get_or_404(category_id)
        db.session.delete(category_obj)
        db.session.commit()

        return jsonify({'message': 'Category deleted successfully'}), HTTP_200_OK

    except Exception as e:
        print(e)
        return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR



# from flask import Blueprint, request, jsonify
# from app.extensions import db
# from app.models.category import Category
# from app.status_codes import (
#     HTTP_200_OK, HTTP_400_BAD_REQUEST,
#     HTTP_404_NOT_FOUND, HTTP_409_CONFLICT, HTTP_500_INTERNAL_SERVER_ERROR,HTTP_403_FORBIDDEN

# )
# from flask_jwt_extended import jwt_required
# from flask_jwt_extended import get_jwt_identity
# from app.models.user import User


# category = Blueprint('category', __name__, url_prefix='/api/categories')


# # Create a new category
# @category.route('/create-category', methods=['POST'])
# @jwt_required()
# def create_category():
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
        

#         if current_user.user_type not in ['admin', 'super_admin']:
#             return jsonify({'error': 'Only admins can create categories'}), HTTP_403_FORBIDDEN

#         data = request.get_json()
#         name = data.get('name')
#         description = data.get('description')

#         if not name:
#             return jsonify({'message': 'Category name is required'}), HTTP_400_BAD_REQUEST

#         if Category.query.filter_by(name=name).first():
#             return jsonify({'message': 'Category with this name already exists'}), HTTP_409_CONFLICT

#         new_category = Category(name=name, description=description)
#         db.session.add(new_category)
#         db.session.commit()

#         return jsonify({
#             'message': 'Category created successfully',
#             'category': {
#                 'id': new_category.id,
#                 'name': new_category.name,
#                 'description': new_category.description
#             }
#         }), HTTP_200_OK

#     except Exception as e:
#         print(e)
#         return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR
    

# # Get all categories
# @category.route('/', methods=['GET'])
# def get_categories():
#     try:
#         #Query parameters
#         page = int(request.args.get('page', 1))
#         per_page = int(request.args.get('per_page', 10))
#         search = request.args.get('search', '')

#         query = Category.query

#         if search:
#             query = query.filter(Category.name.ilike(f'%{search}%'))

#         # Apply search filter if present
#         if search:
#             query = query.filter(Category.name.ilike(f'%{search}%'))
        
#         # Apply pagination
#         paginated_categories = query.paginate(page=page, per_page=per_page, error_out=False)


#         result = [{
#     'id': cat.category_id,
#     'name': cat.name,
#     'description': cat.description,
#     'created_at': cat.created_at
# } for cat in paginated_categories.items]


#         return jsonify({''
#              'message' : 'Categories retrieved successfully',
#              'total': paginated_categories.total,
#              'page': paginated_categories.page,
#              'pages': paginated_categories.pages,
#               'categories': result
#               }), HTTP_200_OK
    

               
#     except Exception as e:
#       return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR
    


#     # Get a single category by ID
# @category.route('/<int:category_id>', methods=['GET'])
# def get_category(category_id):
#     try:
#         category = Category.query.get_or_404(category_id)

#         # Include all products under this category

#         product_data = [{
#             'id': product_data.category_id,
#             'name': product_data.name,
#             'price': product_data.price,
#             'description': product_data.description,
#             'created_at': product_data.created_at
#         } for product_data in category.products]

#         return jsonify({
#                 'id': category.category_id,
#                 'name': category.name,
#                 'description': category.description,
#                 'created_at': category.created_at,
#                 'products': list(product_data)
#         }), HTTP_200_OK
    
#     except Exception as e:
#         return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR
    
# # Update a category
# @category.route('/<int:category_id>', methods=['PUT'])
# @jwt_required()
# def update_category(category_id):
#     try:
    
#         current_user = User.query.get(get_jwt_identity())

#         if current_user.user_type not in ['admin', 'super_admin']:
#             return jsonify({'error': 'Only admins can update categories'}), HTTP_403_FORBIDDEN

#         category = Category.query.get_or_404(category_id)
#         data = request.get_json()

#         name = data.get('name')
#         description = data.get('description')

    
#         db.session.commit()

#         return jsonify({
#             'message': 'Category updated successfully',
#             'category': {
#                 'id': category.category_id,
#                 'name': category.name,
#                 'description': category.description
#             }
#         }), HTTP_200_OK

#     except Exception as e:
#         return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR


# # Delete a category
# @category.route('/<int:category_id>', methods=['DELETE'])
# @jwt_required()
# def delete_category(category_id):
#     try:
#         current_user = User.query.get(get_jwt_identity())

#         if current_user.user_type not in ['admin', 'super_admin']:
#             return jsonify({'error': 'Only admins can delete categories'}), HTTP_403_FORBIDDEN

#         category = Category.query.get_or_404(category_id)

#         db.session.delete(category)
#         db.session.commit()

#         return jsonify({'message': 'Category deleted successfully'}), HTTP_200_OK

#     except Exception as e:
#         return jsonify({'message': 'Internal server error'}), HTTP_500_INTERNAL_SERVER_ERROR
