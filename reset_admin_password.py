import os, sys, getpass
from werkzeug.security import generate_password_hash

os.environ.setdefault("TKD_COOKIE_SECURE","0")
from app import app, db, User

with app.app_context():
    user=User.query.filter_by(username="admin").first()
    if not user:
        print("admin 계정이 없어 새로 생성합니다.")
        user=User(username="admin", password_hash="", display_name="관리자", role="admin")
        db.session.add(user)
    password=input("새 admin 비밀번호를 입력하세요 (10자 이상): ").strip()
    if len(password)<10:
        print("비밀번호가 너무 짧습니다. 10자 이상 입력해 주세요.")
        raise SystemExit(1)
    user.password_hash=generate_password_hash(password)
    db.session.commit()
    print("admin 비밀번호를 변경했습니다.")
