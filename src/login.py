import hmac
import os
import time

from flask import jsonify, redirect, request, send_from_directory, session

# endereços que abrem sem estar logado
LIVRES = ("/login", "/css/", "/img/")

# depois desse tempo sem usar o site, a senha é pedida de novo
MINUTOS_SEM_USO = 10


# Pede senha antes de mostrar qualquer página ou rota da API
def configurar_login(app):
    na_internet = bool(os.environ.get("VERCEL"))

    app.secret_key = os.environ.get("SECRET_KEY") or "chave-usada-apenas-no-computador"
    # o login não é "permanente": o navegador o descarta quando é fechado
    app.config.update(
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=na_internet,
    )

    @app.before_request
    def exigir_login():
        senha = os.environ.get("APP_SENHA")

        # na internet, sem senha configurada o site fica fechado
        if na_internet and not (senha and os.environ.get("SECRET_KEY")):
            return "Configure APP_SENHA e SECRET_KEY na Vercel.", 503

        # no seu computador, sem senha no .env não há login
        if not senha or request.path.startswith(LIVRES):
            return None

        agora = time.time()
        if session.get("logado") and agora - session.get("visto", 0) < MINUTOS_SEM_USO * 60:
            session["visto"] = agora  # cada uso reinicia a contagem
            return None

        session.clear()
        if request.path.startswith("/api/"):
            return jsonify({"erro": "Faça login para continuar."}), 401
        return redirect("/login")

    # Pede ao Google e a outros buscadores que não mostrem o site nas pesquisas
    @app.after_request
    def esconder_dos_buscadores(resposta):
        resposta.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resposta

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
        session["logado"] = True
        session["visto"] = time.time()
        return redirect("/")

    @app.route("/logout")
    def sair():
        session.clear()
        return redirect("/login")
