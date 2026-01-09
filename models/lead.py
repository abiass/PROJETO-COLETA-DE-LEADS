from database import db

class Lead(db.Model):
    __tablename__ = "leads"

    id_cadastro = db.Column(db.Integer, primary_key=True)
    nome_cliente = db.Column(db.String(100), nullable=False)
    telefone = db.Column(db.String(20), nullable=False)
    cidade = db.Column(db.String(100), nullable=False)
    operadora = db.Column(db.String(50), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    usuario = db.relationship("User")
    data_cadastro = db.Column(db.DateTime, server_default=db.func.now())

    def to_dict(self):
        return {
            "id_cadastro": self.id_cadastro,
            "nome_cliente": self.nome_cliente,
            "telefone": self.telefone,
            "cidade": self.cidade,
            "operadora": self.operadora,
            "usuario_id": self.usuario_id,
            "usuario_nome": self.usuario.name if self.usuario else None,
            "data_cadastro": self.data_cadastro
        }