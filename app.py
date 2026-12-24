from datetime import date
from functools import wraps

import click
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, current_user, login_user, logout_user, login_required
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import or_

from config import Config
from models import db, User, Formulaire

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Connectez-vous pour accéder à cette page."

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            flash("Accès réservé à l'administrateur.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/")
def index():
    return redirect(url_for("dashboard" if current_user.is_authenticated else "login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Identifiants invalides.", "danger")
    return render_template("login.html")

@app.post("/logout")
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    q = request.args.get("q", "").strip()
    query = Formulaire.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Formulaire.equipe.like(like), Formulaire.lieu.like(like), Formulaire.nature.like(like)))
    formulaires = query.order_by(Formulaire.created_at.desc()).all()
    return render_template("dashboard.html", formulaires=formulaires, q=q)

@app.route("/formulaire", methods=["GET", "POST"])
@login_required
def formulaire():
    if request.method == "POST":
        try:
            intervention_date = date.fromisoformat(request.form.get("date_intervention", ""))
        except ValueError:
            flash("Veuillez saisir une date valide.", "danger")
            return render_template("formulaire.html")
        equipe = request.form.get("equipe", "").strip()
        lieu = request.form.get("lieu", "").strip()
        nature = request.form.get("nature", "").strip()
        if not all([equipe, lieu, nature]):
            flash("Tous les champs sont obligatoires.", "danger")
            return render_template("formulaire.html")
        item = Formulaire(equipe=equipe, lieu=lieu, date_intervention=intervention_date,
                          nature=nature, created_by=current_user.id)
        db.session.add(item)
        db.session.commit()
        flash("Formulaire enregistré.", "success")
        return redirect(url_for("dashboard"))
    return render_template("formulaire.html")

@app.route("/users", methods=["GET", "POST"])
@admin_required
def users():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")
        if not username or len(password) < 12 or role not in ("admin", "user"):
            flash("Nom requis, mot de passe de 12 caractères minimum et rôle valide.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("Cet utilisateur existe déjà.", "danger")
        else:
            user = User(username=username, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Utilisateur créé.", "success")
        return redirect(url_for("users"))
    return render_template("users.html", users=User.query.order_by(User.username).all())

@app.cli.command("init-db")
def init_db():
    """Create tables for a fresh installation."""
    db.create_all()
    click.echo("Tables créées.")

@app.cli.command("create-admin")
@click.option("--username", prompt=True)
@click.password_option()
def create_admin(username, password):
    if len(password) < 12:
        raise click.ClickException("Le mot de passe doit contenir au moins 12 caractères.")
    if User.query.filter_by(username=username).first():
        raise click.ClickException("Cet utilisateur existe déjà.")
    user = User(username=username, role="admin")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo("Compte administrateur créé.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
