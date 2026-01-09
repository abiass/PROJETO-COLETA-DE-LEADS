from database import db

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    senha = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), default="ativo", nullable=False)
    data_cadastro = db.Column(db.DateTime, server_default=db.func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "data_cadastro": self.data_cadastro
        }
