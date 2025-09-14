# PokerPath - Aprende Poker con IA

Aplicación web para aprender poker con inteligencia artificial integrada.

## 🚀 Ejecución Local

### Opción 1: Ejecutar con Python (Recomendado para desarrollo)

#### Prerrequisitos
- Python 3.11+
- pip

#### Pasos
1. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configurar variables de entorno:**
   Copia el archivo de ejemplo y configura tus claves:
   ```bash
   cp .env.example .env
   # Edita .env con tus claves API
   ```

3. **Ejecutar la aplicación:**
   ```bash
   python run_local.py
   ```

4. **Acceder a la aplicación:**
   Abre http://localhost:8080 en tu navegador

### Opción 2: Ejecutar con Docker

#### Prerrequisitos
- Docker
- Docker Compose

#### Pasos
1. **Construir y ejecutar:**
   ```bash
   docker-compose up --build
   ```

2. **Acceder a la aplicación:**
   Abre http://localhost:8080 en tu navegador

3. **Detener la aplicación:**
   ```bash
   docker-compose down
   ```

## 📁 Estructura del Proyecto

```
pokerpath/
├── static/                 # Archivos estáticos (CSS, JS, imágenes)
├── templates/             # Plantillas HTML
├── __init__.py           # Configuración de la aplicación Flask
├── config.py             # Configuración general
├── models.py             # Modelos de base de datos
├── routes.py             # Rutas y controladores
├── ai_services.py        # Servicios de IA (Gemini)
├── poker_evaluator.py    # Lógica de evaluación de poker
└── simulator_engine.py   # Motor del simulador
```

## 🔧 Configuración

### Variables de Entorno (.env)

```env
# API de Google Gemini
GEMINI_API_KEY=tu_clave_api_aqui

# Flask
SECRET_KEY=tu_clave_secreta_aqui

# Base de datos (SQLite para desarrollo, PostgreSQL para producción)
DATABASE_URL=sqlite:///poker_path.db
```

### Base de Datos

La aplicación usa SQLAlchemy y puede trabajar con:
- **Desarrollo**: SQLite (configurado automáticamente)
- **Producción**: PostgreSQL (en Heroku)

## 🌐 Despliegue en Producción

### Heroku con Docker

1. **Configurar Heroku CLI:**
   ```bash
   heroku login
   ```

2. **Crear aplicación:**
   ```bash
   heroku create nombre-tu-app --stack=container
   ```

3. **Configurar variables de entorno:**
   ```bash
   heroku config:set GEMINI_API_KEY=tu_api_key
   heroku config:set SECRET_KEY=tu_secret_key
   ```

4. **Desplegar:**
   ```bash
   git push heroku master
   ```

## 🎮 Características

- **Drills Interactivos**: Aprende con situaciones reales de poker
- **IA Integrada**: Feedback personalizado con Google Gemini
- **Simulador**: Practica contra oponentes virtuales
- **Estadísticas**: Seguimiento de tu progreso
- **Responsive**: Funciona en desktop y mobile

## 🛠️ Desarrollo

### Comandos Útiles

```bash
# Ejecutar tests
python -m pytest

# Inicializar base de datos
python init_db.py

# Ejecutar con recarga automática (desarrollo)
python run_local.py

# Construir imagen Docker
docker build -t pokerpath-app .
```

## 📝 Notas

- La aplicación está configurada para usar PostgreSQL en producción
- Los archivos `.env` están excluidos del control de versiones
- La UI incluye efectos de cristal y es completamente responsive
- Compatible con las últimas versiones de navegadores modernos

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -am 'Agrega nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.
