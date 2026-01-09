from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash
from flask_jwt_extended import create_access_token
from models.user import User

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json

    user = User.query.filter_by(name=data["name"]).first()

    if not user or not check_password_hash(user.senha, data["senha"]):
        return jsonify({"message": "Usuário ou senha incorretos."}), 401

    # BLOQUEIO POR STATUS
    if user.status != "ativo":
        return jsonify({
            "message": "Usuário inativo. Acesso bloqueado."
        }), 403

    access_token = create_access_token(identity=str(user.id))

    return jsonify({
        "access_token": access_token,
        "user": user.to_dict()
    })
