/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { session } from "@web/session";
import { useService } from "@web/core/utils/hooks";

/**
 * Acción cliente (ir.actions.client tag = altura_urbana_dashboard).
 * Debe coincidir con el tag en addons/altura_urbana_home/views/dashboard_action.xml
 */
export class AlturaUrbanaDashboard extends Component {
    static template = "altura_urbana_dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.userDisplayName = session.name || session.username || "";
        this.state = useState({
            loading: true,
            error: null,
            data: null,
        });
        onWillStart(async () => {
            try {
                const data = await this.orm.call("altura.dashboard", "get_dashboard_data", []);
                this.state.data = data;
            } catch (e) {
                this.state.error = e.message || String(e);
            } finally {
                this.state.loading = false;
            }
        });
    }

    safeDoAction(xmlId, key) {
        if (!this.state.data?.ui?.actions?.[key]) {
            this.notification.add(
                "Módulo no instalado: datos mostrados son de demostración.",
                { type: "info" }
            );
            return;
        }
        this.action.doAction(xmlId);
    }

    fmtMoney(value) {
        const cur = this.state.data?.currency;
        const n = Number(value) || 0;
        const code = cur?.name || "EUR";
        try {
            return new Intl.NumberFormat(undefined, {
                style: "currency",
                currency: code.length === 3 ? code : "EUR",
                minimumFractionDigits: 2,
            }).format(n);
        } catch {
            const sym = cur?.symbol || "€";
            const pos = cur?.position === "before";
            return pos ? `${sym} ${n.toFixed(2)}` : `${n.toFixed(2)} ${sym}`;
        }
    }

    openActWindow(model, name, domain, viewMode = "list,form") {
        const m = this.state.data?.ui?.models;
        if (model === "altura.contrato" && !m?.contrato) {
            this.notification.add(
                "Vista demostración: instala el módulo de contratos para abrir listados reales.",
                { type: "info" }
            );
            return;
        }
        if (model === "altura.pago" && !m?.pago) {
            this.notification.add(
                "Vista demostración: instala el módulo de pagos para abrir listados reales.",
                { type: "info" }
            );
            return;
        }
        if (model === "project.task" && !m?.project_task) {
            this.notification.add(
                "Vista demostración: incidencias / proyecto no disponible.",
                { type: "info" }
            );
            return;
        }
        const views =
            viewMode === "kanban,list,form"
                ? [
                      [false, "kanban"],
                      [false, "list"],
                      [false, "form"],
                  ]
                : [
                      [false, "list"],
                      [false, "form"],
                  ];
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: model,
            view_mode: viewMode,
            views,
            domain,
        });
    }

    openPagosDomain(domain, title) {
        this.openActWindow("altura.pago", title || "Pagos", domain);
    }

    openContratosProximosFin() {
        if (!this.state.data?.ui?.models?.contrato) {
            this.notification.add("Vista demostración: contratos no instalados.", { type: "info" });
            return;
        }
        const today = this.state.data?.today;
        if (!today) {
            return;
        }
        const d1 = new Date(`${today}T12:00:00`);
        d1.setDate(d1.getDate() + 30);
        const limit = d1.toISOString().slice(0, 10);
        this.openActWindow("altura.contrato", "Contratos — fin en 30 días", [
            ["state", "=", "activo"],
            ["date_end", "!=", false],
            ["date_end", ">=", today],
            ["date_end", "<=", limit],
        ]);
    }

    openIncidenciasAbiertas() {
        const pid = this.state.data?.incidencias_project_id;
        if (pid && this.state.data?.ui?.models?.project_task) {
            this.openActWindow(
                "project.task",
                "Incidencias abiertas",
                [
                    ["project_id", "=", pid],
                    "|",
                    ["stage_id", "=", false],
                    ["stage_id.fold", "=", false],
                ],
                "kanban,list,form"
            );
            return;
        }
        if (this.state.data?.ui?.actions?.incidencia) {
            this.action.doAction("altura_incidencias.action_altura_incidencias");
            return;
        }
        this.notification.add(
            "Vista demostración: no hay proyecto de incidencias configurado.",
            { type: "info" }
        );
    }

    openPagoForm(p) {
        if (p.mock) {
            this.notification.add("Fila de demostración.", { type: "info" });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: p.name,
            res_model: "altura.pago",
            view_mode: "form",
            views: [[false, "form"]],
            res_id: p.id,
        });
    }

    openContratoForm(c) {
        if (c.mock) {
            this.notification.add("Fila de demostración.", { type: "info" });
            return;
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: c.name,
            res_model: "altura.contrato",
            view_mode: "form",
            views: [[false, "form"]],
            res_id: c.id,
        });
    }
}

registry.category("actions").add("altura_urbana_dashboard", AlturaUrbanaDashboard);
