from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.product import Product
from app.models.category import Category
from app.models.user import User
from app.status_codes import (
    HTTP_200_OK, HTTP_201_CREATED, HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN, HTTP_404_NOT_FOUND, HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR
)
from sqlalchemy import or_

product_bp = Blueprint('product', __name__, url_prefix='/api/products')

# ------------------ Helper ------------------
def serialize_product(product):
    return {
        "product_id": product.product_id,
        "image_url": product.image_url,
        "name": product.name,
        "brand": product.brand,
        "description": product.description,
        "price": product.price,
        "category": {
            "category_id": product.category.category_id,
            "name": product.category.name,
            "description": product.category.description
        } if product.category else None,
    }

# ------------------ CREATE ------------------
@product_bp.route('/', methods=['POST'])
@jwt_required()
def create_product():
    try:
        current_user = User.query.get(get_jwt_identity())
        if current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can create products'}), HTTP_403_FORBIDDEN

        data = request.get_json()
        if isinstance(data, list):
            return jsonify({'error': 'Use batch upload endpoint for multiple products'}), HTTP_400_BAD_REQUEST

        name = data.get('name')
        price = data.get('price')
        category_id = data.get('category_id')

        if not all([name, price, category_id]):
            return jsonify({'error': 'name, price, and category_id are required'}), HTTP_400_BAD_REQUEST

        if Product.query.filter_by(name=name).first():
            return jsonify({'error': 'Product with this name already exists'}), HTTP_409_CONFLICT

        if not Category.query.get(category_id):
            return jsonify({'error': 'Category does not exist'}), HTTP_404_NOT_FOUND

        product = Product(
            image_url=data.get('image_url'),
            name=name,
            brand=data.get('brand', ''),
            description=data.get('description', ''),
            price=price,
            category_id=category_id
        )

        db.session.add(product)
        db.session.commit()

        return jsonify({'message': 'Product created successfully', 'product': serialize_product(product)}), HTTP_201_CREATED

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ BATCH CREATE ------------------
@product_bp.route('/batch', methods=['POST'])
@jwt_required()
def batch_upload_products():
    try:
        current_user = User.query.get(get_jwt_identity())
        if current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can upload products'}), HTTP_403_FORBIDDEN

        data = request.get_json()
        if not isinstance(data, list):
            return jsonify({'error': 'Expected a list of product objects'}), HTTP_400_BAD_REQUEST

        created = []
        errors = []

        for idx, item in enumerate(data, start=1):
            name = item.get('name')
            price = item.get('price')
            category_id = item.get('category_id')

            if not all([name, price, category_id]):
                errors.append({'item': idx, 'error': 'name, price, and category_id are required'})
                continue

            if Product.query.filter_by(name=name).first():
                errors.append({'item': idx, 'error': f'Product with name {name} already exists'})
                continue

            if not Category.query.get(category_id):
                errors.append({'item': idx, 'error': f'Category with ID {category_id} does not exist'})
                continue

            product = Product(
                image_url=item.get('image_url'),
                name=name,
                brand=item.get('brand', ''),
                description=item.get('description', ''),
                price=price,
                category_id=category_id
            )
            db.session.add(product)
            created.append(product)

        if created:
            db.session.commit()

        return jsonify({
            'message': f'Batch upload completed: {len(created)} created, {len(errors)} errors',
            'created_products': [serialize_product(p) for p in created],
            'errors': errors
        }), HTTP_201_CREATED if created else HTTP_400_BAD_REQUEST

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to upload products', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ READ (ALL with Pagination & Filter) ------------------
@product_bp.route('/', methods=['GET'])
def get_products():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '').strip()
        category_id = request.args.get('category_id')

        query = Product.query.join(Category, isouter=True)

        if search:
            query = query.filter(
                or_(
                    Product.brand.ilike(f'%{search}%'),
                    Product.name.ilike(f'%{search}%'),
                    Category.name.ilike(f'%{search}%')
                )
            )

        if category_id:
            query = query.filter(Product.category_id == category_id)

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        products = pagination.items

        return jsonify({
            'products': [serialize_product(p) for p in products],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }), HTTP_200_OK

    except Exception as e:
        return jsonify({'error': 'Failed to fetch products', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ READ (Single Product by ID) ------------------
@product_bp.route('/<int:product_id>', methods=['GET'])
def get_product_by_id(product_id):
    try:
        product = Product.query.get(product_id)
        if not product:
            return jsonify({'error': 'Product not found'}), HTTP_404_NOT_FOUND
        return jsonify({'product': serialize_product(product)}), HTTP_200_OK
    except Exception as e:
        return jsonify({'error': 'Failed to retrieve product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ SEARCH ------------------
@product_bp.route('/search', methods=['GET'])
def search_products():
    try:
        search_query = request.args.get('query', '')
        if not search_query:
            return jsonify({'error': 'No query parameter provided'}), HTTP_400_BAD_REQUEST

        products = Product.query.join(Category, isouter=True).filter(
            or_(
                Product.name.ilike(f"%{search_query}%"),
                Product.brand.ilike(f"%{search_query}%"),
                Category.name.ilike(f"%{search_query}%")
            )
        ).all()

        if len(products) == 0:
            return jsonify({'message': 'No products found'}), HTTP_404_NOT_FOUND

        return jsonify({
            'message': f'Products matching "{search_query}" retrieved successfully',
            'total_results': len(products),
            'products': [serialize_product(p) for p in products]
        }), HTTP_200_OK

    except Exception as e:
        return jsonify({'error': 'Search failed', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ UPDATE (PUT & PATCH) ------------------
@product_bp.route('/<int:product_id>', methods=['PUT', 'PATCH'])
@jwt_required()
def update_product(product_id):
    try:
        current_user = User.query.get(get_jwt_identity())
        if current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can update products'}), HTTP_403_FORBIDDEN

        product = Product.query.get(product_id)
        if not product:
            return jsonify({'error': 'Product not found'}), HTTP_404_NOT_FOUND

        data = request.get_json()
        name = data.get('name')
        price = data.get('price')
        category_id = data.get('category_id')

        if name and name != product.name:
            if Product.query.filter_by(name=name).first():
                return jsonify({'error': 'Product with this name already exists'}), HTTP_409_CONFLICT
            product.name = name

        if price is not None:
            product.price = price

        if category_id and category_id != product.category_id:
            if not Category.query.get(category_id):
                return jsonify({'error': 'Category does not exist'}), HTTP_404_NOT_FOUND
            product.category_id = category_id

        product.image_url = data.get('image_url', product.image_url)
        product.brand = data.get('brand', product.brand)
        product.description = data.get('description', product.description)

        db.session.commit()
        return jsonify({'message': 'Product updated successfully', 'product': serialize_product(product)}), HTTP_200_OK

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ DELETE ------------------
@product_bp.route('/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    try:
        current_user = User.query.get(get_jwt_identity())
        if current_user.user_type not in ['admin', 'super_admin']:
            return jsonify({'error': 'Only admins can delete products'}), HTTP_403_FORBIDDEN

        product = Product.query.get(product_id)
        if not product:
            return jsonify({'error': 'Product not found'}), HTTP_404_NOT_FOUND

        db.session.delete(product)
        db.session.commit()
        return jsonify({'message': 'Product deleted successfully'}), HTTP_200_OK

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to delete product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR


# ------------------ TEST ENDPOINT ------------------
@product_bp.route('/test', methods=['GET'])
def test_endpoint():
    return jsonify({'message': 'Product endpoint is working!'}), HTTP_200_OK





# from flask import Blueprint, request, jsonify
# from flask_jwt_extended import jwt_required, get_jwt_identity
# from app.extensions import db
# from app.models.product import Product
# from app.models.category import Category
# from app.models.user import User
# from app.status_codes import(
# HTTP_200_OK, HTTP_201_CREATED, HTTP_400_BAD_REQUEST, 
# HTTP_403_FORBIDDEN, HTTP_404_NOT_FOUND, HTTP_409_CONFLICT,
# HTTP_500_INTERNAL_SERVER_ERROR

# )

# product_bp = Blueprint('product', __name__, url_prefix='/api/products')

# # Helper to serialize product with category info
# def serialize_product(product):
#     return {
#         "product_id": product.product_id,
#         "image_url": product.image_url,
#         "name": product.name,
#         "brand": product.brand,
#         "description": product.description,
#         "price": product.price,
#         "category": {
#             "category_id": product.category.category_id,
#             "name": product.category.name,
#             "description": product.category.description
#         } if product.category else None,


#     }

# # create a new product (admin only)
# @product_bp.route('/', methods=['POST'])
# @jwt_required()
# def create_product():
#     try:
#         current_user = User.query.get(get_jwt_identity())
#         if current_user.user_type not in ['admin','super_admin']:
#             return jsonify({'error': 'Only admins can create products'}), HTTP_403_FORBIDDEN
        
#         data = request.get_json()
#         if isinstance(data, list):
#             return jsonify({'error': 'Use batch upload endpoint for multiple products'}), HTTP_400_BAD_REQUEST  
       
#         name = data.get('name')
#         price = data.get('price')
#         category_id = data.get('category_id')

#         if not all ([name, price, category_id]):
#             return jsonify({'error': 'name, price, and category_id are required'}), HTTP_400_BAD_REQUEST
        
#         if Product.query.filter_by(name=name).first():
#             return jsonify({'error': 'Product with this name already exists'}), HTTP_409_CONFLICT
        
#         if not Category.query.get(category_id):
#             return jsonify({'error': 'Category does not exist'}), HTTP_404_NOT_FOUND
        
#         product = Product(
#             image_url=data.get('image_url'),
#             name=name,
#             brand=data.get('brand', ''),
#             description=data.get('description', ''),
#             price=price,
#             category_id=category_id
#         )

#         db.session.add(product)
#         db.session.commit()

#         return jsonify({'message': 'Product created successfully', 'product': serialize_product(product)}), HTTP_201_CREATED
    
#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': 'Failed to create product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    
#     #Batch product upload (admin only)
# @product_bp.route('/batch', methods=['POST'])
# @jwt_required()
# def batch_upload_products():

#     try:
#         current_user = User.query.get(get_jwt_identity())
#         if current_user.user_type not in ['admin','super_admin']:
#             return jsonify({'error': 'Only admins can upload products'}), HTTP_403_FORBIDDEN
        
#         data = request.get_json()
#         if not isinstance(data, list):
#             return jsonify({'error': 'Expected a list of product objects'}), HTTP_400_BAD_REQUEST
        

#         created = []
#         errors = []

#         for idx, item in enumerate(data, start=1):
#             name = item.get('name')
#             price = item.get('price')
#             category_id = item.get('category_id')

#             if not all ([name, price, category_id]):
#                 errors.append({'item': idx, 'error': 'name, price, and category_id are required'})
#                 continue
            
#             if Product.query.filter_by(name=name).first():
#                 errors.append({'item': idx, 'error': f'Product with name {name} already exists'})
#                 continue
            
#             if not Category.query.get(category_id):
#                 errors.append({'item': idx, 'error': f'Category with ID {category_id} does not exist'})
#                 continue
            
#             product = Product(
#                 image_url=item.get('image_url'),
#                 name=name,
#                 brand=item.get('brand', ''),
#                 description=item.get('description', ''),
#                 price=price,
#                 category_id=category_id
#             )
#             db.session.add(product)
#             created.append(product)

#             if created:
#                db.session.commit()

#         return jsonify({
#             'message': f'Batch upload completed: {len(created)} created, {len(errors)} errors',
#             'created_products': [serialize_product(p) for p in created],
#             'errors': errors
#         }), HTTP_201_CREATED if created else HTTP_400_BAD_REQUEST
    
#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': 'Failed to upload products', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR

        
# # Get products with pagination and filtering (public)
# # Get products with pagination and filtering (public0)
# @product_bp.route('/', methods=['GET'])
# def get_products():
#     try:
        
#         page = request.args.get('page', 1, type=int)
#         per_page = request.args.get('per_page', 10, type=int)
#         search = request.args.get('search', '').strip()
#         category_id = request.args.get('category_id')

#         query = Product.query.join(Category, isouter=True)

#         if search:
#             query = query.filter(
#                 db.or_(
#                     Product.brand.ilike(f'%{search}%'),
#                     Product.name.ilike(f'%{search}%'),
#                     Category.name.ilike(f'%{search}%')
#                 )
#             )
           
#         if category_id:
#            query = query.filter(Product.category_id == category_id)

#         pagination = query.paginate(page=page, per_page=per_page, error_out=False)
#         products = pagination.items

#         return jsonify({
#             'products': [serialize_product(p) for p in products],
#             'total': pagination.total,
#             'page': pagination.page,
#             'per_page': pagination.per_page,
#             'pages': pagination.pages
#         }), HTTP_200_OK

#     except Exception as e:
#         return jsonify({'error': 'Failed to fetch products', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    


#     # Update a product (admin only)
# @product_bp.route('/<int:product_id>', methods=['PUT'])
# @jwt_required()
# def update_product(product_id):
#     try:
#         current_user = User.query.get(get_jwt_identity())
#         if current_user.user_type not in ['admin','super_admin']:
#             return jsonify({'error': 'Only admins can update products'}), HTTP_403_FORBIDDEN
        
#         product = Product.query.get(product_id)
#         if not product:
#             return jsonify({'error': 'Product not found'}), HTTP_404_NOT_FOUND
        
#         data = request.get_json()
#         name = data.get('name')
#         price = data.get('price')
#         category_id = data.get('category_id')

#         if name and name != product.name:
#             if Product.query.filter_by(name=name).first():
#                 return jsonify({'error': 'Product with this name already exists'}), HTTP_409_CONFLICT
#             product.name = name
        
#         if price is not None:
#             product.price = price
        
#         if category_id and category_id != product.category_id:
#             if not Category.query.get(category_id):
#                 return jsonify({'error': 'Category does not exist'}), HTTP_404_NOT_FOUND
#             product.category_id = category_id

#         db.session.commit()
#         return jsonify({'message': 'Product updated successfully', 'product': serialize_product(product)}), HTTP_200_OK

#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': 'Failed to update product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR
    
#     # Delete a product (admin only)
# @product_bp.route('/<int:product_id>', methods=['DELETE'])
# @jwt_required()
# def delete_product(product_id):
#     try:
#         current_user = User.query.get(get_jwt_identity())
#         if current_user.user_type not in ['admin','super_admin']:
#             return jsonify({'error': 'Only admins can delete products'}), HTTP_403_FORBIDDEN
        
#         product = Product.query.get(product_id)
#         if not product:
#             return jsonify({'error': 'Product not found'}), HTTP_404_NOT_FOUND
        
#         db.session.delete(product)
#         db.session.commit()
#         return jsonify({'message': 'Product deleted successfully'}), HTTP_200_OK

#     except Exception as e:
#         db.session.rollback()
#         return jsonify({'error': 'Failed to delete product', 'details': str(e)}), HTTP_500_INTERNAL_SERVER_ERROR

# @product_bp.route('/test', methods=['GET']) 
# def test_endpoint():
#     return jsonify({'message': 'Product endpoint is working!'}), HTTP_200_OK




