# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models

# Datos estáticos de demostración si faltan modelos de expansión
_DEMO = {
    "counts_extra": {
        "contrato_activo": 7,
        "documento": 18,
        "pago_pendiente": 3,
        "pago_vencido": 1,
        "incidencia_abierta": 2,
        "renta_activa": 4,
    },
    "pagos_importe": {
        "ingreso_pendiente": 4200.0,
        "ingreso_vencido": 850.0,
        "gasto_pendiente": 1100.0,
        "gasto_vencido": 0.0,
    },
}


def _selection_label(model, field_name, value):
    if value is False or value is None:
        return ""
    field = model._fields[field_name]
    selection = field.selection
    if callable(selection):
        selection = selection(model)
    return dict(selection).get(value, value)


def _mock_contratos_by_state():
    return [
        {"key": "activo", "label": "Activo", "count": 5},
        {"key": "borrador", "label": "Borrador", "count": 2},
        {"key": "cerrado", "label": "Cerrado", "count": 1},
    ]


def _mock_pagos_by_state_tipo():
    return [
        {"state": "pendiente", "state_label": "Pendiente", "tipo": "ingreso", "tipo_label": "Ingreso", "count": 2},
        {"state": "pagado", "state_label": "Pagado", "tipo": "ingreso", "tipo_label": "Ingreso", "count": 8},
        {"state": "pendiente", "state_label": "Pendiente", "tipo": "gasto", "tipo_label": "Gasto", "count": 1},
    ]


def _mock_contratos_proximos_fin():
    return [
        {
            "id": -1,
            "mock": True,
            "name": "[Demo] Local comercial — Arganzuela",
            "date_end": "2026-06-01",
            "propiedad_name": "Cartera ejemplo",
            "tipo_label": "Arrendamiento",
        },
        {
            "id": -2,
            "mock": True,
            "name": "[Demo] Plaza garaje 12",
            "date_end": "2026-05-28",
            "propiedad_name": "Parking norte",
            "tipo_label": "Parking",
        },
    ]


def _mock_recent_pagos():
    return [
        {
            "id": -1,
            "mock": True,
            "name": "[Demo] Cuota comunidad Q2",
            "fecha": "2026-05-10",
            "importe": 245.5,
            "state": "pendiente",
            "state_label": "Pendiente",
            "tipo": "gasto",
            "tipo_label": "Gasto",
            "propiedad_name": "Vivienda centro",
        },
        {
            "id": -2,
            "mock": True,
            "name": "[Demo] Alquiler mayo",
            "fecha": "2026-05-02",
            "importe": 980.0,
            "state": "pagado",
            "state_label": "Pagado",
            "tipo": "ingreso",
            "tipo_label": "Ingreso",
            "propiedad_name": "Local sur",
        },
    ]


class AlturaDashboard(models.Model):
    _name = "altura.dashboard"
    _description = "Dashboard Altura Urbana"

    @api.model
    def get_dashboard_data(self):
        """KPIs reales; si falta un módulo de expansión, se completan con datos demo."""
        self.check_access_rights("read")

        user = self.env.user
        today = fields.Date.context_today(self)
        horizon = today + timedelta(days=30)

        currency = user.company_id.currency_id

        Propiedad = self.env["altura.propiedad"]
        Perfil = self.env["altura.perfil"]

        has_contrato = "altura.contrato" in self.env
        has_pago = "altura.pago" in self.env
        has_documento = "altura.documento" in self.env
        Renta = self.env["altura.renta"] if "altura.renta" in self.env else None

        inc_project = self.env.ref(
            "altura_incidencias.project_altura_incidencias",
            raise_if_not_found=False,
        )
        has_incidencias_board = bool(inc_project) and "project.task" in self.env
        has_project = "project.project" in self.env
        discuss_ok = bool(
            self.env.ref("mail.action_discuss", raise_if_not_found=False)
        )

        using_demo = []

        def sum_pagos(domain):
            Pago = self.env["altura.pago"]
            return sum(Pago.search(domain).mapped("importe"))

        props_by_type = []
        for row in Propiedad.read_group([], ["__count"], ["tipo_activo"], lazy=False):
            key = row["tipo_activo"]
            label = "Sin tipo" if key in (False, None) else _selection_label(Propiedad, "tipo_activo", key)
            props_by_type.append({"key": key or "", "label": label, "count": row["__count"]})

        if has_contrato:
            Contrato = self.env["altura.contrato"]
            contratos_by_state = []
            for row in Contrato.read_group([], ["__count"], ["state"], lazy=False):
                key = row["state"]
                label = "Sin estado" if key in (False, None) else _selection_label(Contrato, "state", key)
                contratos_by_state.append({"key": key or "", "label": label, "count": row["__count"]})

            expiring = Contrato.search(
                [
                    ("state", "=", "activo"),
                    ("date_end", "!=", False),
                    ("date_end", ">=", today),
                    ("date_end", "<=", horizon),
                ],
                order="date_end asc, id asc",
                limit=10,
            )
            expiring_list = [
                {
                    "id": c.id,
                    "mock": False,
                    "name": c.name,
                    "date_end": fields.Date.to_string(c.date_end),
                    "propiedad_name": c.propiedad_id.display_name if c.propiedad_id else "",
                    "tipo_label": _selection_label(Contrato, "tipo_contrato", c.tipo_contrato),
                }
                for c in expiring
            ]
            contrato_activo = Contrato.search_count([("state", "=", "activo")])
        else:
            using_demo.append("contratos")
            contratos_by_state = _mock_contratos_by_state()
            expiring_list = _mock_contratos_proximos_fin()
            contrato_activo = _DEMO["counts_extra"]["contrato_activo"]

        if has_pago:
            Pago = self.env["altura.pago"]
            pagos_by_state_tipo = []
            for row in Pago.read_group([], ["__count"], ["state", "tipo"], lazy=False):
                st, tp = row["state"], row["tipo"]
                pagos_by_state_tipo.append(
                    {
                        "state": st or "",
                        "state_label": _selection_label(Pago, "state", st) if st else "",
                        "tipo": tp or "",
                        "tipo_label": _selection_label(Pago, "tipo", tp) if tp else "",
                        "count": row["__count"],
                    }
                )

            recent_pagos = Pago.search([], order="fecha desc, id desc", limit=8)
            recent_pagos_list = [
                {
                    "id": p.id,
                    "mock": False,
                    "name": p.name,
                    "fecha": fields.Date.to_string(p.fecha),
                    "importe": p.importe,
                    "state": p.state,
                    "state_label": _selection_label(Pago, "state", p.state),
                    "tipo": p.tipo,
                    "tipo_label": _selection_label(Pago, "tipo", p.tipo),
                    "propiedad_name": p.propiedad_id.display_name if p.propiedad_id else "",
                }
                for p in recent_pagos
            ]

            pagos_importe = {
                "ingreso_pendiente": sum_pagos([("tipo", "=", "ingreso"), ("state", "=", "pendiente")]),
                "ingreso_vencido": sum_pagos([("tipo", "=", "ingreso"), ("state", "=", "vencido")]),
                "gasto_pendiente": sum_pagos([("tipo", "=", "gasto"), ("state", "=", "pendiente")]),
                "gasto_vencido": sum_pagos([("tipo", "=", "gasto"), ("state", "=", "vencido")]),
            }
            pago_pendiente = Pago.search_count([("state", "=", "pendiente")])
            pago_vencido = Pago.search_count([("state", "=", "vencido")])
        else:
            using_demo.append("pagos")
            pagos_by_state_tipo = _mock_pagos_by_state_tipo()
            recent_pagos_list = _mock_recent_pagos()
            pagos_importe = dict(_DEMO["pagos_importe"])
            pago_pendiente = _DEMO["counts_extra"]["pago_pendiente"]
            pago_vencido = _DEMO["counts_extra"]["pago_vencido"]

        if has_documento:
            documento_count = self.env["altura.documento"].search_count([])
        else:
            using_demo.append("documentos")
            documento_count = _DEMO["counts_extra"]["documento"]

        inc_abiertas = 0
        inc_project_id = False
        if inc_project and has_incidencias_board:
            inc_project_id = inc_project.id
            Task = self.env["project.task"]
            inc_abiertas = Task.search_count(
                [
                    ("project_id", "=", inc_project.id),
                    "|",
                    ("stage_id", "=", False),
                    ("stage_id.fold", "=", False),
                ]
            )
        elif not inc_project:
            using_demo.append("incidencias")
            inc_abiertas = _DEMO["counts_extra"]["incidencia_abierta"]

        if Renta:
            renta_activa = Renta.search_count([("state", "=", "activa"), ("active", "=", True)])
        else:
            renta_activa = _DEMO["counts_extra"]["renta_activa"]

        demo_banner = ""
        if using_demo:
            demo_banner = (
                "Vista con datos de demostración en: %s. "
                "Los valores de propiedades y perfiles son reales." % ", ".join(sorted(set(using_demo)))
            )

        return {
            "today": fields.Date.to_string(today),
            "demo_banner": demo_banner,
            "features": {
                # Mostrar siempre el KPI de rentas (como plantilla original); datos demo si no hay módulo
                "renta": True,
            },
            "currency": {
                "id": currency.id,
                "name": currency.name,
                "symbol": currency.symbol or currency.name,
                "position": currency.position,
            },
            "counts": {
                "propiedad": Propiedad.search_count([]),
                "contrato_activo": contrato_activo,
                "perfil": Perfil.search_count([]),
                "documento": documento_count,
                "renta_activa": renta_activa,
                "pago_pendiente": pago_pendiente,
                "pago_vencido": pago_vencido,
                "incidencia_abierta": inc_abiertas,
            },
            "pagos_importe": pagos_importe,
            "props_by_type": sorted(props_by_type, key=lambda r: (-r["count"], r["label"])),
            "contratos_by_state": sorted(contratos_by_state, key=lambda r: (-r["count"], r["label"])),
            "pagos_by_state_tipo": sorted(
                pagos_by_state_tipo, key=lambda r: (-r["count"], r["state_label"], r["tipo_label"])
            ),
            "contratos_proximos_fin": expiring_list,
            "recent_pagos": recent_pagos_list,
            "incidencias_project_id": inc_project_id,
            "ui": {
                "actions": {
                    "documento": has_documento,
                    "renta": bool(Renta),
                    "pago": has_pago,
                    "contrato": has_contrato,
                    "incidencia": bool(inc_project),
                    "proyecto": has_project,
                    "discuss": discuss_ok,
                },
                "models": {
                    "contrato": has_contrato,
                    "pago": has_pago,
                    "project_task": has_incidencias_board,
                },
            },
        }

    def action_dummy(self):
        return True
