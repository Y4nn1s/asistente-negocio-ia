# 💻 NovaTech PC Store — Asistente Virtual con IA

Aplicación web interactiva diseñada para automatizar la atención de preguntas frecuentes (FAQ) de **NovaTech PC Store**, una tienda ficticia especializada en hardware, armado de computadores y soporte técnico. El asistente integra la API de **Google Gemini** mediante una arquitectura cliente-servidor en **Django**, operando estrictamente sobre una base de conocimiento controlada para ofrecer respuestas precisas en tiempo real y evitar alucinaciones.

## 🎓 Información Académica

- **Institución:** Universidad Nacional Experimental de Telecomunicaciones e Informática (UNETI)
- **Programa:** Programa Nacional de Formación en Informática (PNFI)
- **Asignatura:** Inteligencia Artificial
- **Proyecto:** Creando una Aplicación Web con IA
- **Profesora:** Ivannie Blanco
- **Estudiantes:**
   - Alcides Mata — `C.I: V-31.158.186`
   - Yannis Iturriago — `C.I: V-29.797.308`
- **Fecha:** 8 de diciembre de 2026

## 🌐 Enlaces del Proyecto

- **Aplicación en producción:** [https://novatech-pc-store.onrender.com/](https://novatech-pc-store.onrender.com/)
- **Repositorio:** [https://github.com/Y4nn1s/asistente-negocio-ia](https://github.com/Y4nn1s/asistente-negocio-ia)

> **Nota sobre disponibilidad:** La aplicación está alojada en el plan gratuito de Render. Si el servidor permanece inactivo por más de 15 minutos, se reactivará automáticamente al abrir el enlace; esa primera carga puede tardar entre 30 y 50 segundos.

## ✨ Características Principales

- **Base de Conocimiento Controlada:** Toda la información oficial del negocio (ubicación, horarios, catálogo de 11 productos y servicios con precios en USD, métodos de pago, envíos y garantías) se gestiona desde `negocio.txt` y se inyecta como `system_instruction` en el modelo de IA.
- **Control de Contexto y Precisión:** Configurado con `temperature=0.3` y un límite de 500 tokens de salida para priorizar la fidelidad al catálogo y redirigir consultas fuera de tema a los canales oficiales de contacto.
- **Interfaz Moderna y Responsiva:** Tema oscuro de alto contraste construido con HTML5 semántico y CSS3 puro, incluyendo cabecera informativa, chips de preguntas rápidas, contador de caracteres (máximo 500) e indicador de estado de carga.
- **Seguridad y Robustez:**
   - Protección de la clave de API (`GEMINI_API_KEY`) exclusivamente en el backend.
   - Protección CSRF (`X-CSRFToken`) en peticiones asíncronas (`POST /api/chat/`).
   - Renderizado seguro en el DOM (sin inyección directa mediante `innerHTML`) para prevenir XSS.
   - Control de tiempos de espera (*timeouts* de 20s en backend y 25s con `AbortController` en frontend) y manejo estructurado de errores HTTP (`400`, `405`, `429`, `503`, `504`).

## 🛠️ Tecnologías Utilizadas

| Categoría | Herramienta / Tecnología | Función en el proyecto |
| --- | --- | --- |
| **Backend** | Python 3 & Django | Servidor web, renderizado de plantillas, validación de peticiones y comunicación segura con la IA. |
| **IA / NLP** | Google Gemini API (`gemini-3.5-flash-lite`) | Modelo preentrenado consumido mediante el SDK oficial `google-genai`. |
| **Frontend** | HTML5, CSS3 puro y Vanilla JS (Fetch API) | Interfaz responsiva, peticiones asíncronas y manipulación segura del DOM. |
| **Entorno** | `python-dotenv` | Gestión segura de variables de entorno y credenciales. |
| **Despliegue** | Gunicorn, WhiteNoise y Render | Servidor WSGI, gestión de archivos estáticos y despliegue continuo en la nube. |

## 📂 Estructura del Proyecto

```
asistente-negocio-ia/
├── chat/                         # Aplicación principal de Django
│   ├── migrations/               # Migraciones de base de datos
│   ├── static/chat/
│   │   ├── app.js                # Lógica cliente (Fetch API, CSRF, AbortController, DOM)
│   │   └── styles.css            # Estilos CSS3 puro (tema oscuro y diseño responsivo)
│   ├── templates/chat/
│   │   └── index.html            # Plantilla principal de la interfaz de chat
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── services.py               # Carga de negocio.txt e integración con Google Gemini
│   ├── tests.py                  # Pruebas de la aplicación
│   ├── urls.py                   # Rutas de la app (GET / y POST /api/chat/)
│   └── views.py                  # Controladores, validaciones y manejo de errores HTTP
├── config/                       # Configuración global del proyecto Django
│   ├── asgi.py
│   ├── settings.py               # Configuración general, WhiteNoise y variables de entorno
│   ├── urls.py                   # Enrutamiento principal
│   └── wsgi.py                   # Punto de entrada WSGI para Gunicorn
├── .env.example                  # Plantilla de variables de entorno requeridas
├── .gitignore                    # Archivos excluidos del control de versiones
├── build.sh                      # Script de construcción para Render (pip + collectstatic)
├── manage.py                     # Utilidad de línea de comandos de Django
├── negocio.txt                   # Base de conocimiento oficial de NovaTech PC Store
└── requirements.txt              # Dependencias de Python
```

## 🚀 Instalación y Ejecución Local

1. **Clonar el repositorio:**

   ```
   git clone https://github.com/Y4nn1s/asistente-negocio-ia.git
   cd asistente-negocio-ia
   ```
2. **Crear y activar un entorno virtual:**

   ```
   python -m venv venv
   # En Windows:
   venv\Scripts\activate
   # En Linux/macOS:
   source venv/bin/activate
   ```
3. **Instalar las dependencias:**

   ```
   pip install -r requirements.txt
   ```
4. **Configurar las variables de entorno:** Copia el archivo `.env.example` a `.env` y completa tus credenciales:

   ```
   cp .env.example .env
   ```
   Variables principales:

   ```
   GEMINI_API_KEY=tu_clave_de_google_ai_studio
   GEMINI_MODEL=gemini-3.5-flash-lite
   DJANGO_SECRET_KEY=tu_clave_secreta_de_django
   DEBUG=True
   ```
5. **Ejecutar el servidor de desarrollo:**

   ```
   python manage.py runserver
   ```
   Abre tu navegador en `http://127.0.0.1:8000/`.

## ☁️ Despliegue en Producción (Render)

El proyecto está preparado para desplegarse en **Render** como un *Web Service* en Python 3:

- **Build Command:** `bash build.sh` *(instala dependencias y ejecuta `python manage.py collectstatic --no-input` para WhiteNoise)*.
- **Start Command:** `gunicorn config.wsgi:application`
- **Variables de Entorno en Render:**
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL=gemini-3.5-flash-lite`
   - `DJANGO_SECRET_KEY` *(clave segura generada para producción)*
   - `DEBUG=False`
