from odoo import api, models, fields


class AlturaPropiedad(models.Model):
    _name = "altura.propiedad"
    _description = "Propiedad / Activo patrimonial"
    _order = "name"

    # ------------------------
    # Identificación
    # ------------------------

    name = fields.Char(
        string="Nombre de la propiedad",
        required=True
    )

    referencia = fields.Char(
        string="Referencia interna"
    )

    ref_catastral = fields.Char(
        string="Referencia catastral"
    )

    # ------------------------
    # Contexto patrimonial
    # ------------------------

    perfil_id = fields.Many2one(
        "altura.perfil",
        string="Perfil patrimonial",
        required=True,
        ondelete="restrict"
    )

    user_id = fields.Many2one(
        "res.users",
        string="Gestor responsable",
        default=lambda self: self.env.user
    )

    partner_principal_id = fields.Many2one(
        "res.partner",
        string="Interlocutor principal"
    )

    # ------------------------
    # Tipo de activo
    # ------------------------

    tipo_activo = fields.Selection(
        [
            ("vivienda", "Vivienda"),
            ("local", "Local"),
            ("oficina", "Oficina"),
            ("garaje", "Garaje"),
            ("trastero", "Trastero"),
            ("otro", "Otro"),
        ],
        string="Tipo de activo",
        required=True
    )

    # Obsoleto: sin columna en BD; satisface vistas antiguas cacheadas que aún declaran parent_id.
    parent_id = fields.Many2one(
        "altura.propiedad",
        string="Propiedad principal (obsoleto)",
        compute="_compute_parent_id_obsolete",
        readonly=True,
        store=False,
        prefetch=False,
    )

    # ------------------------
    # Ubicación
    # ------------------------

    street = fields.Char(string="Dirección")
    city = fields.Char(string="Ciudad")
    zip = fields.Char(string="Código postal")
    province = fields.Char(string="Provincia")
    country_id = fields.Many2one(
        "res.country",
        string="País",
        default=lambda self: self.env.ref("base.es")
    )

    # ------------------------
    # Superficie y características
    # ------------------------

    superficie_m2 = fields.Float(
        string="Superficie (m²)"
    )

    habitaciones = fields.Integer(
        string="Habitaciones"
    )

    banos = fields.Integer(
        string="Baños"
    )

    fachada_m = fields.Float(
        string="Metros de fachada"
    )

    salida_humos = fields.Boolean(
        string="Salida de humos"
    )

    numero_plaza = fields.Char(
        string="Número de plaza"
    )

    cubierto = fields.Boolean(
        string="Cubierto"
    )

    # ------------------------
    # Información económica (estratégica)
    # ------------------------

    precio_adquisicion = fields.Monetary(
        string="Precio de adquisición",
        currency_field="currency_id"
    )

    fecha_adquisicion = fields.Date(
        string="Fecha de adquisición"
    )

    alquiler_objetivo_mensual = fields.Monetary(
        string="Alquiler objetivo mensual",
        currency_field="currency_id"
    )

    venta_objetivo = fields.Monetary(
        string="Precio objetivo de venta",
        currency_field="currency_id"
    )

    rentabilidad_objetivo = fields.Float(
        string="Rentabilidad objetivo (%)"
    )

    ingreso_anual_objetivo = fields.Monetary(
        string="Ingreso anual objetivo",
        currency_field="currency_id"
    )

    gasto_anual_estimado = fields.Monetary(
        string="Gasto anual estimado",
        currency_field="currency_id"
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Moneda",
        default=lambda self: self.env.company.currency_id
    )

    # ------------------------
    # Seguro
    # ------------------------

    seguro_compania = fields.Char(
        string="Compañía aseguradora"
    )

    seguro_numero_poliza = fields.Char(
        string="Número de póliza"
    )

    seguro_tomador = fields.Char(
        string="Tomador del seguro"
    )

    seguro_documento = fields.Char(
        string="Documento (DNI / CIF)"
    )

    seguro_notas = fields.Text(
        string="Notas del seguro"
    )

    # ------------------------
    # Estado y control
    # ------------------------

    state = fields.Selection(
        [
            ("active", "Activa"),
            ("inactive", "Inactiva"),
        ],
        default="active",
        string="Estado"
    )

    riesgo_activo = fields.Selection(
        [
            ("bajo", "Bajo"),
            ("medio", "Medio"),
            ("alto", "Alto"),
        ],
        string="Riesgo"
    )

    liquidez = fields.Selection(
        [
            ("alta", "Alta"),
            ("media", "Media"),
            ("baja", "Baja"),
        ],
        string="Liquidez"
    )

    fecha_ultima_revision = fields.Date(
        string="Última revisión"
    )
    active = fields.Boolean(default=True)

    @api.depends()
    def _compute_parent_id_obsolete(self):
        for rec in self:
            rec.parent_id = False
