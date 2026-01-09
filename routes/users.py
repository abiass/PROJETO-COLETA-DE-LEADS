from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash
from models.user import User
from database import db
from flask_jwt_extended import jwt_required

users_bp = Blueprint("users", __name__)

@users_bp.route("/users", methods=["POST"])
@jwt_required()
def create_user():
    data = request.json

    # valida se o nome já existe
    user_exists = User.query.filter_by(name=data["name"]).first()
    if user_exists:
        return jsonify({
            "message": "Nome de usuário já cadastrado"
        }), 409

    senha_hash = generate_password_hash(data["senha"])

    user = User(
        name=data["name"],
        senha=senha_hash,
        status="ativo"  # força string
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Usuário criado",
        "id": user.id
    }), 201

@users_bp.route("/users", methods=["GET"])
@jwt_required()
def get_users():
    # Adicionado suporte à paginação
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)  
    
    users_paginated = User.query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'items': [u.to_dict() for u in users_paginated.items],
        'total': users_paginated.total,
        'pages': users_paginated.pages,
        'current_page': users_paginated.page
    })

@users_bp.route("/users/<int:id>", methods=["GET"])
@jwt_required()
def get_user(id):
    user = User.query.get(id)
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    return jsonify(user.to_dict())

@users_bp.route("/users/<int:id>", methods=["PUT"])
@jwt_required()
def update_user(id):
    data = request.json
    user = User.query.get(id)

    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404

    user.name = data.get("name", user.name)
    user.status = data.get("status", user.status)

    db.session.commit()
    return jsonify({"message": "Usuário atualizado"})

@users_bp.route("/users/<int:id>", methods=["DELETE"])
@jwt_required()
def delete_user(id):
    user = User.query.get(id)

    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "Usuário deletado"})