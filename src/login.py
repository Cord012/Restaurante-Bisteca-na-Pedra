import hmac
import os
import time
from datetime import timedelta

from flask import jsonify, redirect, request, send_from_directory, session

# endereços que abrem sem estar logado
LIVRES = ("/login", "/css/")


# Pede senha antes de mostrar qualquer página ou rota da API
def configurar_login(app):
    na_internet = bool(os.environ.get("VERCEL"))

    app.secret_key = os.environ.get("SECRET_KEY") or "chave-usada-apenas-no-computador"
    app.config.update(
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=na_internet,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
    )

    @app.before_request
    def exigir_login():
        senha = os.environ.get("APP_SENHA")

        # na internet, sem senha configurada o site fica fechado
        if na_internet and not (senha and os.environ.get("SECRET_KEY")):
            return "Configure APP_SENHA e SECRET_KEY na Vercel.", 503

        # no seu computador, sem senha no .env não há login
        if not senha or session.get("logado") or request.path.startswith(LIVRES):
            return None

        if request.path.startswith("/api/"):
            return jsonify({"erro": "Faça login para continuar."}), 401
        return redirect("/login")

    @app.route("/login", methods=["GET"])
    def pagina_login():
        return send_from_directory("pages", "login.html")

    # Confere a senha digitada no formulário
    @app.route("/login", methods=["POST"])
    def entrar():
        senha = os.environ.get("APP_SENHA") or ""
        digitada = request.form.get("senha", "")
        if not senha or not hmac.compare_digest(digitada.encode(), senha.encode()):
            time.sleep(1)  # atrasa quem tenta adivinhar a senha
            return redirect("/login?erro=1")
        session.clear()
        session.permanent = True
        session["logado"] = True
        return redirect("/")

    @app.route("/logout")
    def sair():
        session.clear()
        return redirect("/login")
