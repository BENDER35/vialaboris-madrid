"""
Vialaboris Madrid - Android (Kivy)
Versión sencilla para Android que permite:
- Buscar cursos (abre el buscador oficial)
- Detectar certificados disponibles en rutas comunes del dispositivo
- Abrir los flujos de Cl@ve (PIN/Permanente) y certificado en el navegador del sistema

Nota: En Android la autenticación con Cl@ve/certificado se realiza mejor en el navegador
o con apps oficiales (Cl@ve PIN / Autofirma). Esta app actúa como lanzador/guiado.
"""

from __future__ import annotations

import os
import webbrowser
from pathlib import Path

from kivy.app import App
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout

BASE_URL = "https://vialaboris.comunidad.madrid"
FORMACION_URL = f"{BASE_URL}/Formacion/"
LOGIN_URL = f"{BASE_URL}/Account/Login/ExternalLogin?returnUrl=%2F&provider=https%3A%2F%2Faccede.comunidad.madrid%2Foauth2%2Ftoken%2F"

KV = """
<Root>:
    orientation: "vertical"
    padding: dp(12)
    spacing: dp(8)

    Label:
        text: "Vialaboris Madrid - Cursos"
        size_hint_y: None
        height: dp(40)
        bold: True
        font_size: "20sp"

    Label:
        text: "Busca cursos y accede con Certificado, Cl@ve PIN o Cl@ve Permanente."
        size_hint_y: None
        height: dp(40)
        text_size: self.width, None
        halign: "left"
        valign: "middle"

    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(8)
        TextInput:
            id: query
            hint_text: "Nombre del curso (ej. ingles, soldadura...)"
            multiline: False
        Button:
            text: "Buscar"
            size_hint_x: None
            width: dp(100)
            on_release: app.search_courses(query.text)

    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(8)
        Button:
            text: "Abrir Cl@ve PIN/Permanente"
            on_release: app.open_login()
        Button:
            text: "Abrir con certificado"
            on_release: app.open_login()

    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(8)
        Button:
            text: "Detectar certificados"
            on_release: app.detect_certs()
        Button:
            text: "Abrir portal"
            on_release: app.open_portal()

    Label:
        text: "Estado / resultados"
        size_hint_y: None
        height: dp(28)
        halign: "left"
        text_size: self.width, None

    ScrollView:
        do_scroll_x: False
        Label:
            id: output
            text: app.status
            size_hint_y: None
            height: self.texture_size[1]
            text_size: self.width, None
            halign: "left"
            valign: "top"
"""


class Root(BoxLayout):
    pass


class VialaborisApp(App):
    status = StringProperty("Listo. Consejo: para Cl@ve PIN usa la app oficial Cl@ve PIN y completa el login en el navegador.")

    def build(self):
        self.title = "Vialaboris Madrid"
        return Builder.load_string(KV)

    def set_status(self, msg: str):
        self.status = msg
        if self.root:
            self.root.ids.output.text = msg

    def open_portal(self):
        webbrowser.open(FORMACION_URL)
        self.set_status(f"Abierto portal de formación:\n{FORMACION_URL}")

    def open_login(self):
        webbrowser.open(LOGIN_URL)
        self.set_status(
            "Abierta pasarela de acceso (Accede/Cl@ve).\n\n"
            "Opciones:\n- Cl@ve PIN: genera el PIN en la app Cl@ve PIN e introdúcelo.\n"
            "- Cl@ve Permanente: usa tu DNI/NIE y contraseña (y 2FA si aplica).\n"
            "- Certificado: selecciona tu certificado digital en el navegador/dispositivo.\n\n"
            f"URL: {LOGIN_URL}"
        )

    def search_courses(self, query: str):
        q = (query or "").strip()
        # The portal search is dynamic; we open the official search page and give the user the query.
        webbrowser.open(FORMACION_URL)
        if q:
            self.set_status(
                f"Se abrió el buscador oficial.\n\n"
                f"Curso a buscar: {q}\n\n"
                "Escribe ese texto en el buscador de la web de Vialaboris y selecciona el curso.\n"
                "Luego pulsa 'Solicitar inscripción' e identifícate con Cl@ve o certificado."
            )
        else:
            self.set_status(f"Se abrió el buscador oficial:\n{FORMACION_URL}")

    def detect_certs(self):
        # On Android, access to system certs is restricted; we scan common user-accessible locations.
        candidates = []
        env = os.environ
        possible_dirs = [
            "/sdcard/Download",
            "/sdcard/Downloads",
            "/sdcard/Documents",
            "/storage/emulated/0/Download",
            "/storage/emulated/0/Downloads",
            "/storage/emulated/0/Documents",
            env.get("EXTERNAL_STORAGE", ""),
        ]
        exts = {".p12", ".pfx", ".cer", ".crt", ".pem"}
        for d in possible_dirs:
            if not d:
                continue
            p = Path(d)
            if not p.exists():
                continue
            try:
                for f in p.iterdir():
                    if f.is_file() and f.suffix.lower() in exts:
                        candidates.append(str(f))
            except Exception:
                pass
        # Also check app-private storage
        try:
            app_dir = Path(self.user_data_dir)
            for f in app_dir.glob("*"):
                if f.is_file() and f.suffix.lower() in exts:
                    candidates.append(str(f))
        except Exception:
            pass

        if candidates:
            msg = "Certificados/ficheros detectados (rutas accesibles):\n\n" + "\n".join(f"- {c}" for c in candidates)
            msg += "\n\nNota: en Android, los certificados del sistema suelen gestionarse desde Ajustes > Seguridad > Cifrado y credenciales."
            msg += "\nPara usar un .p12, impórtalo en el dispositivo y selecciónalo al iniciar sesión."
        else:
            msg = (
                "No se encontraron ficheros .p12/.pfx/.cer/.pem en carpetas comunes.\n\n"
                "Dónde buscar/importar en Android:\n"
                "- Ajustes > Seguridad y privacidad > Más ajustes de seguridad > Cifrado y credenciales > Instalar un certificado\n"
                "- O guarda tu .p12 en Descargas y ábrelo para importarlo.\n\n"
                "Limitación: Android no permite a las apps listar certificados del sistema por privacidad."
            )
        self.set_status(msg)


if __name__ == "__main__":
    VialaborisApp().run()
