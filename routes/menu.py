from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from models import db, MenuItem, Institution

menu_bp = Blueprint("menu", __name__)


@menu_bp.route("/menu")
@login_required
def index():
    items = MenuItem.query.order_by(MenuItem.category, MenuItem.name).all()
    institutions = Institution.query.all()
    return render_template("menu.html", items=items, institutions=institutions)


@menu_bp.route("/menu/add", methods=["POST"])
@login_required
def add_item():
    item = MenuItem(
        institution_id=request.form.get("institution_id", type=int),
        name=request.form.get("name", "").strip(),
        category=request.form.get("category", "").strip(),
        price=float(request.form.get("price", 0)),
        is_available=True,
    )
    db.session.add(item)
    db.session.commit()
    flash(f"'{item.name}' added to menu.", "success")
    return redirect(url_for("menu.index"))


@menu_bp.route("/menu/<int:item_id>/toggle", methods=["POST"])
@login_required
def toggle_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    item.is_available = not item.is_available
    db.session.commit()
    return redirect(url_for("menu.index"))


@menu_bp.route("/menu/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash(f"'{item.name}' removed from menu.", "info")
    return redirect(url_for("menu.index"))
