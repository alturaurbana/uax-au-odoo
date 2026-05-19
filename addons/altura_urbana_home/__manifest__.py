{
    "name": "Altura Urbana Home",
    "version": "17.0.0.0",
    "category": "Hidden",
    "summary": "Dashboard central Altura Urbana",
    "website": "",
    "license": "OPL-1",
    "depends": [
        "base",
        "web",
        "contacts",
        "altura_propiedad",
        "altura_perfil",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/dashboard_action.xml",
        "views/menus_altura.xml",
    ],
    "assets": {
        "web.assets_backend": [
            (
                "before",
                "web/static/src/scss/primary_variables.scss",
                "altura_urbana_home/static/src/scss/altura_odoo_brand_bridge.scss",
            ),
            "altura_urbana_home/static/src/scss/altura_theme.scss",
            "altura_urbana_home/static/src/xml/dashboard.xml",
            "altura_urbana_home/static/src/js/dashboard.js",
        ],
    },
    "application": True,
}
