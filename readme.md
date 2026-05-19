# Altura Urbana (Odoo 17)

Proyecto modular de **gestión patrimonial** sobre Odoo 17 (DAM / TFG).

## Núcleo de addons (`addons/`)

| Módulo | Rol |
| --- | --- |
| `altura_seguridad` | Límites en adjuntos (`ir.attachment`): tamaño, MIME y nombre. |
| `altura_perfil` | Perfil patrimonial (contexto operativo; no sustituye a `res.partner`). |
| `altura_propiedad` | Registro de propiedades / activos patrimoniales (sin galería de fotos ni vínculo a `project`). |

El **dashboard** y los menús de `altura_urbana_home` siguen preparados para módulos de expansión (contratos, pagos, documentos, incidencias, etc.) cuando estén instalados en la base de datos.
| `altura_urbana_home` | Marca, tema y panel de inicio (client action). |

## Despliegue local

Desde la raíz del repositorio (requiere Docker):

```bash
docker compose up -d
```

Configuración en `config/odoo.conf`. Addons montados en `./addons`.

Opcional: servicio `odoo-upgrade` (perfil `upgrade`) para actualizar módulos tras cambios en Python/XML (ver comentarios en `docker-compose.yml`).

## Otros artefactos

Si mantienes una carpeta opcional `frontend/` (por ejemplo Vite) para maquetar estilos del tema, usala solo como apoyo visual: el panel operativo y los datos reales están en Odoo (`http://localhost:8069`).
