from datetime import datetime, time
from models.conexion import BaseModel

HORA_INICIO_NORMAL = time(8, 0)
HORA_FIN_NORMAL = time(14, 0)


class SolicitudModel(BaseModel):
    def hora_servidor(self) -> datetime:
        """Obtiene la fecha y hora oficial del servidor PostgreSQL."""
        fila = self._fetch_one("SELECT CURRENT_TIMESTAMP::timestamp AS ahora")
        return fila["ahora"] if fila and fila.get("ahora") else datetime.now()

    def evaluar_acceso_horario(self, id_usuario: int, es_admin: bool) -> dict:
        """
        Evalúa si el usuario puede operar en este momento según el reloj del servidor:
        - ADMINISTRADOR: siempre permitido (aunque fuera de 8-14 se marca aviso informativo).
        - SECRETARIA: permitido de 08:00 a 14:00, o si tiene una solicitud APROBADA vigente.
        """
        ahora = self.hora_servidor()
        en_horario_normal = HORA_INICIO_NORMAL <= ahora.time() < HORA_FIN_NORMAL
        if es_admin:
            return {"permitido": True, "ahora": ahora, "motivo_bloqueo": None, "permiso_extra": None}

        if en_horario_normal:
            return {"permitido": True, "ahora": ahora, "motivo_bloqueo": None, "permiso_extra": None}

        permiso = self._fetch_one(
            "SELECT id_solicitud, fecha_inicio_autorizada, fecha_fin_autorizada, motivo "
            "FROM ipr.solicitudes_acceso "
            "WHERE id_usuario = %s AND estatus = 'APROBADA' "
            "  AND fecha_inicio_autorizada <= %s AND fecha_fin_autorizada >= %s "
            "ORDER BY fecha_fin_autorizada DESC LIMIT 1",
            (id_usuario, ahora, ahora),
        )
        if permiso:
            return {"permitido": True, "ahora": ahora, "motivo_bloqueo": None, "permiso_extra": permiso}

        pendiente = self._fetch_one(
            "SELECT id_solicitud, fecha_inicio_autorizada, fecha_fin_autorizada "
            "FROM ipr.solicitudes_acceso "
            "WHERE id_usuario = %s AND estatus = 'PENDIENTE' "
            "  AND fecha_solicitud::date = %s::date "
            "ORDER BY id_solicitud DESC LIMIT 1",
            (id_usuario, ahora),
        )
        return {
            "permitido": False,
            "ahora": ahora,
            "pendiente": pendiente,
            "motivo_bloqueo": (
                f"El horario habitual de operación es de 08:00 a 14:00 hrs.\n"
                f"Hora oficial del servidor: {ahora.strftime('%d/%m/%Y %H:%M')} hrs."
            ),
        }

    def crear_solicitud(self, id_usuario: int, motivo: str,
                        inicio_solicitado: datetime, fin_solicitado: datetime) -> int:
        motivo_limpio = (motivo or "").strip()
        if len(motivo_limpio) < 5:
            raise ValueError("Escriba el motivo de la solicitud (mínimo 5 caracteres).")
        if fin_solicitado <= inicio_solicitado:
            raise ValueError("La hora de fin debe ser posterior a la hora de inicio.")

        # Guardamos el horario deseado en fecha_inicio_autorizada / fecha_fin_autorizada como propuesta
        # mientras estatus está en 'PENDIENTE', para que el Administrador pueda aprobarlo tal cual o ajustarlo.
        fila = self._fetch_one(
            "INSERT INTO ipr.solicitudes_acceso "
            "(id_usuario, fecha_solicitud, motivo, estatus, fecha_inicio_autorizada, fecha_fin_autorizada) "
            "VALUES (%s, CURRENT_TIMESTAMP, %s, 'PENDIENTE', %s, %s) "
            "RETURNING id_solicitud",
            (id_usuario, motivo_limpio[:255], inicio_solicitado, fin_solicitado),
        )
        return fila["id_solicitud"]

    def listar_por_usuario(self, id_usuario: int):
        return self._fetch_all(
            "SELECT s.id_solicitud, s.fecha_solicitud, s.motivo, s.estatus, "
            "       s.fecha_inicio_autorizada, s.fecha_fin_autorizada, "
            "       ua.username AS admin_autoriza "
            "FROM ipr.solicitudes_acceso s "
            "LEFT JOIN ipr.usuarios ua ON ua.id_usuario = s.id_admin_autoriza "
            "WHERE s.id_usuario = %s "
            "ORDER BY s.fecha_solicitud DESC LIMIT 50",
            (id_usuario,),
        )

    def listar_todas(self, estatus: str | None = None):
        sql = (
            "SELECT s.id_solicitud, s.id_usuario, s.fecha_solicitud, s.motivo, s.estatus, "
            "       s.fecha_inicio_autorizada, s.fecha_fin_autorizada, "
            "       u.username, "
            "       p.primer_apellido || ' ' || COALESCE(p.segundo_apellido || ' ', '') || p.nombre AS solicitante, "
            "       ua.username AS admin_autoriza "
            "FROM ipr.solicitudes_acceso s "
            "JOIN ipr.usuarios u ON u.id_usuario = s.id_usuario "
            "JOIN ipr.personal p ON p.id_personal = u.id_personal "
            "LEFT JOIN ipr.usuarios ua ON ua.id_usuario = s.id_admin_autoriza "
        )
        params = []
        if estatus:
            sql += "WHERE s.estatus = %s "
            params.append(estatus)
        sql += "ORDER BY CASE s.estatus WHEN 'PENDIENTE' THEN 0 ELSE 1 END, s.fecha_solicitud DESC"
        return self._fetch_all(sql, tuple(params))

    def resolver_solicitud(self, id_solicitud: int, aprobar: bool, id_admin: int,
                           inicio_autorizado: datetime | None = None,
                           fin_autorizado: datetime | None = None,
                           nota_admin: str | None = None) -> bool:
        self._exigir_admin(id_admin, "resolver solicitudes de acceso")
        sol = self._fetch_one("SELECT * FROM ipr.solicitudes_acceso WHERE id_solicitud = %s", (id_solicitud,))
        if not sol:
            raise ValueError("La solicitud seleccionada no existe.")

        if aprobar:
            if not inicio_autorizado or not fin_autorizado:
                raise ValueError("Indique la fecha y hora de inicio y fin autorizadas.")
            if fin_autorizado <= inicio_autorizado:
                raise ValueError("La hora de fin autorizada debe ser posterior a la de inicio.")
            return self._execute(
                "UPDATE ipr.solicitudes_acceso "
                "SET estatus = 'APROBADA', fecha_inicio_autorizada = %s, fecha_fin_autorizada = %s, "
                "    id_admin_autoriza = %s "
                "WHERE id_solicitud = %s",
                (inicio_autorizado, fin_autorizado, id_admin, id_solicitud),
            ) > 0

        motivo_final = sol["motivo"]
        if nota_admin and nota_admin.strip():
            motivo_final = f"{sol['motivo']} [Rechazo: {nota_admin.strip()}]"[:255]
        return self._execute(
            "UPDATE ipr.solicitudes_acceso "
            "SET estatus = 'RECHAZADA', motivo = %s, id_admin_autoriza = %s "
            "WHERE id_solicitud = %s",
            (motivo_final, id_admin, id_solicitud),
        ) > 0