import base64
import mimetypes

from odoo import api, models
from odoo.exceptions import ValidationError

MIME_FORBIDDEN = (
    "javascript",
    "ecmascript",
    "vbscript",
    "/x-javascript",
    "application/x-javascript",
    "text/javascript",
    "application/javascript",
    "text/html",
    "application/xhtml+xml",
    "/x-php",
    "x-httpd-php",
)


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    @api.model
    def _altura_guard_config(self):
        icp = self.env["ir.config_parameter"].sudo()
        enabled_raw = icp.get_param(
            "altura_seguridad.attachment_guard",
            default="True",
        )
        enabled = str(enabled_raw).lower() not in {"0", "false", ""}
        try:
            max_mb = float(
                icp.get_param(
                    "altura_seguridad.attachment_max_mb", default="25"
                )
                or 25
            )
        except ValueError:
            max_mb = 25.0
        max_bytes = int(max_mb * 1024 * 1024)
        skip_models_raw = icp.get_param(
            "altura_seguridad.attachment_skip_models",
            default="",
        )
        skips = frozenset(
            s.strip()
            for s in (skip_models_raw or "").split(",")
            if s.strip()
        ) | frozenset(
            {"ir.ui.view", "ir.module.module", "digest.digest"}
        )
        block_svg_raw = icp.get_param(
            "altura_seguridad.block_svg",
            default="True",
        )
        block_svg = str(block_svg_raw).lower() not in {"0", "false"}
        dex_raw = icp.get_param(
            "altura_seguridad.block_danger_extensions",
            default=(
                ".exe,.bat,.cmd,.com,.msi,.dll,.scr,.ps1,.vbs,.jar,"
                ".hta,.msp,.reg,.scf,.lnk"
            ),
        )
        danger_ext = tuple(
            e.strip().lower()
            for e in (dex_raw or "").split(",")
            if e.strip().startswith(".")
        )
        return {
            "enabled": enabled,
            "max_bytes": max_bytes,
            "skip_models": skips,
            "block_svg": block_svg,
            "danger_ext": danger_ext,
        }

    @api.model
    def _altura_guard_skip_vals(self, vals):
        if self.env.context.get("altura_attachment_guard_skip"):
            return True
        if self.env.su:
            return True
        cfg = self._altura_guard_config()
        rm = vals.get("res_model")
        if rm in cfg["skip_models"]:
            return True
        if not vals.get("datas"):
            return True
        if vals.get("type") == "url":
            return True
        return False

    @api.model
    def _altura_sniff_mimetype(self, name, raw):
        guessed = None
        if name:
            guessed = mimetypes.guess_type(name)[0]
        if raw.startswith(b"%PDF"):
            return "application/pdf"
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw.startswith((b"GIF87a", b"GIF89a")):
            return "image/gif"
        if (
            raw.startswith(b"RIFF")
            and len(raw) > 12
            and raw[8:12] == b"WEBP"
        ):
            return "image/webp"
        return guessed or "application/octet-stream"

    @api.model
    def _altura_validate_upload_vals(self, vals):
        cfg = self._altura_guard_config()
        if not cfg["enabled"]:
            return
        if self._altura_guard_skip_vals(vals):
            return

        datas = vals.get("datas")
        name = vals.get("name") or ""

        if "\x00" in name:
            raise ValidationError(
                "Nombre de archivo no válido (carácter NUL)."
            )
        lower_name = name.lower()
        if ".." in name or "/" in name or "\\" in name:
            raise ValidationError(
                "El nombre del archivo no debe contener rutas (.., / ni \\)."
            )

        for ext in cfg["danger_ext"]:
            if lower_name.endswith(ext):
                raise ValidationError(
                    f"Extensión no permitida en adjuntos ({ext})."
                )

        try:
            raw = base64.b64decode(datas)
        except Exception as exc:
            raise ValidationError(
                "El adjunto tiene datos binarios inválidos (Base64)."
            ) from exc

        if len(raw) > cfg["max_bytes"]:
            raise ValidationError(
                "Adjunto demasiado grande: defina el parámetro "
                "“altura_seguridad.attachment_max_mb” "
                "(Ajustes técnicos → Parámetros → Parámetros del sistema) "
                "o comprima el fichero."
            )

        hinted = vals.get("mimetype") or ""
        sniffed = self._altura_sniff_mimetype(name, raw)
        mimetype = hinted if hinted else sniffed

        mime_l = (mimetype or "").lower()
        sniff_l = sniffed.lower()
        for token in MIME_FORBIDDEN:
            tok = token.lower()
            if tok in mime_l or tok in sniff_l:
                raise ValidationError(
                    "Este tipo MIME no puede subirse (política Altura)."
                )

        pdfish = sniff_l == "application/pdf" or raw.startswith(b"%PDF")
        if mime_l.endswith("pdf") and not pdfish:
            raise ValidationError(
                "Se declara PDF pero el contenido no coincide (posible suplantación)."
            )
        declares_jpeg = "jpeg" in mime_l or lower_name.endswith(
            (".jpg", ".jpeg")
        )
        if declares_jpeg and not raw.startswith(b"\xff\xd8\xff"):
            raise ValidationError(
                "Se declara imagen JPG pero los bytes no son JPEG válidos."
            )
        declares_png = "png" in mime_l or lower_name.endswith(".png")
        pngish = raw.startswith(b"\x89PNG\r\n\x1a\n")
        if declares_png and not pngish:
            raise ValidationError(
                "Se declara PNG pero la cabecera no coincide."
            )

        if cfg["block_svg"] and (
            "svg" in mime_l
            or (name and lower_name.endswith(".svg"))
            or sniff_l.startswith("image/svg")
        ):
            if not self.env.user.has_group("base.group_system"):
                raise ValidationError(
                    "Subida de SVG restringida a administradores por riesgo de scripting."
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._altura_validate_upload_vals(vals)
        return super().create(vals_list)

    def write(self, vals):
        if not vals.get("datas"):
            return super().write(vals)
        vals = dict(vals)
        for attachment in self:
            merged = {
                "datas": vals["datas"],
                "name": vals.get("name", attachment.name),
                "mimetype": vals.get("mimetype", attachment.mimetype),
                "type": vals.get("type", attachment.type) or "binary",
                "res_model": vals.get("res_model", attachment.res_model),
                "res_field": vals.get("res_field", attachment.res_field),
                "res_id": vals.get("res_id", attachment.res_id),
            }
            self.env["ir.attachment"]._altura_validate_upload_vals(merged)
        return super().write(vals)
