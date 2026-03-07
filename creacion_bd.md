<!-- Paso 1 — Extensiones y configuración inicial -->

-- Extensiones necesarias
CREATE EXTENSION IF NOT EXISTS pgcrypto; -- para gen_random_uuid y encrypt
CREATE EXTENSION IF NOT EXISTS unaccent; -- para quitar tildes en usernames

<!-- Paso 2 — Tabla roles -->

CREATE TABLE roles (
id SERIAL PRIMARY KEY,
name VARCHAR(50) NOT NULL UNIQUE,
description TEXT,
is_active BOOLEAN NOT NULL DEFAULT true,
created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- Semilla de roles fijos
INSERT INTO roles (name, description) VALUES
('administrador', 'Acceso total al sistema'),
('coordinador', 'Ve reportes de sus supervisores asignados'),
('supervisor', 'Ve reportes de sus usuarios asignados'),
('usuario', 'Ve reportes de sus razones sociales asignadas');

COMMENT ON TABLE roles IS 'Roles fijos del sistema interno. Define el nivel de acceso de cada usuario interno.';

COMMENT ON COLUMN roles.id IS 'Identificador único del rol';
COMMENT ON COLUMN roles.name IS 'Nombre del rol: administrador, coordinador, supervisor, usuario';
COMMENT ON COLUMN roles.description IS 'Descripción del alcance y permisos del rol';
COMMENT ON COLUMN roles.is_active IS 'Estado del rol. false = deshabilitado';
COMMENT ON COLUMN roles.created_at IS 'Fecha y hora de creación del registro';

<!-- Paso 3 — Tabla users -->

CREATE TABLE users (
id SERIAL PRIMARY KEY,
name VARCHAR(100) NOT NULL,
middle_name VARCHAR(100),
last_name VARCHAR(100) NOT NULL,
second_last_name VARCHAR(100),
username VARCHAR(150) UNIQUE,
password VARCHAR(255),
role_id INTEGER NOT NULL REFERENCES roles(id),
is_active BOOLEAN NOT NULL DEFAULT true,
must_change_password BOOLEAN NOT NULL DEFAULT true,
failed_attempts INTEGER NOT NULL DEFAULT 0,
is_blocked BOOLEAN NOT NULL DEFAULT false,
blocked_at TIMESTAMP,
last_login TIMESTAMP,
password_changed_at TIMESTAMP,
created_at TIMESTAMP NOT NULL DEFAULT now(),
updated_at TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE users IS 'Usuarios internos del sistema. Maneja coordinadores, supervisores y usuarios con acceso jerarquico a los reportes.';

COMMENT ON COLUMN users.id IS 'Identificador único del usuario';
COMMENT ON COLUMN users.name IS 'Primer nombre. Campo obligatorio';
COMMENT ON COLUMN users.middle_name IS 'Segundo nombre. Opcional';
COMMENT ON COLUMN users.last_name IS 'Apellido paterno. Campo obligatorio';
COMMENT ON COLUMN users.second_last_name IS 'Apellido materno. Opcional';
COMMENT ON COLUMN users.username IS 'Usuario generado automaticamente por el API con formato name.last_name';
COMMENT ON COLUMN users.password IS 'Contraseña hasheada con bcrypt. Generada por el API';
COMMENT ON COLUMN users.role_id IS 'FK a tabla roles. Define el nivel de acceso del usuario';
COMMENT ON COLUMN users.is_active IS 'Estado del usuario. false = deshabilitado';
COMMENT ON COLUMN users.must_change_password IS 'true = obliga al usuario cambiar contraseña en el primer login';
COMMENT ON COLUMN users.failed_attempts IS 'Contador de intentos fallidos de login. Se resetea al login exitoso';
COMMENT ON COLUMN users.is_blocked IS 'true = usuario bloqueado por superar 5 intentos fallidos';
COMMENT ON COLUMN users.blocked_at IS 'Timestamp de cuando fue bloqueado. Se usa para desbloqueo automatico a los 10 minutos';
COMMENT ON COLUMN users.last_login IS 'Ultimo login exitoso del usuario';
COMMENT ON COLUMN users.password_changed_at IS 'Ultima vez que el usuario cambio su contraseña';
COMMENT ON COLUMN users.created_at IS 'Fecha y hora de creacion del registro';
COMMENT ON COLUMN users.updated_at IS 'Fecha y hora de ultima actualizacion. Manejado por trigger';

<!-- Paso 4 — Tabla user_emails -->

CREATE TABLE user_emails (
id SERIAL PRIMARY KEY,
user_id INTEGER NOT NULL REFERENCES users(id),
email VARCHAR(255) NOT NULL UNIQUE,
is_primary BOOLEAN NOT NULL DEFAULT false,
is_active BOOLEAN NOT NULL DEFAULT true,
created_at TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE user_emails IS 'Emails de los usuarios internos. Un usuario puede tener multiples emails pero solo uno primario.';

COMMENT ON COLUMN user_emails.id IS 'Identificador único del email';
COMMENT ON COLUMN user_emails.user_id IS 'FK a tabla users. Usuario al que pertenece el email';
COMMENT ON COLUMN user_emails.email IS 'Direccion de email. Unica en todo el sistema';
COMMENT ON COLUMN user_emails.is_primary IS 'true = email principal del usuario. Solo puede haber uno por usuario, manejado por trigger';
COMMENT ON COLUMN user_emails.is_active IS 'Estado del email. false = deshabilitado';
COMMENT ON COLUMN user_emails.created_at IS 'Fecha y hora de creacion del registro';

<!-- Bloque 1 — user_phones + user_hierarchy -->

-- =============================================
-- TABLA: user_phones
-- =============================================
CREATE TABLE user_phones (
id SERIAL PRIMARY KEY,
user_id INTEGER NOT NULL REFERENCES users(id),
phone VARCHAR(20) NOT NULL,
is_primary BOOLEAN NOT NULL DEFAULT false,
is_active BOOLEAN NOT NULL DEFAULT true,
created_at TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE user_phones IS 'Telefonos de los usuarios internos. Un usuario puede tener multiples telefonos pero solo uno primario.';
COMMENT ON COLUMN user_phones.id IS 'Identificador único del telefono';
COMMENT ON COLUMN user_phones.user_id IS 'FK a tabla users. Usuario al que pertenece el telefono';
COMMENT ON COLUMN user_phones.phone IS 'Numero de telefono del usuario';
COMMENT ON COLUMN user_phones.is_primary IS 'true = telefono principal del usuario. Solo puede haber uno por usuario, manejado por trigger';
COMMENT ON COLUMN user_phones.is_active IS 'Estado del telefono. false = deshabilitado';
COMMENT ON COLUMN user_phones.created_at IS 'Fecha y hora de creacion del registro';

-- =============================================
-- TABLA: user_hierarchy
-- =============================================
CREATE TABLE user_hierarchy (
id SERIAL PRIMARY KEY,
parent_user_id INTEGER NOT NULL REFERENCES users(id),
child_user_id INTEGER NOT NULL REFERENCES users(id),
assigned_by INTEGER NOT NULL REFERENCES users(id),
assigned_at TIMESTAMP NOT NULL DEFAULT now(),
is_active BOOLEAN NOT NULL DEFAULT true,
CONSTRAINT uq_hierarchy UNIQUE (parent_user_id, child_user_id)
);

COMMENT ON TABLE user_hierarchy IS 'Define la jerarquia entre usuarios internos. Coordinador -> Supervisor -> Usuario. La visibilidad de reportes se hereda en cadena hacia arriba.';
COMMENT ON COLUMN user_hierarchy.id IS 'Identificador único de la relacion jerarquica';
COMMENT ON COLUMN user_hierarchy.parent_user_id IS 'FK a users. Usuario superior en la jerarquia (coordinador o supervisor)';
COMMENT ON COLUMN user_hierarchy.child_user_id IS 'FK a users. Usuario subordinado en la jerarquia (supervisor o usuario)';
COMMENT ON COLUMN user_hierarchy.assigned_by IS 'FK a users. Administrador que creo la relacion jerarquica';
COMMENT ON COLUMN user_hierarchy.assigned_at IS 'Fecha y hora en que se asigno la relacion jerarquica';
COMMENT ON COLUMN user_hierarchy.is_active IS 'Estado de la relacion. false = relacion revocada sin borrar historial';

<!-- Bloque 2 — razon_social + user_razon_social -->

-- =============================================
-- TABLA: razon_social
-- =============================================
CREATE TABLE razon_social (
id SERIAL PRIMARY KEY,
name_razon_social VARCHAR(255) NOT NULL UNIQUE,
username_razon_social VARCHAR(150) UNIQUE,
password VARCHAR(255),
is_active BOOLEAN NOT NULL DEFAULT true,
must_change_password BOOLEAN NOT NULL DEFAULT true,
failed_attempts INTEGER NOT NULL DEFAULT 0,
is_blocked BOOLEAN NOT NULL DEFAULT false,
blocked_at TIMESTAMP,
last_login TIMESTAMP,
password_changed_at TIMESTAMP,
created_at TIMESTAMP NOT NULL DEFAULT now(),
updated_at TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE razon_social IS 'Usuarios externos auto-generados por trigger desde sot_reportes. Login completamente separado de users. Cada razon social solo puede ver sus propios registros en sot_reportes.';
COMMENT ON COLUMN razon_social.id IS 'Identificador único de la razon social';
COMMENT ON COLUMN razon_social.name_razon_social IS 'Nombre de la razon social. Proviene del campo pdv_razon_social de sot_reportes. Unico en el sistema';
COMMENT ON COLUMN razon_social.username_razon_social IS 'Username generado automaticamente por trigger con algoritmo corporativo formato claro.xxx';
COMMENT ON COLUMN razon_social.password IS 'Contraseña hasheada con bcrypt. Generada automaticamente con valor default del .env';
COMMENT ON COLUMN razon_social.is_active IS 'Estado de la razon social. false = deshabilitada';
COMMENT ON COLUMN razon_social.must_change_password IS 'true = obliga a la razon social cambiar contraseña en el primer login';
COMMENT ON COLUMN razon_social.failed_attempts IS 'Contador de intentos fallidos de login. Se resetea al login exitoso';
COMMENT ON COLUMN razon_social.is_blocked IS 'true = razon social bloqueada por superar 5 intentos fallidos';
COMMENT ON COLUMN razon_social.blocked_at IS 'Timestamp de cuando fue bloqueada. Se usa para desbloqueo automatico a los 10 minutos';
COMMENT ON COLUMN razon_social.last_login IS 'Ultimo login exitoso de la razon social';
COMMENT ON COLUMN razon_social.password_changed_at IS 'Ultima vez que la razon social cambio su contraseña';
COMMENT ON COLUMN razon_social.created_at IS 'Fecha y hora de creacion del registro';
COMMENT ON COLUMN razon_social.updated_at IS 'Fecha y hora de ultima actualizacion. Manejado por trigger';

-- =============================================
-- TABLA: user_razon_social
-- =============================================
CREATE TABLE user_razon_social (
id SERIAL PRIMARY KEY,
user_id INTEGER NOT NULL REFERENCES users(id),
razon_social_id INTEGER NOT NULL REFERENCES razon_social(id),
assigned_by INTEGER NOT NULL REFERENCES users(id),
assigned_at TIMESTAMP NOT NULL DEFAULT now(),
is_active BOOLEAN NOT NULL DEFAULT true,
CONSTRAINT uq_user_razon_social UNIQUE (user_id, razon_social_id)
);

COMMENT ON TABLE user_razon_social IS 'Define que razones sociales puede ver cada usuario interno con rol usuario. La visibilidad se hereda hacia arriba en la jerarquia. Solo el administrador puede gestionar estas asignaciones.';
COMMENT ON COLUMN user_razon_social.id IS 'Identificador único de la asignacion';
COMMENT ON COLUMN user_razon_social.user_id IS 'FK a users. Solo usuarios con rol usuario reciben asignaciones directas';
COMMENT ON COLUMN user_razon_social.razon_social_id IS 'FK a razon_social. Razon social asignada al usuario';
COMMENT ON COLUMN user_razon_social.assigned_by IS 'FK a users. Administrador que realizo la asignacion';
COMMENT ON COLUMN user_razon_social.assigned_at IS 'Fecha y hora en que se realizo la asignacion';
COMMENT ON COLUMN user_razon_social.is_active IS 'Estado de la asignacion. false = acceso revocado sin borrar historial';

<!-- Bloque 3 — sot_reportes -->

-- =============================================
-- TABLA: sot_reportes
-- =============================================
CREATE TABLE sot_reportes (
id SERIAL PRIMARY KEY,
razon_social_id INTEGER REFERENCES razon_social(id),
sot VARCHAR(100),
fecha_fecgensot DATE,
hora_fecgensot TIME,
proceso VARCHAR(100),
tipo_trabajo VARCHAR(100),
sub_tipo_orden VARCHAR(100),
estado_sot VARCHAR(100),
estado_agenda VARCHAR(100),
fecha_programada DATE,
region VARCHAR(100),
departamento VARCHAR(100),
provincia VARCHAR(100),
distrito VARCHAR(100),
franja VARCHAR(100),
lugar_venta VARCHAR(100),
tipopuntoventa VARCHAR(100),
tipo_pdv VARCHAR(100),
pdv_region VARCHAR(100),
codusu VARCHAR(100),
cargo VARCHAR(100),
area VARCHAR(100),
direccion VARCHAR(255),
confirmacion VARCHAR(100),
tipo_venta VARCHAR(100),
tipo_programacion VARCHAR(100),
dilacion VARCHAR(100),
usuario_venta VARCHAR(100),
ovenc_codigo VARCHAR(100),
fecha_carga DATE,
pdv_razon_social VARCHAR(255),
created_at TIMESTAMP NOT NULL DEFAULT now(),
updated_at TIMESTAMP NOT NULL DEFAULT now()
);

COMMENT ON TABLE sot_reportes IS 'Tabla principal cargada por ETL. El proceso ETL hace DELETE total e INSERT de nuevos registros. El trigger trg_sync_razon_social se encarga de sincronizar razon_social y llenar razon_social_id automaticamente.';
COMMENT ON COLUMN sot_reportes.id IS 'Identificador único del registro';
COMMENT ON COLUMN sot_reportes.razon_social_id IS 'FK a razon_social. Llenado automaticamente por trigger comparando pdv_razon_social con name_razon_social';
COMMENT ON COLUMN sot_reportes.sot IS 'Codigo SOT del registro';
COMMENT ON COLUMN sot_reportes.fecha_fecgensot IS 'Fecha de generacion del SOT';
COMMENT ON COLUMN sot_reportes.hora_fecgensot IS 'Hora de generacion del SOT';
COMMENT ON COLUMN sot_reportes.proceso IS 'Proceso asociado al SOT';
COMMENT ON COLUMN sot_reportes.tipo_trabajo IS 'Tipo de trabajo del SOT';
COMMENT ON COLUMN sot_reportes.sub_tipo_orden IS 'Sub tipo de orden del SOT';
COMMENT ON COLUMN sot_reportes.estado_sot IS 'Estado actual del SOT';
COMMENT ON COLUMN sot_reportes.estado_agenda IS 'Estado de agenda del SOT';
COMMENT ON COLUMN sot_reportes.fecha_programada IS 'Fecha programada del SOT';
COMMENT ON COLUMN sot_reportes.region IS 'Region geografica del registro';
COMMENT ON COLUMN sot_reportes.departamento IS 'Departamento geografico del registro';
COMMENT ON COLUMN sot_reportes.provincia IS 'Provincia geografica del registro';
COMMENT ON COLUMN sot_reportes.distrito IS 'Distrito geografico del registro';
COMMENT ON COLUMN sot_reportes.franja IS 'Franja horaria asignada';
COMMENT ON COLUMN sot_reportes.lugar_venta IS 'Lugar de venta del registro';
COMMENT ON COLUMN sot_reportes.tipopuntoventa IS 'Tipo de punto de venta';
COMMENT ON COLUMN sot_reportes.tipo_pdv IS 'Clasificacion del punto de venta';
COMMENT ON COLUMN sot_reportes.pdv_region IS 'Region del punto de venta';
COMMENT ON COLUMN sot_reportes.codusu IS 'Codigo de usuario asociado al registro';
COMMENT ON COLUMN sot_reportes.cargo IS 'Cargo del usuario asociado';
COMMENT ON COLUMN sot_reportes.area IS 'Area del usuario asociado';
COMMENT ON COLUMN sot_reportes.direccion IS 'Direccion del punto de venta';
COMMENT ON COLUMN sot_reportes.confirmacion IS 'Estado de confirmacion del SOT';
COMMENT ON COLUMN sot_reportes.tipo_venta IS 'Tipo de venta asociada';
COMMENT ON COLUMN sot_reportes.tipo_programacion IS 'Tipo de programacion del SOT';
COMMENT ON COLUMN sot_reportes.dilacion IS 'Indicador de dilacion del SOT';
COMMENT ON COLUMN sot_reportes.usuario_venta IS 'Usuario responsable de la venta';
COMMENT ON COLUMN sot_reportes.ovenc_codigo IS 'Codigo de orden de venta';
COMMENT ON COLUMN sot_reportes.fecha_carga IS 'Fecha en que el ETL cargo el registro';
COMMENT ON COLUMN sot_reportes.pdv_razon_social IS 'Nombre de la razon social del punto de venta. Campo fuente del trigger de sincronizacion';
COMMENT ON COLUMN sot_reportes.created_at IS 'Fecha y hora de creacion del registro';
COMMENT ON COLUMN sot_reportes.updated_at IS 'Fecha y hora de ultima actualizacion. Manejado por trigger';

<!-- Bloque 4 — auditoria_logs + session_logs -->

-- =============================================
-- TABLA: auditoria_logs
-- =============================================
CREATE TABLE auditoria_logs (
id BIGSERIAL PRIMARY KEY,
tabla_afectada VARCHAR(100) NOT NULL,
accion VARCHAR(10) NOT NULL,
registro_id INTEGER,
datos_anteriores JSONB,
datos_nuevos JSONB,
user_id INTEGER REFERENCES users(id),
razon_social_id INTEGER REFERENCES razon_social(id),
ip_address VARCHAR(50),
created_at TIMESTAMP NOT NULL DEFAULT now(),
CONSTRAINT chk_accion CHECK (accion IN ('INSERT', 'UPDATE', 'DELETE'))
);

COMMENT ON TABLE auditoria_logs IS 'Registro de todos los cambios de datos en el sistema. Aplica a todas las tablas via trigger. Solo permite INSERT, nunca se puede modificar ni eliminar un log.';
COMMENT ON COLUMN auditoria_logs.id IS 'Identificador único del log. BIGSERIAL por el alto volumen esperado';
COMMENT ON COLUMN auditoria_logs.tabla_afectada IS 'Nombre de la tabla donde ocurrio el cambio';
COMMENT ON COLUMN auditoria_logs.accion IS 'Tipo de operacion: INSERT, UPDATE o DELETE';
COMMENT ON COLUMN auditoria_logs.registro_id IS 'ID del registro afectado en la tabla origen';
COMMENT ON COLUMN auditoria_logs.datos_anteriores IS 'Estado completo del registro antes del cambio. NULL en INSERT';
COMMENT ON COLUMN auditoria_logs.datos_nuevos IS 'Estado completo del registro despues del cambio. NULL en DELETE';
COMMENT ON COLUMN auditoria_logs.user_id IS 'FK a users. Usuario interno que realizo la accion. NULL si fue razon_social o el sistema';
COMMENT ON COLUMN auditoria_logs.razon_social_id IS 'FK a razon_social. Razon social que realizo la accion. NULL si fue user interno o el sistema';
COMMENT ON COLUMN auditoria_logs.ip_address IS 'Direccion IP desde donde se realizo la accion';
COMMENT ON COLUMN auditoria_logs.created_at IS 'Fecha y hora exacta del evento';

-- =============================================
-- TABLA: session_logs
-- =============================================
CREATE TABLE session_logs (
id BIGSERIAL PRIMARY KEY,
actor_type VARCHAR(20) NOT NULL,
actor_id INTEGER NOT NULL,
evento VARCHAR(30) NOT NULL,
ip_address VARCHAR(50),
user_agent TEXT,
intentos_fallidos INTEGER DEFAULT 0,
created_at TIMESTAMP NOT NULL DEFAULT now(),
CONSTRAINT chk_actor_type CHECK (actor_type IN ('user', 'razon_social')),
CONSTRAINT chk_evento CHECK (evento IN (
'login_ok',
'login_fail',
'login_fail_blocked',
'logout',
'password_changed',
'account_blocked',
'auto_unblocked',
'manual_unblocked'
))
);

COMMENT ON TABLE session_logs IS 'Registro de todos los eventos de seguridad y sesiones del sistema. Cubre ambos sistemas de login: users internos y razon_social. Solo permite INSERT, nunca se puede modificar ni eliminar un log.';
COMMENT ON COLUMN session_logs.id IS 'Identificador único del evento. BIGSERIAL por el alto volumen esperado';
COMMENT ON COLUMN session_logs.actor_type IS 'Tipo de actor: user = usuario interno, razon_social = usuario externo';
COMMENT ON COLUMN session_logs.actor_id IS 'ID del actor en su tabla correspondiente segun actor_type';
COMMENT ON COLUMN session_logs.evento IS 'Tipo de evento de seguridad registrado';
COMMENT ON COLUMN session_logs.ip_address IS 'Direccion IP desde donde se genero el evento';
COMMENT ON COLUMN session_logs.user_agent IS 'Informacion del navegador o cliente que genero el evento';
COMMENT ON COLUMN session_logs.intentos_fallidos IS 'Cantidad de intentos fallidos acumulados al momento del evento';
COMMENT ON COLUMN session_logs.created_at IS 'Fecha y hora exacta del evento de seguridad';

-- =============================================
-- SEGURIDAD: solo INSERT permitido en logs
-- =============================================
REVOKE UPDATE, DELETE ON auditoria_logs FROM PUBLIC;
REVOKE UPDATE, DELETE ON session_logs FROM PUBLIC;

<!-- Bloque 5 — Funciones y Triggers -->
<!-- 5.1 — Trigger updated_at para users y razon_social -->

-- =============================================
-- FUNCION: actualizar updated_at
-- =============================================
CREATE OR REPLACE FUNCTION fn_updated_at()
RETURNS TRIGGER AS $$
BEGIN
NEW.updated_at = now();
RETURN NEW;
END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_updated_at() IS 'Funcion base para actualizar el campo updated_at automaticamente en cada UPDATE';

-- Trigger en users
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION fn_updated_at();

COMMENT ON TRIGGER trg_users_updated_at ON users IS 'Actualiza updated_at automaticamente en cada UPDATE sobre users';

-- Trigger en razon_social
CREATE TRIGGER trg_razon_social_updated_at
    BEFORE UPDATE ON razon_social
    FOR EACH ROW
    EXECUTE FUNCTION fn_updated_at();

COMMENT ON TRIGGER trg_razon_social_updated_at ON razon_social IS 'Actualiza updated_at automaticamente en cada UPDATE sobre razon_social';
$$

<!-- 5.2 — Trigger email primario y teléfono primario -->

-- =============================================
-- FUNCION: un solo email primario por usuario
-- =============================================
CREATE OR REPLACE FUNCTION fn_primary_email()
RETURNS TRIGGER AS $$
BEGIN
IF NEW.is_primary = true THEN
UPDATE user_emails
SET is_primary = false
WHERE user_id = NEW.user_id
AND id != NEW.id
AND is_primary = true;
END IF;
RETURN NEW;
END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_primary_email() IS 'Garantiza que solo exista un email primario por usuario. Al marcar uno como primario desactiva el anterior automaticamente';

CREATE TRIGGER trg_primary_email
    BEFORE INSERT OR UPDATE ON user_emails
    FOR EACH ROW
    EXECUTE FUNCTION fn_primary_email();

COMMENT ON TRIGGER trg_primary_email ON user_emails IS 'Controla que solo haya un email primario por usuario';


-- =============================================
-- FUNCION: un solo telefono primario por usuario
-- =============================================
CREATE OR REPLACE FUNCTION fn_primary_phone()
RETURNS TRIGGER AS
$$

BEGIN
IF NEW.is_primary = true THEN
UPDATE user_phones
SET is_primary = false
WHERE user_id = NEW.user_id
AND id != NEW.id
AND is_primary = true;
END IF;
RETURN NEW;
END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_primary_phone() IS 'Garantiza que solo exista un telefono primario por usuario. Al marcar uno como primario desactiva el anterior automaticamente';

CREATE TRIGGER trg_primary_phone
    BEFORE INSERT OR UPDATE ON user_phones
    FOR EACH ROW
    EXECUTE FUNCTION fn_primary_phone();

COMMENT ON TRIGGER trg_primary_phone ON user_phones IS 'Controla que solo haya un telefono primario por usuario';
$$

<!-- 5.3 — Función algoritmo corporativo username razon_social -->

-- =============================================
-- FUNCION: algoritmo corporativo de username
-- =============================================
CREATE OR REPLACE FUNCTION fn_generate_username_razon_social(p_name VARCHAR)
RETURNS VARCHAR AS $$
DECLARE
v_clean VARCHAR;
v_words VARCHAR[];
v_base VARCHAR;
v_username VARCHAR;
v_suffix CHAR;
v_count INTEGER;
BEGIN
-- 1. Limpiar: minusculas, sin tildes
v_clean := lower(unaccent(p_name));

    -- 2. Eliminar sufijos legales
    v_clean := regexp_replace(v_clean, '\ms\.a\.c\M', '', 'g');
    v_clean := regexp_replace(v_clean, '\msac\M',   '', 'g');
    v_clean := regexp_replace(v_clean, '\ms\.a\M',  '', 'g');
    v_clean := regexp_replace(v_clean, '\msa\M',    '', 'g');
    v_clean := regexp_replace(v_clean, '\me\.i\.r\.l\M', '', 'g');
    v_clean := regexp_replace(v_clean, '\meirl\M',  '', 'g');

    -- 3. Eliminar caracteres especiales y espacios extras
    v_clean := regexp_replace(v_clean, '[^a-z\s]', '', 'g');
    v_clean := trim(regexp_replace(v_clean, '\s+', ' ', 'g'));

    -- 4. Separar en palabras
    v_words := string_to_array(v_clean, ' ');

    -- 5. Aplicar regla segun cantidad de palabras
    IF array_length(v_words, 1) = 1 THEN
        -- 1 palabra → primeras 6 letras
        v_base := left(v_words[1], 6);

    ELSIF array_length(v_words, 1) = 2 THEN
        -- 2 palabras → 3 + 3
        v_base := left(v_words[1], 3) || left(v_words[2], 3);

    ELSE
        -- 3 o mas palabras → 3 + 3 + 3 (solo primeras 3 palabras)
        v_base := left(v_words[1], 3) || left(v_words[2], 3) || left(v_words[3], 3);
    END IF;

    -- 6. Formato final: claro.<base>
    v_username := 'claro.' || v_base;

    -- 7. Verificar unicidad
    SELECT COUNT(*) INTO v_count
    FROM razon_social
    WHERE username_razon_social = v_username;

    IF v_count = 0 THEN
        RETURN v_username;
    END IF;

    -- 8. Si existe → intentar con 4ta palabra si existe
    IF array_length(v_words, 1) >= 4 THEN
        v_username := 'claro.' || v_base || left(v_words[4], 3);

        SELECT COUNT(*) INTO v_count
        FROM razon_social
        WHERE username_razon_social = v_username;

        IF v_count = 0 THEN
            RETURN v_username;
        END IF;
    END IF;

    -- 9. Si sigue existiendo → agregar sufijo a, b, c, d...
    FOR v_suffix IN
        SELECT chr(ascii('a') + i) FROM generate_series(0, 25) i
    LOOP
        v_username := 'claro.' || v_base || v_suffix;

        SELECT COUNT(*) INTO v_count
        FROM razon_social
        WHERE username_razon_social = v_username;

        IF v_count = 0 THEN
            RETURN v_username;
        END IF;
    END LOOP;

    -- 10. Fallback con timestamp si todo falla
    RETURN 'claro.' || v_base || extract(epoch FROM now())::INTEGER;

END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_generate_username_razon_social(VARCHAR) IS 'Genera username corporativo para razon_social con formato claro.xxx. Aplica reglas: 1 palabra=6 letras, 2 palabras=3+3, 3+ palabras=3+3+3. Garantiza unicidad agregando 4ta palabra o sufijos a,b,c...';
$$

-- Prueba del algoritmo
SELECT fn_generate_username_razon_social('DELIMA NORTE COMUNICACIONES SAC');
-- Esperado: claro.delnorcom

SELECT fn_generate_username_razon_social('MEGA CONNECTION SAC');
-- Esperado: claro.megcon

<!-- 5.4 — Trigger sincronización razon_social -->

-- =============================================
-- FUNCION: sincronizar razon_social desde sot_reportes
-- =============================================
CREATE OR REPLACE FUNCTION fn_sync_razon_social()
RETURNS TRIGGER AS $$
DECLARE
v_razon_social_id INTEGER;
v_username VARCHAR;
BEGIN
-- 1. Ignorar si pdv_razon_social es nulo o vacio
IF NEW.pdv_razon_social IS NULL OR trim(NEW.pdv_razon_social) = '' THEN
RETURN NEW;
END IF;

    -- 2. Buscar si ya existe la razon social
    SELECT id INTO v_razon_social_id
    FROM razon_social
    WHERE name_razon_social = trim(NEW.pdv_razon_social);

    IF v_razon_social_id IS NULL THEN
        -- 3. No existe → generar username con algoritmo corporativo
        v_username := fn_generate_username_razon_social(NEW.pdv_razon_social);

        -- 4. Insertar nueva razon social
        -- NOTA: el password default lo maneja el API via .env
        -- la BD inserta un placeholder que el API reemplazara
        INSERT INTO razon_social (
            name_razon_social,
            username_razon_social,
            password,
            is_active,
            must_change_password
        ) VALUES (
            trim(NEW.pdv_razon_social),
            v_username,
            'PENDING_HASH',   -- el API reemplaza esto con el hash del .env
            true,
            true
        )
        RETURNING id INTO v_razon_social_id;

    ELSE
        -- 5. Ya existe → verificar si tiene username
        -- si no tiene username (caso raro) generarlo
        UPDATE razon_social
        SET username_razon_social = fn_generate_username_razon_social(name_razon_social)
        WHERE id = v_razon_social_id
          AND (username_razon_social IS NULL OR trim(username_razon_social) = '');

    END IF;

    -- 6. Siempre actualizar razon_social_id en el registro de sot_reportes
    NEW.razon_social_id := v_razon_social_id;

    RETURN NEW;

END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_sync_razon_social() IS 'Sincroniza la tabla razon_social cada vez que se inserta un registro en sot_reportes. Si la razon social no existe la crea con username corporativo. Siempre llena razon_social_id en el registro nuevo.';

-- =============================================
-- TRIGGER en sot_reportes
-- =============================================
CREATE TRIGGER trg_sync_razon_social
    BEFORE INSERT ON sot_reportes
    FOR EACH ROW
    EXECUTE FUNCTION fn_sync_razon_social();

COMMENT ON TRIGGER trg_sync_razon_social ON sot_reportes IS 'Se dispara en cada INSERT sobre sot_reportes. Sincroniza razon_social y llena razon_social_id automaticamente.';
$$

-- Prueba del trigger
INSERT INTO sot_reportes (pdv_razon_social, fecha_carga)
VALUES ('DELIMA NORTE COMUNICACIONES SAC', current_date);

-- Verificar que se creo la razon social
SELECT id, name_razon_social, username_razon_social, password
FROM razon_social;

-- Verificar que se lleno el razon_social_id
SELECT id, pdv_razon_social, razon_social_id
FROM sot_reportes;

<!-- 5.5 — Trigger de auditoría para todas las tablas -->

-- =============================================
-- FUNCION: auditoria general
-- =============================================
CREATE OR REPLACE FUNCTION fn_audit_trigger()
RETURNS TRIGGER AS $$
DECLARE
v_registro_id INTEGER;
v_datos_ant JSONB;
v_datos_new JSONB;
BEGIN
-- 1. Determinar datos segun la accion
IF TG_OP = 'INSERT' THEN
v_registro_id := NEW.id;
v_datos_ant := NULL;
v_datos_new := to_jsonb(NEW);

    ELSIF TG_OP = 'UPDATE' THEN
        v_registro_id := NEW.id;
        v_datos_ant   := to_jsonb(OLD);
        v_datos_new   := to_jsonb(NEW);

    ELSIF TG_OP = 'DELETE' THEN
        v_registro_id := OLD.id;
        v_datos_ant   := to_jsonb(OLD);
        v_datos_new   := NULL;
    END IF;

    -- 2. Insertar en auditoria_logs
    -- NOTA: user_id e ip_address los completa el API
    -- el trigger registra el cambio estructural
    INSERT INTO auditoria_logs (
        tabla_afectada,
        accion,
        registro_id,
        datos_anteriores,
        datos_nuevos,
        created_at
    ) VALUES (
        TG_TABLE_NAME,
        TG_OP,
        v_registro_id,
        v_datos_ant,
        v_datos_new,
        now()
    );

    -- 3. Retornar segun operacion
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    ELSE
        RETURN NEW;
    END IF;

END;

$$
LANGUAGE plpgsql;

COMMENT ON FUNCTION fn_audit_trigger() IS 'Funcion base para auditoria de todas las tablas. Registra INSERT, UPDATE y DELETE con estado anterior y nuevo en formato JSONB. El API complementa con user_id e ip_address.';

-- =============================================
-- TRIGGERS de auditoria en todas las tablas
-- =============================================

-- roles
CREATE TRIGGER trg_audit_roles
    AFTER INSERT OR UPDATE OR DELETE ON roles
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_roles ON roles IS 'Registra todos los cambios en la tabla roles';

-- users
CREATE TRIGGER trg_audit_users
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_users ON users IS 'Registra todos los cambios en la tabla users';

-- user_emails
CREATE TRIGGER trg_audit_user_emails
    AFTER INSERT OR UPDATE OR DELETE ON user_emails
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_user_emails ON user_emails IS 'Registra todos los cambios en la tabla user_emails';

-- user_phones
CREATE TRIGGER trg_audit_user_phones
    AFTER INSERT OR UPDATE OR DELETE ON user_phones
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_user_phones ON user_phones IS 'Registra todos los cambios en la tabla user_phones';

-- user_hierarchy
CREATE TRIGGER trg_audit_user_hierarchy
    AFTER INSERT OR UPDATE OR DELETE ON user_hierarchy
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_user_hierarchy ON user_hierarchy IS 'Registra todos los cambios en la tabla user_hierarchy';

-- razon_social
CREATE TRIGGER trg_audit_razon_social
    AFTER INSERT OR UPDATE OR DELETE ON razon_social
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_razon_social ON razon_social IS 'Registra todos los cambios en la tabla razon_social';

-- user_razon_social
CREATE TRIGGER trg_audit_user_razon_social
    AFTER INSERT OR UPDATE OR DELETE ON user_razon_social
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_user_razon_social ON user_razon_social IS 'Registra todos los cambios en la tabla user_razon_social';

-- sot_reportes
CREATE TRIGGER trg_audit_sot_reportes
    AFTER INSERT OR UPDATE OR DELETE ON sot_reportes
    FOR EACH ROW EXECUTE FUNCTION fn_audit_trigger();
COMMENT ON TRIGGER trg_audit_sot_reportes ON sot_reportes IS 'Registra todos los cambios en la tabla sot_reportes. Incluye las cargas masivas del ETL';
$$

-- Ver todos los triggers creados
SELECT
trigger_name,
event_object_table,
event_manipulation,
action_timing
FROM information_schema.triggers
WHERE trigger_schema = 'public'
ORDER BY event_object_table, trigger_name;

<!-- 5.6 — Índices para optimizar consultas -->

-- =============================================
-- INDICES: users
-- =============================================
CREATE INDEX idx_users_role_id
ON users(role_id);
COMMENT ON INDEX idx_users_role_id IS 'Optimiza consultas de usuarios filtrados por rol';

CREATE INDEX idx_users_is_active
ON users(is_active);
COMMENT ON INDEX idx_users_is_active IS 'Optimiza consultas de usuarios activos/inactivos';

CREATE INDEX idx_users_is_blocked
ON users(is_blocked);
COMMENT ON INDEX idx_users_is_blocked IS 'Optimiza consultas de usuarios bloqueados';

-- =============================================
-- INDICES: user_emails
-- =============================================
CREATE INDEX idx_user_emails_user_id
ON user_emails(user_id);
COMMENT ON INDEX idx_user_emails_user_id IS 'Optimiza busqueda de emails por usuario';

CREATE INDEX idx_user_emails_is_primary
ON user_emails(user_id, is_primary)
WHERE is_primary = true;
COMMENT ON INDEX idx_user_emails_is_primary IS 'Optimiza busqueda del email primario por usuario';

-- =============================================
-- INDICES: user_phones
-- =============================================
CREATE INDEX idx_user_phones_user_id
ON user_phones(user_id);
COMMENT ON INDEX idx_user_phones_user_id IS 'Optimiza busqueda de telefonos por usuario';

CREATE INDEX idx_user_phones_is_primary
ON user_phones(user_id, is_primary)
WHERE is_primary = true;
COMMENT ON INDEX idx_user_phones_is_primary IS 'Optimiza busqueda del telefono primario por usuario';

-- =============================================
-- INDICES: user_hierarchy
-- =============================================
CREATE INDEX idx_user_hierarchy_parent
ON user_hierarchy(parent_user_id);
COMMENT ON INDEX idx_user_hierarchy_parent IS 'Optimiza busqueda de subordinados de un usuario superior';

CREATE INDEX idx_user_hierarchy_child
ON user_hierarchy(child_user_id);
COMMENT ON INDEX idx_user_hierarchy_child IS 'Optimiza busqueda del superior de un usuario';

CREATE INDEX idx_user_hierarchy_is_active
ON user_hierarchy(is_active);
COMMENT ON INDEX idx_user_hierarchy_is_active IS 'Optimiza consultas de relaciones jerarquicas activas';

-- =============================================
-- INDICES: razon_social
-- =============================================
CREATE INDEX idx_razon_social_is_active
ON razon_social(is_active);
COMMENT ON INDEX idx_razon_social_is_active IS 'Optimiza consultas de razones sociales activas';

CREATE INDEX idx_razon_social_is_blocked
ON razon_social(is_blocked);
COMMENT ON INDEX idx_razon_social_is_blocked IS 'Optimiza consultas de razones sociales bloqueadas';

CREATE INDEX idx_razon_social_name
ON razon_social(name_razon_social);
COMMENT ON INDEX idx_razon_social_name IS 'Optimiza busqueda por nombre de razon social. Usado frecuentemente por el trigger de sincronizacion';

-- =============================================
-- INDICES: user_razon_social
-- =============================================
CREATE INDEX idx_user_razon_social_user_id
ON user_razon_social(user_id);
COMMENT ON INDEX idx_user_razon_social_user_id IS 'Optimiza busqueda de razones sociales asignadas a un usuario';

CREATE INDEX idx_user_razon_social_razon_social_id
ON user_razon_social(razon_social_id);
COMMENT ON INDEX idx_user_razon_social_razon_social_id IS 'Optimiza busqueda de usuarios asignados a una razon social';

CREATE INDEX idx_user_razon_social_is_active
ON user_razon_social(is_active);
COMMENT ON INDEX idx_user_razon_social_is_active IS 'Optimiza consultas de asignaciones activas';

-- =============================================
-- INDICES: sot_reportes
-- =============================================
CREATE INDEX idx_sot_reportes_razon_social_id
ON sot_reportes(razon_social_id);
COMMENT ON INDEX idx_sot_reportes_razon_social_id IS 'Optimiza filtrado de reportes por razon social. Consulta mas frecuente del sistema';

CREATE INDEX idx_sot_reportes_pdv_razon_social
ON sot_reportes(pdv_razon_social);
COMMENT ON INDEX idx_sot_reportes_pdv_razon_social IS 'Optimiza el trigger de sincronizacion que busca por pdv_razon_social';

CREATE INDEX idx_sot_reportes_fecha_carga
ON sot_reportes(fecha_carga);
COMMENT ON INDEX idx_sot_reportes_fecha_carga IS 'Optimiza consultas filtradas por fecha de carga del ETL';

CREATE INDEX idx_sot_reportes_region
ON sot_reportes(region);
COMMENT ON INDEX idx_sot_reportes_region IS 'Optimiza consultas filtradas por region geografica';

CREATE INDEX idx_sot_reportes_estado_sot
ON sot_reportes(estado_sot);
COMMENT ON INDEX idx_sot_reportes_estado_sot IS 'Optimiza consultas filtradas por estado del SOT';

CREATE INDEX idx_sot_reportes_fecha_programada
ON sot_reportes(fecha_programada);
COMMENT ON INDEX idx_sot_reportes_fecha_programada IS 'Optimiza consultas filtradas por fecha programada';

-- =============================================
-- INDICES: auditoria_logs
-- =============================================
CREATE INDEX idx_auditoria_logs_tabla
ON auditoria_logs(tabla_afectada);
COMMENT ON INDEX idx_auditoria_logs_tabla IS 'Optimiza busqueda de logs por tabla afectada';

CREATE INDEX idx_auditoria_logs_accion
ON auditoria_logs(accion);
COMMENT ON INDEX idx_auditoria_logs_accion IS 'Optimiza busqueda de logs por tipo de accion';

CREATE INDEX idx_auditoria_logs_user_id
ON auditoria_logs(user_id);
COMMENT ON INDEX idx_auditoria_logs_user_id IS 'Optimiza busqueda de logs por usuario interno';

CREATE INDEX idx_auditoria_logs_created_at
ON auditoria_logs(created_at);
COMMENT ON INDEX idx_auditoria_logs_created_at IS 'Optimiza busqueda de logs por rango de fechas';

-- =============================================
-- INDICES: session_logs
-- =============================================
CREATE INDEX idx_session_logs_actor
ON session_logs(actor_type, actor_id);
COMMENT ON INDEX idx_session_logs_actor IS 'Optimiza busqueda de eventos de seguridad por actor';

CREATE INDEX idx_session_logs_evento
ON session_logs(evento);
COMMENT ON INDEX idx_session_logs_evento IS 'Optimiza busqueda por tipo de evento de seguridad';

CREATE INDEX idx_session_logs_created_at
ON session_logs(created_at);
COMMENT ON INDEX idx_session_logs_created_at IS 'Optimiza busqueda de eventos por rango de fechas';

CREATE INDEX idx_session_logs_ip
ON session_logs(ip_address);
COMMENT ON INDEX idx_session_logs_ip IS 'Optimiza deteccion de multiples intentos desde una misma IP';

-- Vertificar los indices
SELECT
indexname,
tablename,
indexdef
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;
