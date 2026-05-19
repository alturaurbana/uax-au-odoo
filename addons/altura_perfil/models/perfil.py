from odoo import models, fields

class AlturaPerfil(models.Model):
    """
    Modelo: Perfil Patrimonial
    IMPORTANTE:
    - No es una persona
    - No es una empresa legal
    - No sustituye a res.partner

    Es un CONTEXTO OPERATIVO.
    Similar a:
    - una cuenta bancaria
    - un workspace
    """

    _name = "altura.perfil"
    _description = "Perfil Patrimonial"

    # Nombre visible del perfil
    name = fields.Char(
        string="Nombre del perfil",
        required=True
    )

    # Código interno opcional (solo organización)
    code = fields.Char(
        string="Código interno"
    )

    # Tipo de perfil (clasificación, NO legal)
    tipo = fields.Selection(
        [
            ("personal", "Personal"),
            ("empresa", "Empresa"),
            ("holding", "Holding"),
            ("familiar", "Familiar"),
            ("inversor", "Inversor"),
        ],
        string="Tipo de perfil",
        required=True
    )

    # Estado del perfil (no se borra, se archiva)
    state = fields.Selection(
        [
            ("active", "Activo"),
            ("archived", "Archivado"),
        ],
        default="active",
        string="Estado"
    )

    # Usuarios que pueden operar en este perfil
    user_ids = fields.Many2many(
        "res.users",
        "altura_perfil_user_rel",
        "perfil_id",
        "user_id",
        string="Usuarios con acceso"
    )

    # Contactos legales asociados al perfil
    # (personas, SLs, holdings, etc.)
    partner_ids = fields.Many2many(
        "res.partner",
        "altura_perfil_partner_rel",
        "perfil_id",
        "partner_id",
        string="Contactos asociados"
    )
